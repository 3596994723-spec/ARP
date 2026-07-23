"""
审报通 - 财务报表解析引擎

基于 openpyxl 的财务报表智能解析模块，自动识别资产负债表、
利润表、现金流量表，并将科目映射到标准科目体系。

核心能力：
- 自动识别报表类型（根据Sheet名和内容特征）
- 科目智能映射：基于关键词和同义词词典匹配标准科目
- 记录每个科目的位置信息：sheet_name, row, col, cell_address, value
- 支持模糊匹配，返回置信度
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

logger = logging.getLogger(__name__)


# ============================================================================
# 数据结构定义
# ============================================================================

@dataclass
class ParsedItem:
    """
    解析后的单个财务科目条目

    Attributes:
        subject_name: 标准科目名称
        subject_code: 标准科目编码
        subject_name_raw: 原始科目名称（Excel中读取的）
        value: 科目数值（本期/期末）
        previous_value: 上期/期初数值（如果有）
        cell_address: 单元格地址，如 "C5"
        row: 行号
        col: 列号（数字）
        confidence: 匹配置信度 0-1
        period_value: 周期标识 current/previous
    """
    subject_name: str
    subject_code: str
    subject_name_raw: str
    value: Optional[float]
    previous_value: Optional[float] = None
    cell_address: str = ""
    row: int = 0
    col: int = 0
    confidence: float = 0.0
    period_value: str = "current"


@dataclass
class ParsedStatement:
    """
    解析后的单张报表

    Attributes:
        statement_type: 报表类型 balance_sheet/income_statement/cash_flow_statement
        statement_name: 报表名称
        sheet_name: 来源Sheet名
        items: 解析出的科目列表
        total_items: 科目总数
        parse_confidence: 整体解析置信度
        data_start_row: 数据起始行
        data_end_row: 数据结束行
        value_col: 数值列（本期/期末）
        prev_value_col: 上期/期初数值列
        currency_unit: 货币单位
        period_text: 期间文本
    """
    statement_type: str
    statement_name: str
    sheet_name: str
    items: List[ParsedItem] = field(default_factory=list)
    total_items: int = 0
    parse_confidence: float = 0.0
    data_start_row: int = 0
    data_end_row: int = 0
    value_col: int = 0
    prev_value_col: int = 0
    currency_unit: str = "元"
    period_text: str = ""


@dataclass
class ParseResult:
    """
    完整的解析结果

    Attributes:
        statements: 解析出的报表列表
        success: 是否解析成功
        error_message: 错误信息（如果有）
        file_path: 文件路径
    """
    statements: List[ParsedStatement] = field(default_factory=list)
    success: bool = True
    error_message: str = ""
    file_path: str = ""


# ============================================================================
# 标准科目映射词典
# ============================================================================

# 科目映射规则：标准科目 -> 关键词列表
# 格式: (标准科目名, 科目编码, [关键词/同义词列表])

BALANCE_SHEET_SUBJECTS: List[Tuple[str, str, List[str]]] = [
    # ---- 流动资产 ----
    ("货币资金", "1001", ["货币资金", "现金及现金等价物", "银行存款", "库存现金", "现金", "货币"]),
    ("交易性金融资产", "1101", ["交易性金融资产", "以公允价值计量且其变动计入当期损益的金融资产", "短期投资"]),
    ("应收票据", "1121", ["应收票据", "应收商业汇票"]),
    ("应收账款", "1122", ["应收账款", "应收帐款", "应收销售款"]),
    ("应收款项融资", "1123", ["应收款项融资"]),
    ("预付款项", "1124", ["预付款项", "预付账款", "预付货款"]),
    ("其他应收款", "1221", ["其他应收款", "其它应收款"]),
    ("存货", "1403", ["存货", "库存商品", "原材料", "库存"]),
    ("合同资产", "1130", ["合同资产"]),
    ("持有待售资产", "1481", ["持有待售资产"]),
    ("一年内到期的非流动资产", "1501", ["一年内到期的非流动资产"]),
    ("其他流动资产", "1901", ["其他流动资产", "其它流动资产"]),
    ("流动资产合计", "1999", ["流动资产合计", "流动资产总计", "流动资产总额"]),

    # ---- 非流动资产 ----
    ("债权投资", "1502", ["债权投资", "持有至到期投资"]),
    ("其他债权投资", "1503", ["其他债权投资", "可供出售金融资产"]),
    ("其他权益工具投资", "1504", ["其他权益工具投资"]),
    ("长期应收款", "1521", ["长期应收款"]),
    ("长期股权投资", "1522", ["长期股权投资", "长期投资"]),
    ("其他非流动金融资产", "1523", ["其他非流动金融资产"]),
    ("投资性房地产", "1524", ["投资性房地产"]),
    ("固定资产", "1601", ["固定资产", "固定资产原值", "固定资产净值"]),
    ("在建工程", "1604", ["在建工程", "基建工程"]),
    ("生产性生物资产", "1621", ["生产性生物资产"]),
    ("油气资产", "1631", ["油气资产"]),
    ("无形资产", "1701", ["无形资产"]),
    ("开发支出", "1702", ["开发支出", "研发支出"]),
    ("商誉", "1711", ["商誉"]),
    ("长期待摊费用", "1801", ["长期待摊费用", "递延资产"]),
    ("递延所得税资产", "1811", ["递延所得税资产"]),
    ("其他非流动资产", "1902", ["其他非流动资产", "其它非流动资产"]),
    ("非流动资产合计", "1998", ["非流动资产合计", "非流动资产总计", "非流动资产总额"]),

    # ---- 资产总计 ----
    ("资产总计", "1997", ["资产总计", "资产总额", "资产合计", "总资产"]),

    # ---- 流动负债 ----
    ("短期借款", "2001", ["短期借款"]),
    ("交易性金融负债", "2101", ["交易性金融负债"]),
    ("应付票据", "2201", ["应付票据"]),
    ("应付账款", "2202", ["应付账款", "应付帐款"]),
    ("预收款项", "2203", ["预收款项", "预收账款"]),
    ("合同负债", "2204", ["合同负债"]),
    ("应付职工薪酬", "2211", ["应付职工薪酬", "应付工资", "应付福利费"]),
    ("应交税费", "2221", ["应交税费", "应交税金", "未交税金"]),
    ("其他应付款", "2241", ["其他应付款", "其它应付款"]),
    ("持有待售负债", "2242", ["持有待售负债"]),
    ("一年内到期的非流动负债", "2401", ["一年内到期的非流动负债"]),
    ("其他流动负债", "2901", ["其他流动负债", "其它流动负债"]),
    ("流动负债合计", "2999", ["流动负债合计", "流动负债总计", "流动负债总额"]),

    # ---- 非流动负债 ----
    ("长期借款", "2501", ["长期借款"]),
    ("应付债券", "2502", ["应付债券"]),
    ("租赁负债", "2503", ["租赁负债"]),
    ("长期应付款", "2701", ["长期应付款"]),
    ("预计负债", "2801", ["预计负债"]),
    ("递延收益", "2802", ["递延收益"]),
    ("递延所得税负债", "2811", ["递延所得税负债"]),
    ("其他非流动负债", "2902", ["其他非流动负债", "其它非流动负债"]),
    ("非流动负债合计", "2998", ["非流动负债合计", "非流动负债总计", "非流动负债总额"]),

    # ---- 负债合计 ----
    ("负债合计", "2997", ["负债合计", "负债总计", "负债总额", "总负债"]),

    # ---- 所有者权益 ----
    ("实收资本", "4001", ["实收资本", "股本", "注册资本"]),
    ("其他权益工具", "4002", ["其他权益工具"]),
    ("资本公积", "4003", ["资本公积", "资本公积金"]),
    ("减：库存股", "4004", ["库存股", "减：库存股"]),
    ("其他综合收益", "4005", ["其他综合收益"]),
    ("专项储备", "4006", ["专项储备"]),
    ("盈余公积", "4101", ["盈余公积"]),
    ("未分配利润", "4104", ["未分配利润", "未分配利润年末数", "累计未分配利润"]),
    ("归属于母公司所有者权益合计", "4199", ["归属于母公司所有者权益合计", "归属于母公司股东权益合计", "所有者权益合计（母公司）"]),
    ("少数股东权益", "4201", ["少数股东权益", "少数股权"]),
    ("所有者权益合计", "4999", ["所有者权益合计", "股东权益合计", "所有者权益总计", "股东权益总计", "净资产"]),

    # ---- 负债和所有者权益总计 ----
    ("负债和所有者权益总计", "4998", ["负债和所有者权益总计", "负债及所有者权益总计", "负债和股东权益总计", "负债及股东权益总计", "负债和所有者权益合计", "负债及所有者权益合计"]),
]

INCOME_STATEMENT_SUBJECTS: List[Tuple[str, str, List[str]]] = [
    ("营业收入", "6001", ["营业收入", "主营业务收入", "营业总收入", "销售收入", "营收"]),
    ("营业成本", "6401", ["营业成本", "主营业务成本", "营业总成本中的成本", "销售成本"]),
    ("税金及附加", "6402", ["税金及附加", "营业税金及附加", "主营业务税金及附加"]),
    ("销售费用", "6601", ["销售费用", "营业费用", "经营费用"]),
    ("管理费用", "6602", ["管理费用"]),
    ("研发费用", "6603", ["研发费用", "研究开发费用"]),
    ("财务费用", "6604", ["财务费用"]),
    ("其中：利息费用", "6605", ["利息费用", "其中：利息费用"]),
    ("其中：利息收入", "6606", ["利息收入", "其中：利息收入"]),
    ("资产减值损失", "6701", ["资产减值损失"]),
    ("信用减值损失", "6702", ["信用减值损失"]),
    ("其他收益", "6101", ["其他收益"]),
    ("投资收益", "6111", ["投资收益"]),
    ("其中：对联营企业和合营企业的投资收益", "6112", ["对联营企业和合营企业的投资收益", "其中：对联营企业和合营企业的投资收益"]),
    ("净敞口套期收益", "6113", ["净敞口套期收益"]),
    ("公允价值变动收益", "6102", ["公允价值变动收益", "公允价值变动损益"]),
    ("资产处置收益", "6114", ["资产处置收益", "资产处置损益"]),
    ("营业利润", "6301", ["营业利润", "经营利润"]),
    ("营业外收入", "6302", ["营业外收入"]),
    ("营业外支出", "6303", ["营业外支出"]),
    ("利润总额", "6304", ["利润总额", "税前利润"]),
    ("所得税费用", "6801", ["所得税费用", "所得税"]),
    ("净利润", "6901", ["净利润", "税后利润", "净收益"]),
    ("归属于母公司所有者的净利润", "6902", ["归属于母公司所有者的净利润", "归属于母公司净利润", "归母净利润"]),
    ("少数股东损益", "6903", ["少数股东损益"]),
    ("基本每股收益", "6911", ["基本每股收益", "每股收益"]),
    ("稀释每股收益", "6912", ["稀释每股收益"]),
    ("其他综合收益的税后净额", "6921", ["其他综合收益的税后净额", "其他综合收益"]),
    ("综合收益总额", "6931", ["综合收益总额"]),
]

CASH_FLOW_SUBJECTS: List[Tuple[str, str, List[str]]] = [
    # ---- 经营活动 ----
    ("销售商品、提供劳务收到的现金", "7001", ["销售商品、提供劳务收到的现金", "销售商品提供劳务收到的现金"]),
    ("收到的税费返还", "7002", ["收到的税费返还", "收到的税收返还"]),
    ("收到其他与经营活动有关的现金", "7003", ["收到其他与经营活动有关的现金", "收到的其他与经营活动有关的现金"]),
    ("经营活动现金流入小计", "7010", ["经营活动现金流入小计", "经营活动现金流入合计", "经营活动产生的现金流入小计"]),
    ("购买商品、接受劳务支付的现金", "7021", ["购买商品、接受劳务支付的现金", "购买商品接受劳务支付的现金"]),
    ("支付给职工以及为职工支付的现金", "7022", ["支付给职工以及为职工支付的现金", "支付给职工以及为职工支付的现金"]),
    ("支付的各项税费", "7023", ["支付的各项税费", "支付的税费"]),
    ("支付其他与经营活动有关的现金", "7024", ["支付其他与经营活动有关的现金", "支付的其他与经营活动有关的现金"]),
    ("经营活动现金流出小计", "7030", ["经营活动现金流出小计", "经营活动现金流出合计"]),
    ("经营活动产生的现金流量净额", "7099", ["经营活动产生的现金流量净额", "经营活动现金流量净额", "经营活动现金流净额", "经营现金流量净额"]),

    # ---- 投资活动 ----
    ("收回投资收到的现金", "7101", ["收回投资收到的现金"]),
    ("取得投资收益收到的现金", "7102", ["取得投资收益收到的现金"]),
    ("处置固定资产、无形资产和其他长期资产收回的现金净额", "7103", ["处置固定资产、无形资产和其他长期资产收回的现金净额", "处置固定资产等收回的现金净额"]),
    ("处置子公司及其他营业单位收到的现金净额", "7104", ["处置子公司及其他营业单位收到的现金净额"]),
    ("收到其他与投资活动有关的现金", "7105", ["收到其他与投资活动有关的现金"]),
    ("投资活动现金流入小计", "7110", ["投资活动现金流入小计", "投资活动现金流入合计"]),
    ("购建固定资产、无形资产和其他长期资产支付的现金", "7121", ["购建固定资产、无形资产和其他长期资产支付的现金", "购建固定资产等支付的现金"]),
    ("投资支付的现金", "7122", ["投资支付的现金"]),
    ("取得子公司及其他营业单位支付的现金净额", "7123", ["取得子公司及其他营业单位支付的现金净额"]),
    ("支付其他与投资活动有关的现金", "7124", ["支付其他与投资活动有关的现金"]),
    ("投资活动现金流出小计", "7130", ["投资活动现金流出小计", "投资活动现金流出合计"]),
    ("投资活动产生的现金流量净额", "7199", ["投资活动产生的现金流量净额", "投资活动现金流量净额", "投资活动现金流净额"]),

    # ---- 筹资活动 ----
    ("吸收投资收到的现金", "7201", ["吸收投资收到的现金", "吸收权益性投资收到的现金"]),
    ("其中：子公司吸收少数股东投资收到的现金", "7202", ["子公司吸收少数股东投资收到的现金", "其中：子公司吸收少数股东投资收到的现金"]),
    ("取得借款收到的现金", "7203", ["取得借款收到的现金", "借款收到的现金"]),
    ("收到其他与筹资活动有关的现金", "7204", ["收到其他与筹资活动有关的现金"]),
    ("筹资活动现金流入小计", "7210", ["筹资活动现金流入小计", "筹资活动现金流入合计"]),
    ("偿还债务支付的现金", "7221", ["偿还债务支付的现金"]),
    ("分配股利、利润或偿付利息支付的现金", "7222", ["分配股利、利润或偿付利息支付的现金", "分配股利或偿付利息支付的现金"]),
    ("其中：子公司支付给少数股东的股利、利润", "7223", ["子公司支付给少数股东的股利、利润", "其中：子公司支付给少数股东的股利"]),
    ("支付其他与筹资活动有关的现金", "7224", ["支付其他与筹资活动有关的现金"]),
    ("筹资活动现金流出小计", "7230", ["筹资活动现金流出小计", "筹资活动现金流出合计"]),
    ("筹资活动产生的现金流量净额", "7299", ["筹资活动产生的现金流量净额", "筹资活动现金流量净额", "筹资活动现金流净额"]),

    # ---- 汇率变动 ----
    ("汇率变动对现金及现金等价物的影响", "7301", ["汇率变动对现金及现金等价物的影响", "汇率变动对现金的影响"]),

    # ---- 现金及等价物净增加 ----
    ("现金及现金等价物净增加额", "7401", ["现金及现金等价物净增加额", "现金净增加额", "现金及等价物净增加额"]),
    ("加：期初现金及现金等价物余额", "7402", ["期初现金及现金等价物余额", "加：期初现金及现金等价物余额", "现金的期初余额", "期初现金余额"]),
    ("期末现金及现金等价物余额", "7403", ["期末现金及现金等价物余额", "现金及现金等价物余额", "现金的期末余额", "期末现金余额"]),
]


# 报表类型识别关键词
STATEMENT_TYPE_KEYWORDS: Dict[str, List[str]] = {
    "balance_sheet": [
        "资产负债表", "财务状况表", "balance sheet",
    ],
    "income_statement": [
        "利润表", "损益表", "利润及利润分配表", "income statement", "profit and loss",
    ],
    "cash_flow_statement": [
        "现金流量表", "现金流量", "cash flow statement",
    ],
}

# 报表类型中文名
STATEMENT_TYPE_NAMES: Dict[str, str] = {
    "balance_sheet": "资产负债表",
    "income_statement": "利润表",
    "cash_flow_statement": "现金流量表",
}

# 报表类型对应的科目词典
STATEMENT_SUBJECTS: Dict[str, List[Tuple[str, str, List[str]]]] = {
    "balance_sheet": BALANCE_SHEET_SUBJECTS,
    "income_statement": INCOME_STATEMENT_SUBJECTS,
    "cash_flow_statement": CASH_FLOW_SUBJECTS,
}


# ============================================================================
# 财务报表解析引擎
# ============================================================================

class FinanceParser:
    """
    财务报表智能解析引擎

    解析Excel格式的财务报表，自动识别报表类型和科目，
    并映射到标准科目体系。

    典型用法:
        parser = FinanceParser()
        result = parser.parse_file("financial_statement.xlsx")
    """

    def __init__(self):
        self._subject_maps: Dict[str, Dict[str, Tuple[str, str]]] = {}
        self._build_subject_index()

    def _build_subject_index(self) -> None:
        """构建科目索引，用于快速匹配"""
        for stmt_type, subjects in STATEMENT_SUBJECTS.items():
            subject_map: Dict[str, Tuple[str, str]] = {}
            for std_name, std_code, keywords in subjects:
                # 标准名本身也是关键词
                for kw in keywords:
                    subject_map[kw] = (std_name, std_code)
            self._subject_maps[stmt_type] = subject_map

    def parse_file(self, file_path: str) -> ParseResult:
        """
        解析财务报表文件

        Args:
            file_path: Excel文件路径

        Returns:
            ParseResult 解析结果对象
        """
        result = ParseResult(file_path=file_path)

        try:
            wb = load_workbook(file_path, data_only=True, read_only=False)
        except Exception as e:
            logger.error(f"[Parser] 无法打开文件 {file_path}: {e}")
            result.success = False
            result.error_message = f"无法打开文件: {str(e)}"
            return result

        try:
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                statement = self._parse_sheet(ws, sheet_name)
                if statement and len(statement.items) > 0:
                    result.statements.append(statement)

            # 计算整体置信度
            if result.statements:
                total_conf = sum(s.parse_confidence for s in result.statements)
                result.parse_confidence = round(total_conf / len(result.statements), 4)
            else:
                logger.warning(f"[Parser] 未识别到任何财务报表: {file_path}")
                result.success = False
                result.error_message = "未识别到任何财务报表，请检查文件格式"

        except Exception as e:
            logger.error(f"[Parser] 解析文件出错: {e}", exc_info=True)
            result.success = False
            result.error_message = f"解析出错: {str(e)}"
        finally:
            wb.close()

        return result

    def _parse_sheet(self, ws: Worksheet, sheet_name: str) -> Optional[ParsedStatement]:
        """
        解析单个Sheet，判断报表类型并提取数据

        Args:
            ws: openpyxl Worksheet 对象
            sheet_name: Sheet名称

        Returns:
            ParsedStatement 或 None（如果不是财务报表）
        """
        # 第一步：识别报表类型
        statement_type = self._detect_statement_type(ws, sheet_name)
        if not statement_type:
            return None

        statement_name = STATEMENT_TYPE_NAMES.get(statement_type, statement_type)

        # 第二步：确定数据区域（科目名列和数值列）
        name_col, value_col, prev_value_col, data_start_row, data_end_row = (
            self._detect_data_columns(ws)
        )

        if name_col == 0 or value_col == 0 or data_start_row >= data_end_row:
            logger.debug(f"[Parser] Sheet '{sheet_name}' 数据列检测失败")
            return None

        # 第三步：提取并映射科目
        items = self._extract_items(
            ws, statement_type, name_col, value_col,
            prev_value_col, data_start_row, data_end_row, sheet_name
        )

        if not items:
            logger.debug(f"[Parser] Sheet '{sheet_name}' 未提取到有效科目")
            return None

        # 第四步：计算整体置信度
        confidences = [item.confidence for item in items]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0

        # 检测货币单位和期间
        currency_unit = self._detect_currency_unit(ws, data_start_row)
        period_text = self._detect_period(ws, data_start_row)

        return ParsedStatement(
            statement_type=statement_type,
            statement_name=statement_name,
            sheet_name=sheet_name,
            items=items,
            total_items=len(items),
            parse_confidence=round(avg_confidence, 4),
            data_start_row=data_start_row,
            data_end_row=data_end_row,
            value_col=value_col,
            prev_value_col=prev_value_col,
            currency_unit=currency_unit,
            period_text=period_text,
        )

    def _detect_statement_type(self, ws: Worksheet, sheet_name: str) -> Optional[str]:
        """
        识别报表类型

        先根据Sheet名判断，再根据内容特征判断。
        """
        sheet_name_lower = sheet_name.lower()

        # 1. 根据Sheet名匹配
        for stmt_type, keywords in STATEMENT_TYPE_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in sheet_name_lower:
                    logger.debug(f"[Parser] Sheet名匹配报表类型: {sheet_name} -> {stmt_type}")
                    return stmt_type

        # 2. 根据前10行内容匹配
        max_rows = min(10, ws.max_row or 0)
        header_text = ""
        for row in range(1, max_rows + 1):
            for col in range(1, min(10, ws.max_column or 5) + 1):
                cell_val = ws.cell(row=row, column=col).value
                if cell_val and isinstance(cell_val, str):
                    header_text += cell_val + " "

        header_text_lower = header_text.lower()
        for stmt_type, keywords in STATEMENT_TYPE_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in header_text_lower:
                    logger.debug(f"[Parser] 内容匹配报表类型: {sheet_name} -> {stmt_type}")
                    return stmt_type

        return None

    def _detect_data_columns(
        self, ws: Worksheet
    ) -> Tuple[int, int, int, int, int]:
        """
        检测数据列位置

        Returns:
            (科目名列, 本期数值列, 上期数值列, 数据起始行, 数据结束行)
        """
        name_col = 0
        value_col = 0
        prev_value_col = 0
        data_start_row = 0
        data_end_row = 0

        max_row = ws.max_row or 0
        max_col = ws.max_column or 0

        if max_row == 0 or max_col == 0:
            return name_col, value_col, prev_value_col, data_start_row, data_end_row

        # 在前20行内找表头行和科目名列
        header_row = 0
        for row in range(1, min(20, max_row) + 1):
            # 检查这一行是否有"项目"、"科目"等字样
            for col in range(1, min(max_col, 10) + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str):
                    val_clean = val.strip()
                    if any(kw in val_clean for kw in ["项目", "科目", "行次", "项目名称", "项 目"]):
                        name_col = col
                        header_row = row
                        break
            if name_col > 0:
                break

        # 如果没找到明确的科目列，默认第1列为科目列
        if name_col == 0:
            name_col = 1
            # 找到第一个有"合计"或"总计"字样的行
            for row in range(1, min(max_row, 50) + 1):
                val = ws.cell(row=row, column=name_col).value
                if val and isinstance(val, str) and ("合计" in val or "总计" in val):
                    header_row = row - 10 if row > 10 else 1
                    break

        # 找数值列：科目列右边的数值列
        # 通常有两列数值：期初/期末 或 本期/上期
        numeric_cols = []
        for col in range(name_col + 1, min(max_col, name_col + 6) + 1):
            numeric_count = 0
            for row in range(header_row + 1, min(header_row + 20, max_row) + 1):
                val = ws.cell(row=row, column=col).value
                if isinstance(val, (int, float)) and val != 0:
                    numeric_count += 1
            if numeric_count >= 3:
                numeric_cols.append((col, numeric_count))

        if not numeric_cols:
            # 尝试查找包含0的列
            for col in range(name_col + 1, min(max_col, name_col + 6) + 1):
                numeric_count = 0
                for row in range(header_row + 1, min(header_row + 20, max_row) + 1):
                    val = ws.cell(row=row, column=col).value
                    if isinstance(val, (int, float)):
                        numeric_count += 1
                if numeric_count >= 3:
                    numeric_cols.append((col, numeric_count))

        # 排序：数值多的列优先
        numeric_cols.sort(key=lambda x: x[1], reverse=True)

        if len(numeric_cols) >= 2:
            # 右边的列通常是本期/期末数
            # 检查表头来确定
            value_col = numeric_cols[0][0]
            prev_value_col = numeric_cols[1][0]
            # 如果第1个数值列在第2个右边，交换
            if numeric_cols[0][0] > numeric_cols[1][0]:
                value_col = numeric_cols[1][0]
                prev_value_col = numeric_cols[0][0]
            # 再检查：通常期末/本期在右边，所以value_col取右边的
            value_col = max(numeric_cols[0][0], numeric_cols[1][0])
            prev_value_col = min(numeric_cols[0][0], numeric_cols[1][0])
        elif len(numeric_cols) == 1:
            value_col = numeric_cols[0][0]
            prev_value_col = 0
        else:
            # 实在找不到，用科目列右边第一列
            value_col = name_col + 1
            prev_value_col = 0

        # 找数据起始行和结束行
        data_start_row = header_row + 1
        for row in range(header_row + 1, min(max_row, 30) + 1):
            name_val = ws.cell(row=row, column=name_col).value
            val = ws.cell(row=row, column=value_col).value
            if name_val and isinstance(name_val, str) and name_val.strip():
                if isinstance(val, (int, float)) or val is not None:
                    data_start_row = row
                    break

        # 找数据结束行：从底部往上找
        for row in range(max_row, data_start_row, -1):
            name_val = ws.cell(row=row, column=name_col).value
            if name_val and isinstance(name_val, str) and name_val.strip():
                val = ws.cell(row=row, column=value_col).value
                if isinstance(val, (int, float)) or val is not None:
                    data_end_row = row
                    break

        if data_end_row == 0:
            data_end_row = max_row

        return name_col, value_col, prev_value_col, data_start_row, data_end_row

    def _extract_items(
        self,
        ws: Worksheet,
        statement_type: str,
        name_col: int,
        value_col: int,
        prev_value_col: int,
        data_start_row: int,
        data_end_row: int,
        sheet_name: str,
    ) -> List[ParsedItem]:
        """
        提取科目数据并映射到标准科目

        Args:
            ws: Worksheet对象
            statement_type: 报表类型
            name_col: 科目名列号
            value_col: 数值列号
            prev_value_col: 上期数值列号
            data_start_row: 数据起始行
            data_end_row: 数据结束行
            sheet_name: Sheet名称

        Returns:
            ParsedItem列表
        """
        items: List[ParsedItem] = []
        subject_map = self._subject_maps.get(statement_type, {})
        subjects_list = STATEMENT_SUBJECTS.get(statement_type, [])

        for row in range(data_start_row, data_end_row + 1):
            raw_name = ws.cell(row=row, column=name_col).value
            value = ws.cell(row=row, column=value_col).value

            # 跳过空行
            if raw_name is None or (isinstance(raw_name, str) and not raw_name.strip()):
                continue

            raw_name_str = str(raw_name).strip()
            # 清理名称中的空格、特殊符号
            clean_name = self._clean_subject_name(raw_name_str)

            if not clean_name:
                continue

            # 获取数值
            numeric_value = self._to_float(value)

            # 获取上期/期初数值
            prev_value = None
            if prev_value_col > 0:
                prev_val_cell = ws.cell(row=row, column=prev_value_col).value
                prev_value = self._to_float(prev_val_cell)

            # 跳过没有数值的行（纯标题行）
            if numeric_value is None and prev_value is None:
                continue

            # 科目匹配
            std_name, std_code, confidence = self._match_subject(
                clean_name, statement_type, subject_map, subjects_list
            )

            if confidence > 0:
                from openpyxl.utils import get_column_letter
                cell_addr = f"{get_column_letter(value_col)}{row}"

                item = ParsedItem(
                    subject_name=std_name,
                    subject_code=std_code,
                    subject_name_raw=raw_name_str,
                    value=numeric_value,
                    previous_value=prev_value,
                    cell_address=cell_addr,
                    row=row,
                    col=value_col,
                    confidence=confidence,
                )
                items.append(item)

        logger.debug(
            f"[Parser] {sheet_name} 提取到 {len(items)} 个科目"
        )
        return items

    def _match_subject(
        self,
        name: str,
        statement_type: str,
        subject_map: Dict[str, Tuple[str, str]],
        subjects_list: List[Tuple[str, str, List[str]]],
    ) -> Tuple[str, str, float]:
        """
        匹配标准科目

        匹配策略：
        1. 精确匹配（置信度1.0）
        2. 包含匹配（置信度0.85-0.95）
        3. 模糊匹配（置信度0.6-0.8）

        Args:
            name: 清理后的科目名
            statement_type: 报表类型
            subject_map: 科目映射词典
            subjects_list: 科目列表（标准名, 编码, 关键词）

        Returns:
            (标准科目名, 科目编码, 置信度)
        """
        if not name:
            return "", "", 0.0

        # 1. 精确匹配
        if name in subject_map:
            std_name, std_code = subject_map[name]
            return std_name, std_code, 1.0

        # 2. 双向包含匹配
        best_match = ("", "", 0.0)

        for std_name, std_code, keywords in subjects_list:
            for kw in keywords:
                # 完全包含
                if name == kw:
                    return std_name, std_code, 1.0
                # 名称包含关键词
                if kw in name:
                    conf = 0.9 if len(kw) >= 4 else 0.85
                    if len(kw) / len(name) > 0.8:
                        conf = 0.95
                    if conf > best_match[2]:
                        best_match = (std_name, std_code, conf)
                # 关键词包含名称
                elif name in kw and len(name) >= 3:
                    conf = 0.85 if len(name) / len(kw) > 0.7 else 0.75
                    if conf > best_match[2]:
                        best_match = (std_name, std_code, conf)

        if best_match[2] > 0:
            return best_match

        # 3. 模糊匹配：字符重叠度
        best_fuzzy = ("", "", 0.0)
        name_chars = set(name)

        for std_name, std_code, keywords in subjects_list:
            for kw in keywords:
                kw_chars = set(kw)
                if not name_chars or not kw_chars:
                    continue
                # Jaccard相似度
                intersection = len(name_chars & kw_chars)
                union = len(name_chars | kw_chars)
                similarity = intersection / union if union > 0 else 0

                if similarity > 0.5:
                    conf = 0.5 + similarity * 0.3  # 0.65-0.8
                    if conf > best_fuzzy[2]:
                        best_fuzzy = (std_name, std_code, round(conf, 3))

        return best_fuzzy

    def _clean_subject_name(self, name: str) -> str:
        """
        清理科目名称

        去除空格、特殊符号、行次号等。
        """
        if not name:
            return ""

        # 去除首尾空格
        name = name.strip()

        # 去除行号前缀，如 "1、" "2." "(1)"
        name = re.sub(r'^[\d\s\.\、\(\)（）]+', '', name)

        # 去除其中的空格
        name = re.sub(r'\s+', '', name)

        # 去除特殊符号
        name = re.sub(r'[★☆◆◇■□●○▲△]', '', name)

        return name.strip()

    def _to_float(self, value: Any) -> Optional[float]:
        """
        将单元格值转换为浮点数

        处理各种格式的数值，包括带逗号的字符串、负数括号表示等。
        """
        if value is None:
            return None

        if isinstance(value, (int, float)):
            return float(value)

        if isinstance(value, str):
            s = value.strip()
            if not s:
                return None

            # 去除千分位逗号
            s = s.replace(',', '').replace('，', '')

            # 负数用括号表示，如 (123.45)
            if s.startswith('(') and s.endswith(')'):
                s = '-' + s[1:-1]

            # 去除货币符号
            s = s.replace('￥', '').replace('¥', '').replace('$', '')

            # 去除单位后缀
            s = re.sub(r'[元万元]$', '', s)

            try:
                return float(s)
            except ValueError:
                return None

        return None

    def _detect_currency_unit(self, ws: Worksheet, max_row: int) -> str:
        """检测货币单位"""
        for row in range(1, min(max_row, 15) + 1):
            for col in range(1, min(ws.max_column or 5, 10) + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str):
                    if "万元" in val or "单位：万元" in val or "单位:万元" in val:
                        return "万元"
                    if "元" in val and "万元" not in val:
                        return "元"
        return "元"

    def _detect_period(self, ws: Worksheet, max_row: int) -> str:
        """检测报表期间"""
        for row in range(1, min(max_row, 10) + 1):
            for col in range(1, min(ws.max_column or 5, 10) + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str):
                    # 匹配年度格式
                    m = re.search(r'(\d{4})\s*年度?', val)
                    if m:
                        return f"{m.group(1)}年度"
                    m = re.search(r'(\d{4})\s*年\s*(\d{1,2})\s*月', val)
                    if m:
                        return f"{m.group(1)}年{m.group(2)}月"
        return ""


# ============================================================================
# 便捷函数
# ============================================================================

def parse_financial_file(file_path: str) -> ParseResult:
    """
    便捷函数：解析财务报表文件

    Args:
        file_path: Excel文件路径

    Returns:
        ParseResult 解析结果
    """
    parser = FinanceParser()
    return parser.parse_file(file_path)


def get_subject_value(items: List[ParsedItem], subject_name: str) -> Optional[float]:
    """
    从解析结果中获取指定科目的值

    Args:
        items: 解析出的科目列表
        subject_name: 标准科目名称

    Returns:
        科目数值，找不到返回None
    """
    for item in items:
        if item.subject_name == subject_name:
            return item.value
    return None


def get_subject_previous_value(items: List[ParsedItem], subject_name: str) -> Optional[float]:
    """
    从解析结果中获取指定科目的上期值

    Args:
        items: 解析出的科目列表
        subject_name: 标准科目名称

    Returns:
        上期数值，找不到返回None
    """
    for item in items:
        if item.subject_name == subject_name:
            return item.previous_value
    return None
