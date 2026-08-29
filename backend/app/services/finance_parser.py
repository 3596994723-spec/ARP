"""
审报通 - 财务报表解析引擎

基于 openpyxl / csv / pdfplumber 的财务报表智能解析模块，自动识别资产负债表、
利润表、现金流量表，并将科目映射到标准科目体系。

核心能力：
- 支持 Excel (.xlsx/.xls)、CSV、PDF 多种文件格式
- 自动识别报表类型（根据Sheet名/内容特征）
- 科目智能映射：基于关键词和同义词词典匹配标准科目
- 记录每个科目的位置信息：sheet_name, row, col, cell_address, value
- 支持模糊匹配，返回置信度
"""

import csv
import io
import logging
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

import chardet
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
        extra: 额外信息（如解析提示、警告等）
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
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ParseResult:
    """
    完整的解析结果

    Attributes:
        statements: 解析出的报表列表
        success: 是否解析成功
        error_message: 错误信息（如果有）
        file_path: 文件路径
        parser_used: 使用的解析器类型 ("excel"/"csv"/"pdf")
        confidence: 整体解析置信度标签 ("high"/"medium"/"low")
        parse_confidence: 整体解析置信度数值 (0-1)
    """
    statements: List[ParsedStatement] = field(default_factory=list)
    success: bool = True
    error_message: str = ""
    file_path: str = ""
    parser_used: str = "excel"
    confidence: str = "high"
    parse_confidence: float = 0.0
    extra: Dict[str, Any] = field(default_factory=dict)
    diagnostic: Optional[Dict[str, Any]] = None  # 诊断报告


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

    支持 Excel (.xlsx/.xls)、CSV、PDF 多种格式的财务报表解析，
    自动识别报表类型和科目，并映射到标准科目体系。

    典型用法:
        parser = FinanceParser()
        result = parser.parse_file("financial_statement.xlsx")
        result = parser.parse_file("financial_statement.csv")
        result = parser.parse_file("financial_statement.pdf")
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

        根据文件扩展名自动选择解析器：
        - .xlsx/.xls → Excel解析器
        - .csv → CSV解析器
        - .pdf → PDF解析器

        Args:
            file_path: 财务报表文件路径

        Returns:
            ParseResult 解析结果对象
        """
        result = ParseResult(file_path=file_path)

        if not os.path.exists(file_path):
            result.success = False
            result.error_message = f"文件不存在: {file_path}"
            return result

        ext = os.path.splitext(file_path)[1].lower().lstrip(".")

        try:
            if ext in ("xlsx", "xls"):
                result.parser_used = "excel"
                statements = self._parse_excel(file_path)
                result.confidence = "high"
            elif ext == "csv":
                result.parser_used = "csv"
                statements = self._parse_csv(file_path)
                result.confidence = "high"
            elif ext == "pdf":
                result.parser_used = "pdf"
                statements, pdf_confidence = self._parse_pdf(file_path)
                result.confidence = pdf_confidence
            else:
                raise ValueError(f"不支持的文件格式: .{ext}")

            result.statements = statements

            if not result.statements:
                logger.warning(f"[Parser] 未识别到任何财务报表: {file_path}")
                # 收集跳过的工作表信息
                skipped_sheets = getattr(self, '_last_skipped_sheets', [])
                if skipped_sheets:
                    result.extra["skipped_sheets"] = skipped_sheets
                    logger.warning(
                        f"[Parser] 跳过了 {len(skipped_sheets)} 个工作表: "
                        + "; ".join(f"{s['sheet_name']}: {s['reason']}" for s in skipped_sheets)
                    )
                # 调用诊断服务生成详细诊断报告
                try:
                    from app.services.parse_diagnostic_service import (
                        get_diagnostic_service, ParseErrorCategory
                    )
                    diag_svc = get_diagnostic_service()
                    errors = []
                    warnings = []
                    # 为每个被跳过的sheet生成诊断错误
                    for s in skipped_sheets:
                        reason = s.get("reason", "")
                        # 根据跳过原因推断错误分类
                        if "报表类型" in reason or "关键词" in reason:
                            category = ParseErrorCategory.UNKNOWN_TEMPLATE
                        elif "数据列" in reason:
                            category = ParseErrorCategory.NO_HEADER_ROW
                        elif "有效科目" in reason:
                            category = ParseErrorCategory.NO_DATA_ROWS
                        else:
                            category = ParseErrorCategory.SYSTEM_ERROR
                        err = diag_svc.create_error(
                            category,
                            affected_sheet=s["sheet_name"],
                        )
                        errors.append(err)
                    if not errors:
                        errors.append(diag_svc.create_error(
                            ParseErrorCategory.UNKNOWN_TEMPLATE,
                            affected_sheet=skipped_sheets[0]["sheet_name"] if skipped_sheets else None,
                        ))
                    report = diag_svc.create_report(
                        success=False,
                        errors=errors,
                        warnings=warnings,
                        file_info={"file_name": os.path.basename(file_path)},
                    )
                    result.diagnostic = diag_svc.report_to_dict(report)
                    # 生成更详细的 error_message
                    detail_parts = []
                    for s in skipped_sheets[:3]:
                        detail_parts.append(f"工作表'{s['sheet_name']}': {s['reason']}")
                    if len(skipped_sheets) > 3:
                        detail_parts.append(f"... 以及其他 {len(skipped_sheets) - 3} 个工作表")
                    if detail_parts:
                        result.error_message = "未识别到标准财务报表格式。\n" + "\n".join(detail_parts)
                    logger.info(f"[Parser] 生成诊断报告: {report.summary}")
                except Exception as diag_err:
                    logger.warning(f"[Parser] 诊断服务调用失败: {diag_err}")
                # 尝试 LangChain 加载器作为 fallback（所有文件类型）
                logger.info(f"[Parser] 结构化解析未提取到数据，尝试 LangChain 加载器...")
                try:
                    from app.services.langchain_loader import get_langchain_loader
                    lc_loader = get_langchain_loader()
                    lc_result = lc_loader.load_file(file_path)
                    if lc_result.success and lc_result.documents:
                        full_text = "\n".join([d.content for d in lc_result.documents[:10]])
                        logger.info(
                            f"[Parser] LangChain 加载器提取了 {len(lc_result.documents)} 个文本块，"
                            f"共 {lc_result.total_chars} 字符"
                        )
                        # 将文本保存到 result.extra 中，供后续使用
                        result.extra = {
                            "langchain_text": full_text,
                            "total_chunks": len(lc_result.documents),
                            "total_chars": lc_result.total_chars,
                            "file_type": ext,
                        }
                        result.error_message = (
                            f"结构化解析未提取到财务报表数据，已通过 LangChain 提取 "
                            f"{lc_result.total_chars} 字符的文本内容。"
                            f"您可以在智能对话中直接提问，系统将自动检索文档内容。"
                        )
                    else:
                        logger.warning(f"[Parser] LangChain 加载器也失败了: {lc_result.error_message}")
                        result.error_message = (
                            f"结构化解析失败: {result.error_message or '未识别到财务报表'}。"
                            f"LangChain 加载也失败: {lc_result.error_message}"
                        )
                except Exception as e:
                    logger.warning(f"[Parser] LangChain 加载器异常: {e}")
                    result.error_message = (
                        f"结构化解析失败: {result.error_message or '未识别到财务报表'}。"
                        f"LangChain 加载器不可用: {e}"
                    )
                result.success = False
            else:
                # 计算整体置信度数值
                total_conf = sum(s.parse_confidence for s in result.statements)
                result.parse_confidence = round(total_conf / len(result.statements), 4)

        except ValueError as ve:
            logger.error(f"[Parser] 文件解析错误 {file_path}: {ve}")
            result.success = False
            result.error_message = str(ve)
        except Exception as e:
            logger.error(f"[Parser] 解析文件出错: {e}", exc_info=True)
            result.success = False
            result.error_message = f"解析出错: {str(e)}"

        return result

    def _parse_excel(self, file_path: str) -> List[ParsedStatement]:
        """
        解析Excel格式的财务报表（.xlsx/.xls）

        两阶段策略：
        1. 先用 data_only=True 读取缓存的数值
        2. 如果解析结果为0条，可能是因为公式无缓存值，回退到 data_only=False 重试

        Args:
            file_path: Excel文件路径

        Returns:
            List[ParsedStatement] 解析出的报表列表
        """
        statements: List[ParsedStatement] = []
        skipped_sheets: List[Dict[str, str]] = []  # 记录被跳过的sheet及原因

        # 阶段1：使用 data_only=True（读取缓存的数值，这是最常见的情况）
        wb = self._load_workbook_safe(file_path)
        try:
            statements, skipped_sheets = self._parse_workbook(wb, file_path)
        finally:
            wb.close()

        # 阶段2：如果阶段1没有解析出任何报表，尝试 data_only=False（公式无缓存值的情况）
        if not statements:
            logger.warning(
                f"[Parser] data_only=True 未解析到任何报表，"
                f"尝试 data_only=False 回退... 跳过原因: "
                + "; ".join(f"{s['sheet_name']}: {s['reason']}" for s in skipped_sheets[:5])
            )
            try:
                wb2 = self._load_workbook_safe(file_path, force_data_only_false=True)
                try:
                    statements2, skipped_sheets2 = self._parse_workbook(wb2, file_path)
                    if statements2:
                        logger.info(
                            f"[Parser] data_only=False 回退成功，解析到 "
                            f"{len(statements2)} 个报表"
                        )
                        statements = statements2
                        skipped_sheets = skipped_sheets2
                    else:
                        logger.warning(
                            f"[Parser] data_only=False 回退也失败，跳过原因: "
                            + "; ".join(f"{s['sheet_name']}: {s['reason']}" for s in skipped_sheets2[:5])
                        )
                finally:
                    wb2.close()
            except Exception as e:
                logger.warning(f"[Parser] data_only=False 回退加载失败: {e}")

        # 将跳过信息保存到返回结果中（通过外层 parse_file 设置）
        self._last_skipped_sheets = skipped_sheets

        return statements

    def _parse_workbook(self, wb, file_path: str) -> Tuple[List[ParsedStatement], List[Dict[str, str]]]:
        """
        遍历工作簿的所有Sheet并解析

        Returns:
            (解析出的报表列表, 被跳过的Sheet信息列表)
        """
        statements: List[ParsedStatement] = []
        skipped_sheets: List[Dict[str, str]] = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            # 记录前5行内容用于调试
            preview_rows = []
            for row in range(1, min(6, ws.max_row or 0) + 1):
                row_vals = []
                for col in range(1, min(8, ws.max_column or 0) + 1):
                    cell_val = ws.cell(row=row, column=col).value
                    if cell_val is not None:
                        val_str = str(cell_val)[:40]
                        row_vals.append(f"C{col}={val_str}")
                if row_vals:
                    preview_rows.append(f"  R{row}: {', '.join(row_vals)}")
            logger.info(
                f"[Parser] 正在解析 Sheet '{sheet_name}'，"
                f"行数={ws.max_row}，列数={ws.max_column}，"
                f"合并单元格={len(ws.merged_cells.ranges) if ws.merged_cells else 0}"
            )
            if preview_rows:
                logger.info(f"[Parser] Sheet '{sheet_name}' 内容预览:\n" + "\n".join(preview_rows))
            statement, skip_reason = self._parse_sheet(ws, sheet_name)
            if statement and len(statement.items) > 0:
                statements.append(statement)
                logger.info(
                    f"[Parser] Sheet '{sheet_name}' 解析成功，"
                    f"报表类型={statement.statement_type}，科目数={len(statement.items)}"
                )
            elif skip_reason:
                skipped_sheets.append({
                    "sheet_name": sheet_name,
                    "reason": skip_reason,
                })
                logger.warning(f"[Parser] 跳过 Sheet '{sheet_name}': {skip_reason}")

        return statements, skipped_sheets

    def _load_workbook_safe(self, file_path: str, force_data_only_false: bool = False):
        """
        安全加载 Excel 工作簿

        Args:
            file_path: Excel文件路径
            force_data_only_false: 强制使用 data_only=False（用于回退重试）

        Returns:
            openpyxl Workbook 对象
        """
        data_only = not force_data_only_false
        mode_label = "data_only=False(读取公式)" if force_data_only_false else "data_only=True(读取缓存值)"
        logger.info(f"[Parser] 加载工作簿: {mode_label}, 文件={os.path.basename(file_path)}")

        try:
            wb = load_workbook(file_path, data_only=data_only, read_only=False)
        except Exception as e:
            logger.error(f"[Parser] 工作簿加载失败: {e}")
            raise

        return wb

    def _parse_sheet(self, ws: Worksheet, sheet_name: str) -> Tuple[Optional[ParsedStatement], Optional[str]]:
        """
        解析单个Sheet，判断报表类型并提取数据

        Args:
            ws: openpyxl Worksheet 对象
            sheet_name: Sheet名称

        Returns:
            (ParsedStatement 或 None, 跳过原因 或 None)
        """
        # 预处理合并单元格：将值填充到所有合并区域
        self._fill_merged_cells(ws, sheet_name)

        # 第一步：识别报表类型
        statement_type = self._detect_statement_type(ws, sheet_name)
        if not statement_type:
            # 记录更多调试信息：Sheet 名和前几行内容
            sample_text = ""
            for row in range(1, min(6, ws.max_row or 0) + 1):
                for col in range(1, min(6, ws.max_column or 0) + 1):
                    v = ws.cell(row=row, column=col).value
                    if v and isinstance(v, str):
                        sample_text += v[:30] + " | "
            logger.warning(
                f"[Parser] Sheet '{sheet_name}' 报表类型识别失败。"
                f"Sheet名='{sheet_name}', 前5行采样='{sample_text[:200]}'"
            )
            return None, f"无法识别报表类型（Sheet名和内容均不包含资产负债表/利润表/现金流量表等关键词）"

        statement_name = STATEMENT_TYPE_NAMES.get(statement_type, statement_type)

        # 第二步：确定数据区域（科目名列和数值列）
        name_col, value_col, prev_value_col, data_start_row, data_end_row = (
            self._detect_data_columns(ws)
        )

        if name_col == 0 or value_col == 0 or data_start_row >= data_end_row:
            logger.warning(
                f"[Parser] Sheet '{sheet_name}' 数据列检测失败: "
                f"name_col={name_col}, value_col={value_col}, "
                f"data_start_row={data_start_row}, data_end_row={data_end_row}, "
                f"max_row={ws.max_row}, max_col={ws.max_column}"
            )
            return None, "数据列检测失败（未找到科目名列、数值列或数据区域）"

        # 第三步：提取并映射科目
        items = self._extract_items(
            ws, statement_type, name_col, value_col,
            prev_value_col, data_start_row, data_end_row, sheet_name
        )

        # 资产负债表右栏（负债和所有者权益）解析：左右分栏的报表需解析右栏
        if statement_type == "balance_sheet":
            secondary = self._detect_secondary_block(
                ws, name_col, value_col, prev_value_col, data_start_row, data_end_row
            )
            if secondary:
                r_name, r_val, r_prev, rsr, rer = secondary
                right_items = self._extract_items(
                    ws, statement_type, r_name, r_val, r_prev, rsr, rer, sheet_name
                )
                if right_items:
                    items = items + right_items
                    logger.info(
                        f"[Parser] Sheet '{sheet_name}' 资产负债表右栏解析到 "
                        f"{len(right_items)} 个科目"
                    )

        if not items:
            # 记录采样数据用于调试
            sample_items = []
            for row in range(data_start_row, min(data_start_row + 5, data_end_row + 1)):
                name_val = ws.cell(row=row, column=name_col).value
                val = ws.cell(row=row, column=value_col).value
                sample_items.append(f"R{row}: name='{str(name_val)[:30] if name_val else 'None'}', val='{str(val)[:30] if val is not None else 'None'}'")
            logger.warning(
                f"[Parser] Sheet '{sheet_name}' 未提取到有效科目（类型={statement_type}）。"
                f"数据范围: 行{data_start_row}-{data_end_row}, "
                f"科目列={name_col}, 数值列={value_col}。"
                f"采样: {'; '.join(sample_items)}"
            )
            return None, "未提取到有效科目（科目名称无法匹配标准科目词典，或数值格式无法识别）"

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
        ), None  # 成功时无跳过原因

    def _fill_merged_cells(self, ws: Worksheet, sheet_name: str = ""):
        """
        预处理合并单元格：将合并区域左上角的值填充到所有位置

        避免因合并单元格导致标题、科目名称、数值等数据丢失。
        注意：openpyxl 的 MergedCell 的 value 是只读的，
        因此需要先记录值，再取消合并，最后设置值。
        """
        if not ws.merged_cells:
            return

        merged_ranges = list(ws.merged_cells.ranges)
        # 先记录所有合并区域的左上角值
        merge_values = []
        for merged_range in merged_ranges:
            min_row = merged_range.min_row
            min_col = merged_range.min_col
            top_left_val = ws.cell(row=min_row, column=min_col).value
            if top_left_val is not None:
                merge_values.append((merged_range, top_left_val))

        if not merge_values:
            return

        # 取消所有合并（必须先取消合并才能设置 MergedCell 的值）
        for merged_range in merged_ranges:
            try:
                ws.unmerge_cells(range_string=str(merged_range))
            except Exception:
                pass

        # 填充值到原合并区域的所有单元格
        filled_count = 0
        for merged_range, top_left_val in merge_values:
            for row in range(merged_range.min_row, merged_range.max_row + 1):
                for col in range(merged_range.min_col, merged_range.max_col + 1):
                    if row == merged_range.min_row and col == merged_range.min_col:
                        continue  # 跳过左上角本身
                    cell = ws.cell(row=row, column=col)
                    if cell.value is None:
                        cell.value = top_left_val
                        filled_count += 1

        if filled_count > 0:
            logger.info(
                f"[Parser] Sheet '{sheet_name}' 处理了 {len(merge_values)} 个合并区域，"
                f"填充了 {filled_count} 个单元格"
            )

    def _detect_statement_type(self, ws: Worksheet, sheet_name: str) -> Optional[str]:
        """
        识别报表类型

        先根据Sheet名判断，再根据内容特征判断，最后根据科目名称推断。
        """
        sheet_name_lower = sheet_name.lower()

        # 1. 根据Sheet名匹配
        for stmt_type, keywords in STATEMENT_TYPE_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in sheet_name_lower:
                    logger.info(f"[Parser] Sheet名匹配报表类型: {sheet_name} -> {stmt_type}")
                    return stmt_type

        # 2. 根据前20行内容匹配（扩展范围）
        max_rows = min(20, ws.max_row or 0)
        header_text = ""
        for row in range(1, max_rows + 1):
            for col in range(1, min(15, ws.max_column or 5) + 1):
                cell_val = ws.cell(row=row, column=col).value
                if cell_val and isinstance(cell_val, str):
                    header_text += cell_val + " "

        header_text_lower = header_text.lower()
        for stmt_type, keywords in STATEMENT_TYPE_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in header_text_lower:
                    logger.info(f"[Parser] 内容匹配报表类型: {sheet_name} -> {stmt_type}")
                    return stmt_type

        # 3. 回退：根据科目名称内容推断报表类型
        #    扫描前50行第一列，根据科目名称特征推断
        inferred_type = self._infer_statement_type_from_subjects(ws, sheet_name)
        if inferred_type:
            logger.info(f"[Parser] 科目名称推断报表类型: {sheet_name} -> {inferred_type}")
            return inferred_type

        return None

    def _infer_statement_type_from_subjects(self, ws: Worksheet, sheet_name: str) -> Optional[str]:
        """
        根据科目名称内容推断报表类型（回退策略）

        扫描前50行第1列，根据科目名称关键词匹配来推断报表类型。
        例如：包含"货币资金"、"应收账款"、"固定资产" → 资产负债表
              包含"营业收入"、"营业成本"、"净利润" → 利润表
              包含"经营活动"、"投资活动"、"筹资活动" → 现金流量表
        """
        max_row = min(ws.max_row or 0, 50)
        if max_row == 0:
            return None

        # 收集所有文本内容
        all_text = ""
        for row in range(1, max_row + 1):
            for col in range(1, min(ws.max_column or 5, 5) + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str):
                    all_text += val + " "

        if not all_text.strip():
            return None

        # 定义每种报表类型的特征科目关键词
        stmt_subject_keywords: Dict[str, List[str]] = {
            "balance_sheet": [
                "货币资金", "应收账款", "固定资产", "无形资产", "存货",
                "流动负债", "短期借款", "应付账款", "所有者权益", "实收资本",
                "资产总计", "负债合计", "流动资产", "非流动资产",
                "应收票据", "预付款项", "其他应收款", "长期股权投资",
                "在建工程", "递延所得税", "应付票据", "预收款项",
                "应付职工薪酬", "应交税费", "长期借款", "资本公积",
                "盈余公积", "未分配利润", "一年内到期",
            ],
            "income_statement": [
                "营业收入", "营业成本", "销售费用", "管理费用", "财务费用",
                "投资收益", "营业利润", "利润总额", "所得税费用", "净利润",
                "主营业务收入", "主营业务成本", "税金及附加", "研发费用",
                "资产减值损失", "公允价值变动", "营业外收入", "营业外支出",
                "每股收益", "综合收益",
            ],
            "cash_flow_statement": [
                "经营活动", "投资活动", "筹资活动", "现金流量",
                "销售商品、提供劳务", "收到的税费返还", "购买商品、接受劳务",
                "支付给职工", "支付的各项税费", "收回投资",
                "取得投资收益", "处置固定资产", "取得借款",
                "偿还债务", "分配股利", "现金及现金等价物",
                "汇率变动", "期初现金", "期末现金",
            ],
        }

        # 计算每种类型的匹配得分
        scores: Dict[str, int] = {}
        for stmt_type, keywords in stmt_subject_keywords.items():
            score = 0
            for kw in keywords:
                if kw in all_text:
                    score += 1
            if score > 0:
                scores[stmt_type] = score

        if not scores:
            logger.debug(f"[Parser] Sheet '{sheet_name}' 科目名称推断失败：无匹配关键词")
            return None

        # 返回得分最高的类型（需要至少匹配2个关键词才可信）
        best_type = max(scores, key=scores.get)
        best_score = scores[best_type]
        if best_score < 2:
            logger.debug(
                f"[Parser] Sheet '{sheet_name}' 科目名称推断得分过低: "
                + ", ".join(f"{t}={s}" for t, s in scores.items())
            )
            return None

        logger.info(
            f"[Parser] Sheet '{sheet_name}' 科目名称推断: "
            + ", ".join(f"{t}={s}" for t, s in sorted(scores.items(), key=lambda x: -x[1]))
        )
        return best_type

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
        # 第一优先级：查找"项目"/"科目"/"项目名称"等实际科目名列
        primary_keywords = ["项目", "科目", "项目名称", "项 目", "项 目 名 称"]
        for row in range(1, min(20, max_row) + 1):
            for col in range(1, min(max_col, 10) + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str):
                    val_clean = val.strip()
                    if any(kw in val_clean for kw in primary_keywords):
                        name_col = col
                        header_row = row
                        break
            if name_col > 0:
                break

        # 第二优先级：如果只找到"行次"列，继续向右找实际的科目名列
        if name_col == 0:
            for row in range(1, min(20, max_row) + 1):
                for col in range(1, min(max_col, 10) + 1):
                    val = ws.cell(row=row, column=col).value
                    if val and isinstance(val, str):
                        val_clean = val.strip()
                        if "行次" in val_clean:
                            # "行次"列找到了，继续向右找科目名列
                            for next_col in range(col + 1, min(max_col, 10) + 1):
                                next_val = ws.cell(row=row, column=next_col).value
                                if next_val and isinstance(next_val, str):
                                    next_clean = next_val.strip()
                                    if any(kw in next_clean for kw in primary_keywords):
                                        name_col = next_col
                                        header_row = row
                                        break
                            # 没找到的话，默认行次右侧第一列为科目列
                            if name_col == 0 and col + 1 <= max_col:
                                name_col = col + 1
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
        # 使用 _to_float 转换，支持数字、字符串数字、百分比、公式结果等格式
        numeric_cols = []
        for col in range(name_col + 1, min(max_col, name_col + 6) + 1):
            numeric_count = 0
            for row in range(header_row + 1, min(header_row + 20, max_row) + 1):
                val = ws.cell(row=row, column=col).value
                float_val = self._to_float(val)
                if float_val is not None and float_val != 0:
                    numeric_count += 1
            if numeric_count >= 3:
                numeric_cols.append((col, numeric_count))

        if not numeric_cols:
            # 尝试查找包含0的列（也使用 _to_float 转换）
            for col in range(name_col + 1, min(max_col, name_col + 6) + 1):
                numeric_count = 0
                for row in range(header_row + 1, min(header_row + 20, max_row) + 1):
                    val = ws.cell(row=row, column=col).value
                    float_val = self._to_float(val)
                    if float_val is not None:
                        numeric_count += 1
                if numeric_count >= 3:
                    numeric_cols.append((col, numeric_count))

        # 排序：先按列号（科目列右边的紧邻列优先，通常是同一栏的 本期/上期 或 期末/年初）
        numeric_cols.sort(key=lambda x: x[0])

        # 通过表头语义确定"本期/期末"与"上期/年初"，避免列方向被位置启发式判反
        label_header = self._find_header_row(ws)
        labeled = [(col, cnt) for col, cnt in numeric_cols
                   if self._col_dir(ws, label_header, col)]

        if len(labeled) >= 2:
            # 优先使用两侧都有明确方向标记的列（能正确区分本期/上期）
            sel = sorted(labeled)[:2]
            pair = self._label_pair(ws, label_header, sel[0][0], sel[1][0])
            if pair:
                value_col, prev_value_col = pair[0], pair[1]
        if value_col == 0 and len(numeric_cols) >= 2:
            # 表头无标记时，退回"走右列=本期/期末、左列=上期/年初"的位置启发式
            pair = self._label_pair(
                ws, label_header, numeric_cols[0][0], numeric_cols[1][0]
            )
            if pair:
                value_col, prev_value_col = pair[0], pair[1]
            else:
                value_col = max(numeric_cols[0][0], numeric_cols[1][0])
                prev_value_col = min(numeric_cols[0][0], numeric_cols[1][0])
        elif value_col == 0 and len(numeric_cols) == 1:
            value_col = numeric_cols[0][0]
            prev_value_col = 0
        elif value_col == 0:
            # 实在找不到，用科目列右边第一列
            value_col = name_col + 1
            prev_value_col = 0

        # 找数据起始行和结束行
        # 使用 _to_float 进行数值检测，兼容字符串数字、百分比等格式
        data_start_row = header_row + 1 if header_row > 0 else 1
        for row in range(data_start_row, min(max_row, 30) + 1):
            name_val = ws.cell(row=row, column=name_col).value
            val = ws.cell(row=row, column=value_col).value
            if name_val and isinstance(name_val, str) and name_val.strip():
                float_val = self._to_float(val)
                if float_val is not None or val is not None:
                    data_start_row = row
                    break

        # 找数据结束行：从底部往上找
        for row in range(max_row, data_start_row, -1):
            name_val = ws.cell(row=row, column=name_col).value
            if name_val and isinstance(name_val, str) and name_val.strip():
                val = ws.cell(row=row, column=value_col).value
                float_val = self._to_float(val)
                if float_val is not None or val is not None:
                    data_end_row = row
                    break

        if data_end_row == 0:
            data_end_row = max_row

        return name_col, value_col, prev_value_col, data_start_row, data_end_row

    # ---------------- 表头方向语义检测 ----------------
    # 财务报表常用列方向：本期金额/期末余额=本期(当期值)，上期金额/年初余额=上期
    CURRENT_HEADER_KWS = [
        "本期金额", "本年金额", "本月金额", "本期数", "本年数", "本期", "本年", "本月",
        "期末余额", "期末数", "期末",
    ]
    PREVIOUS_HEADER_KWS = [
        "上期金额", "上年金额", "上月金额", "上期数", "上年数", "上期", "上年", "上月",
        "期初余额", "期初数", "期初", "年初余额", "年初数", "年初",
    ]

    def _find_header_row(self, ws: Worksheet) -> int:
        """定位表头行（含"本期金额/上期金额/期末余额/年初余额/项目/科目"等字样）"""
        all_kws = self.CURRENT_HEADER_KWS + self.PREVIOUS_HEADER_KWS + ["项目", "科目"]
        for row in range(1, min(8, ws.max_row or 0) + 1):
            for col in range(1, min(ws.max_column or 0, 12) + 1):
                val = ws.cell(row=row, column=col).value
                if val and isinstance(val, str):
                    txt = str(val).strip()
                    if any(kw in txt for kw in all_kws):
                        # 命中后还需该行下方存在数据，仅用表头行/标题行
                        return row
        return 0

    def _col_dir(self, ws: Worksheet, header_row: int, col: int) -> Optional[str]:
        """返回该数值列的方向标记："current"(本期/期末) / "previous"(上期/年初) / None"""
        if header_row <= 0:
            return None
        for r in range(max(1, header_row - 1), header_row + 1):
            val = ws.cell(row=r, column=col).value
            if val is None:
                continue
            txt = str(val).strip()
            if any(kw in txt for kw in self.PREVIOUS_HEADER_KWS):
                return "previous"
            if any(kw in txt for kw in self.CURRENT_HEADER_KWS):
                return "current"
        return None

    def _label_pair(self, ws: Worksheet, header_row: int, col_a: int, col_b: int):
        """根据表头把两列标为 (本期/期末列, 上期/年初列)；无法判定时返回 None"""
        if col_a <= 0 or col_b <= 0:
            return None
        a_dir = self._col_dir(ws, header_row, col_a)
        b_dir = self._col_dir(ws, header_row, col_b)
        if a_dir == "current" and b_dir == "previous":
            return col_a, col_b
        if a_dir == "previous" and b_dir == "current":
            return col_b, col_a
        if (a_dir is not None and b_dir is None) or (a_dir is None and b_dir is not None):
            # 仅一列有标记时，有标记者视为本期/期末
            return (col_a if a_dir == "current" else col_b,
                    col_b if a_dir == "current" else col_a)
        return None

    def _detect_secondary_block(
        self, ws: Worksheet, name_col: int, value_col: int,
        prev_value_col: int, data_start_row: int, data_end_row: int
    ):
        """
        识别资产负债表右栏（负债和所有者权益栏）：
        在主栏数值列右侧寻找另一个 科目列 + 2 个数值列（期末/年初）。
        返回 (右科目列, 右期末列, 右年初列, 数据起始行, 数据结束行)；找不到返回 None。
        """
        if not (name_col and value_col and prev_value_col):
            return None
        max_col = ws.max_column or 0
        left_num_max = max(value_col, prev_value_col)
        label_header = self._find_header_row(ws)

        # 右栏数值列：主栏数值列右侧、数据行内数量>=3 的列
        right_numeric = []
        for col in range(left_num_max + 1, min(max_col, left_num_max + 16) + 1):
            cnt = 0
            for row in range(data_start_row, min(data_start_row + 20, data_end_row + 1) + 1):
                if self._to_float(ws.cell(row=row, column=col).value) is not None:
                    cnt += 1
            if cnt >= 3:
                right_numeric.append((col, cnt))
        if len(right_numeric) < 2:
            return None
        right_numeric.sort(key=lambda x: x[0])
        r_val, r_prev = 0, 0
        pair = self._label_pair(ws, label_header, right_numeric[0][0], right_numeric[1][0])
        if pair:
            r_val, r_prev = pair
        else:
            r_val = max(right_numeric[0][0], right_numeric[1][0])
            r_prev = min(right_numeric[0][0], right_numeric[1][0])

        # 右科目列：位于主栏数值列与右期末列之间、数据行内有文本内容的列
        r_name = 0
        for col in range(left_num_max + 1, r_val):
            str_cnt = 0
            for row in range(data_start_row, data_end_row + 1):
                v = ws.cell(row=row, column=col).value
                if v is not None and isinstance(v, str) and v.strip():
                    str_cnt += 1
            if str_cnt >= 3:
                r_name = col
                break
        if r_name == 0:
            r_name = r_val - 1 if r_val > 2 else 0
        if r_name <= 0:
            return None

        return r_name, r_val, r_prev, data_start_row, data_end_row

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

        logger.info(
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

        去除空格、行号前缀、特殊符号等，但保留科目名称中的数字（如"1年内到期的非流动资产"）。
        """
        if not name:
            return ""

        # 去除首尾空格
        name = name.strip()

        # 去除行号前缀，如 "1、" "2." "1)" "(1)" "（1）"
        # 只匹配数字+标点符号的行号格式，不匹配数字+中文的科目名
        name = re.sub(r'^[\d]+[、\s\.\)）]|^[（(][\d]+[）)]\s?', '', name)

        # 去除中文序号前缀，如 "一、" "二、" "（一）" "(1)" "一、"
        name = re.sub(r'^[一二三四五六七八九十]+[、，\s]?|^[（(][一二三四五六七八九十\d]+[）)]\s?', '', name)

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

            # 百分比格式：12.5% -> 0.125
            if s.endswith('%'):
                s = s[:-1].strip()
                try:
                    return float(s) / 100.0
                except ValueError:
                    return None

            # 负数在后面的格式：123.45- -> -123.45
            if s.endswith('-') and len(s) > 1:
                s = '-' + s[:-1]

            # 去除千分位逗号和空格分隔
            s = s.replace(',', '').replace('，', '').replace(' ', '')

            # 负数用括号表示，如 (123.45)
            if s.startswith('(') and s.endswith(')'):
                s = '-' + s[1:-1]

            # 去除货币符号
            s = s.replace('￥', '').replace('¥', '').replace('$', '')

            # 去除单位后缀（万元、元等）
            s = re.sub(r'[元万元]$', '', s)

            # 科学计数法：1.23E+06 -> 1230000
            if re.match(r'^-?[\d.]+[eE][+-]?\d+$', s):
                try:
                    return float(s)
                except ValueError:
                    pass

            # 尝试提取纯数字（处理混合文字如 "约1,234万元"）
            if not re.match(r'^-?[\d.]+$', s):
                match = re.search(r'-?[\d,.]+', s)
                if match:
                    s = match.group().replace(',', '').replace('，', '')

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

    # ========================================================================
    # CSV 解析器
    # ========================================================================

    def _parse_csv(self, file_path: str) -> List[ParsedStatement]:
        """
        解析CSV格式的财务报表

        处理流程：
        1. 自动检测文件编码
        2. 识别表头行和数据列
        3. 提取科目名称和金额
        4. 映射到标准科目体系

        Args:
            file_path: CSV文件路径

        Returns:
            List[ParsedStatement] 解析出的报表列表
        """
        # 1. 检测文件编码
        encoding = self._detect_csv_encoding(file_path)
        logger.info(f"[CSV Parser] 检测到文件编码: {encoding}")

        # 2. 尝试用多种编码读取
        rows = None
        encodings_to_try = [encoding, "utf-8", "gbk", "gb18030", "utf-8-sig"]
        for enc in encodings_to_try:
            if not enc:
                continue
            try:
                with open(file_path, "r", encoding=enc, newline="") as f:
                    reader = csv.reader(f)
                    rows = list(reader)
                logger.info(f"[CSV Parser] 使用编码 {enc} 成功读取文件")
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
            except Exception as e:
                logger.debug(f"[CSV Parser] 编码 {enc} 读取失败: {e}")
                continue

        if rows is None:
            raise ValueError("无法识别CSV文件编码，请将文件另存为UTF-8编码后重新上传")

        if not rows:
            raise ValueError("CSV文件内容为空")

        # 3. 识别报表类型
        statement_type = self._detect_csv_statement_type(rows)
        statement_name = STATEMENT_TYPE_NAMES.get(statement_type, "财务报表")

        # 4. 识别表头行和数据列
        header_row_idx, name_col, value_col, prev_value_col = self._detect_csv_columns(rows)

        if name_col < 0 or value_col < 0:
            logger.warning("[CSV Parser] 未能识别有效的数据列")
            raise ValueError("CSV文件格式不正确，未能识别科目列和金额列")

        # 5. 提取科目数据
        items: List[ParsedItem] = []
        subjects_list = STATEMENT_SUBJECTS.get(statement_type, BALANCE_SHEET_SUBJECTS)
        subject_map = self._subject_maps.get(statement_type, {})

        # 检测货币单位和期间
        currency_unit = "元"
        period_text = ""
        for i, row in enumerate(rows[:min(header_row_idx, 15)]):
            row_text = " ".join(str(c) for c in row if c)
            if "万元" in row_text:
                currency_unit = "万元"
            m = re.search(r'(\d{4})\s*年度?', row_text)
            if m:
                period_text = f"{m.group(1)}年度"
            m = re.search(r'(\d{4})\s*年\s*(\d{1,2})\s*月', row_text)
            if m:
                period_text = f"{m.group(1)}年{m.group(2)}月"

        data_start_row = header_row_idx + 1
        data_end_row = len(rows)

        for row_idx in range(data_start_row, data_end_row):
            row = rows[row_idx]
            if name_col >= len(row):
                continue

            raw_name = row[name_col]
            if raw_name is None or (isinstance(raw_name, str) and not raw_name.strip()):
                continue

            raw_name_str = str(raw_name).strip()
            clean_name = self._clean_subject_name(raw_name_str)
            if not clean_name:
                continue

            # 获取金额
            value = self._get_csv_cell_value(row, value_col)
            prev_value = self._get_csv_cell_value(row, prev_value_col) if prev_value_col >= 0 else None

            # 跳过没有数值的行
            if value is None and prev_value is None:
                continue

            # 科目匹配
            std_name, std_code, confidence = self._match_subject(
                clean_name, statement_type, subject_map, subjects_list
            )

            if confidence > 0:
                item = ParsedItem(
                    subject_name=std_name,
                    subject_code=std_code,
                    subject_name_raw=raw_name_str,
                    value=value,
                    previous_value=prev_value,
                    cell_address=f"R{row_idx+1}C{value_col+1}",
                    row=row_idx + 1,
                    col=value_col + 1,
                    confidence=confidence,
                )
                items.append(item)

        if not items:
            # 如果没有匹配到，尝试使用所有三种报表类型进行匹配
            for stmt_type in ["balance_sheet", "income_statement", "cash_flow_statement"]:
                subjects_list_candidate = STATEMENT_SUBJECTS[stmt_type]
                subject_map_candidate = self._subject_maps[stmt_type]
                candidate_items: List[ParsedItem] = []

                for row_idx in range(data_start_row, data_end_row):
                    row = rows[row_idx]
                    if name_col >= len(row):
                        continue
                    raw_name = row[name_col]
                    if raw_name is None or (isinstance(raw_name, str) and not raw_name.strip()):
                        continue
                    raw_name_str = str(raw_name).strip()
                    clean_name = self._clean_subject_name(raw_name_str)
                    if not clean_name:
                        continue
                    value = self._get_csv_cell_value(row, value_col)
                    prev_value = self._get_csv_cell_value(row, prev_value_col) if prev_value_col >= 0 else None
                    if value is None and prev_value is None:
                        continue
                    std_name, std_code, confidence = self._match_subject(
                        clean_name, stmt_type, subject_map_candidate, subjects_list_candidate
                    )
                    if confidence > 0:
                        candidate_items.append(ParsedItem(
                            subject_name=std_name,
                            subject_code=std_code,
                            subject_name_raw=raw_name_str,
                            value=value,
                            previous_value=prev_value,
                            cell_address=f"R{row_idx+1}C{value_col+1}",
                            row=row_idx + 1,
                            col=value_col + 1,
                            confidence=confidence,
                        ))

                if len(candidate_items) > len(items):
                    items = candidate_items
                    statement_type = stmt_type
                    statement_name = STATEMENT_TYPE_NAMES.get(stmt_type, "财务报表")

        if not items:
            raise ValueError("CSV文件中未能识别到有效的财务科目数据")

        confidences = [item.confidence for item in items]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0

        statement = ParsedStatement(
            statement_type=statement_type,
            statement_name=statement_name,
            sheet_name="CSV",
            items=items,
            total_items=len(items),
            parse_confidence=round(avg_confidence, 4),
            data_start_row=data_start_row + 1,
            data_end_row=data_end_row,
            value_col=value_col + 1,
            prev_value_col=prev_value_col + 1 if prev_value_col >= 0 else 0,
            currency_unit=currency_unit,
            period_text=period_text,
        )

        logger.info(f"[CSV Parser] 解析完成，共提取 {len(items)} 个科目，报表类型: {statement_type}")
        return [statement]

    def _detect_csv_encoding(self, file_path: str) -> str:
        """检测CSV文件编码"""
        with open(file_path, "rb") as f:
            raw_data = f.read(10000)
        result = chardet.detect(raw_data)
        encoding = result.get("encoding", "utf-8")
        # chardet有时会检测到GB2312，映射到gbk/GB18030以获得更好的兼容性
        if encoding and encoding.lower() in ("gb2312", "gbk"):
            encoding = "gb18030"
        if encoding and encoding.lower() == "ascii":
            encoding = "utf-8"
        return encoding or "utf-8"

    def _detect_csv_statement_type(self, rows: List[List[str]]) -> str:
        """根据CSV内容识别报表类型"""
        header_text = ""
        for row in rows[:min(20, len(rows))]:
            for cell in row[:10]:
                if cell:
                    header_text += str(cell) + " "

        header_text_lower = header_text.lower()
        for stmt_type, keywords in STATEMENT_TYPE_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in header_text_lower:
                    return stmt_type

        # 默认返回资产负债表
        return "balance_sheet"

    def _detect_csv_columns(self, rows: List[List[str]]) -> Tuple[int, int, int, int]:
        """
        检测CSV中的表头行和数据列

        Returns:
            (header_row_idx, name_col, value_col, prev_value_col)
            列索引从0开始，-1表示未找到
        """
        header_keywords = ["项目", "科目", "行次", "科目名称", "项 目", "项目名称"]
        header_row_idx = -1
        name_col = -1

        max_scan_rows = min(30, len(rows))

        # 找表头行
        for i in range(max_scan_rows):
            row = rows[i]
            for j, cell in enumerate(row[:10]):
                if cell and isinstance(cell, str):
                    cell_clean = cell.strip()
                    if any(kw in cell_clean for kw in header_keywords):
                        # 验证：该行之后有数值列
                        has_numeric_after = False
                        for check_row in rows[i+1:i+10]:
                            for k in range(j+1, min(len(check_row), j+6)):
                                if k < len(check_row) and self._is_numeric_string(check_row[k]):
                                    has_numeric_after = True
                                    break
                            if has_numeric_after:
                                break
                        if has_numeric_after or i < 15:
                            header_row_idx = i
                            name_col = j
                            break
            if header_row_idx >= 0:
                break

        # 如果没找到明确表头，默认第0列是科目列，寻找第一行有科目关键词的行
        if name_col < 0:
            name_col = 0
            for i in range(min(20, len(rows))):
                row = rows[i]
                if row and any(c and isinstance(c, str) and ("合计" in c or "总计" in c) for c in row):
                    header_row_idx = max(0, i - 5)
                    break
            if header_row_idx < 0:
                header_row_idx = 0

        # 找数值列
        value_col = -1
        prev_value_col = -1
        numeric_cols: List[Tuple[int, int]] = []  # (col_idx, numeric_count)

        start_col = name_col + 1 if name_col >= 0 else 1
        max_col = 0
        for row in rows[header_row_idx+1:header_row_idx+20]:
            max_col = max(max_col, len(row))

        # 识别需要排除的非金额列（如行次、序号列）
        skip_cols = set()
        if header_row_idx >= 0:
            header_row = rows[header_row_idx]
            for j, cell in enumerate(header_row):
                if cell and isinstance(cell, str):
                    cell_lower = cell.strip()
                    if any(kw in cell_lower for kw in ["行次", "序号", "编号", "No", "NO", "行 次", "行"]):
                        skip_cols.add(j)

        for col in range(start_col, min(max_col, start_col + 8)):
            if col in skip_cols:
                continue
            numeric_count = 0
            col_values: List[float] = []
            for row in rows[header_row_idx+1:min(header_row_idx+25, len(rows))]:
                if col < len(row) and self._is_numeric_string(row[col]):
                    numeric_count += 1
                    val = self._to_float(row[col])
                    if val is not None:
                        col_values.append(val)
            # 检测是否为行次列：值为从1开始的严格连续递增整数，且最大值等于行数
            is_row_index_col = False
            if col_values and len(col_values) >= 2:
                sorted_vals = sorted(set(col_values))
                # 检查是否是1,2,3,...,N的序列
                if (len(sorted_vals) == len(col_values) and
                    sorted_vals[0] == 1 and
                    all(sorted_vals[i] == i + 1 for i in range(len(sorted_vals)))):
                    is_row_index_col = True
            if numeric_count >= 2 and not is_row_index_col:
                numeric_cols.append((col, numeric_count))

        # 排序：数值多的列优先
        numeric_cols.sort(key=lambda x: x[1], reverse=True)

        # 通过表头语义判断当前期列和上期列
        current_col_by_header = -1
        prev_col_by_header = -1
        if header_row_idx >= 0:
            header_row = rows[header_row_idx]
            current_keywords = ["期末余额", "期末数", "期末", "本期金额", "本期数", "本期", "年末余额", "年末数", "本月数", "本年金额", "本年数", "本年"]
            prev_keywords = ["期初余额", "期初数", "期初", "上期金额", "上期数", "上期", "年初余额", "年初数", "上月数", "上年金额", "上年数", "上年"]
            for col_idx, _ in numeric_cols:
                if col_idx < len(header_row) and header_row[col_idx]:
                    header_text = str(header_row[col_idx]).strip()
                    if any(kw in header_text for kw in current_keywords):
                        current_col_by_header = col_idx
                    if any(kw in header_text for kw in prev_keywords):
                        prev_col_by_header = col_idx

        if current_col_by_header >= 0 and prev_col_by_header >= 0:
            value_col = current_col_by_header
            prev_value_col = prev_col_by_header
        elif len(numeric_cols) >= 2:
            # 通常右边的列是本期/期末数
            cols_sorted = sorted([numeric_cols[0][0], numeric_cols[1][0]])
            prev_value_col = cols_sorted[0]
            value_col = cols_sorted[1]
        elif len(numeric_cols) == 1:
            value_col = numeric_cols[0][0]
            prev_value_col = -1
        else:
            value_col = name_col + 1 if name_col >= 0 else 1
            prev_value_col = -1

        return header_row_idx, name_col, value_col, prev_value_col

    def _is_numeric_string(self, value: Any) -> bool:
        """判断一个值是否是数值（包括带格式的字符串）"""
        if value is None:
            return False
        if isinstance(value, (int, float)):
            return True
        if isinstance(value, str):
            s = value.strip()
            if not s:
                return False
            # 去除千分位逗号和货币符号
            s = s.replace(",", "").replace("，", "").replace("￥", "").replace("¥", "").replace("$", "")
            # 处理括号负数
            if s.startswith("(") and s.endswith(")"):
                s = "-" + s[1:-1]
            try:
                float(s)
                return True
            except ValueError:
                return False
        return False

    def _get_csv_cell_value(self, row: List[str], col_idx: int) -> Optional[float]:
        """安全获取CSV单元格的数值"""
        if col_idx < 0 or col_idx >= len(row):
            return None
        return self._to_float(row[col_idx])

    # ========================================================================
    # PDF 解析器
    # ========================================================================

    def _parse_pdf(self, file_path: str) -> Tuple[List[ParsedStatement], str]:
        """
        解析PDF格式的财务报表

        使用 pdfplumber 提取PDF中的表格数据，识别财务科目并映射到标准科目体系。

        Args:
            file_path: PDF文件路径

        Returns:
            Tuple[List[ParsedStatement], str] (报表列表, 置信度标签)

        Raises:
            ValueError: 无法导入pdfplumber或未检测到有效财务表格
        """
        try:
            import pdfplumber
        except ImportError:
            raise ValueError(
                "PDF解析依赖 pdfplumber 未安装，请运行: pip install pdfplumber"
            )

        statements: List[ParsedStatement] = []
        all_items: List[ParsedItem] = []
        all_tables_data: List[List[List[Optional[str]]]] = []

        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    try:
                        tables = page.extract_tables()
                    except Exception as e:
                        logger.warning(f"[PDF Parser] 第{page_num}页表格提取失败: {e}")
                        continue

                    for table_idx, table in enumerate(tables):
                        if not table:
                            continue
                        # 过滤空行和过短的行
                        cleaned_table = self._clean_pdf_table(table)
                        if len(cleaned_table) >= 3:  # 至少有表头+几行数据
                            all_tables_data.append(cleaned_table)
                            logger.debug(
                                f"[PDF Parser] 第{page_num}页表格{table_idx+1}: "
                                f"{len(cleaned_table)}行 x {len(cleaned_table[0]) if cleaned_table else 0}列"
                            )
        except Exception as e:
            logger.error(f"[PDF Parser] PDF文件打开失败: {e}", exc_info=True)
            raise ValueError(f"无法打开PDF文件: {str(e)}")

        if not all_tables_data:
            raise ValueError("PDF中未检测到可提取的财务表格，建议上传Excel版本")

        # 提取所有页面文本，用于检测全局元信息（货币单位、期间等）
        global_currency = "元"
        global_period = ""
        try:
            with pdfplumber.open(file_path) as pdf:
                all_text = ""
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        all_text += text + "\n"
                if "万元" in all_text:
                    global_currency = "万元"
                # 检测期间：优先匹配 "2024年1月1日 至 2024年12月31日" 格式
                m = re.search(r'(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日.*?(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日', all_text)
                if m:
                    global_period = f"{m.group(1)}年度"
                else:
                    m = re.search(r'(\d{4})\s*年度?', all_text)
                    if m:
                        global_period = f"{m.group(1)}年度"
        except Exception as e:
            logger.warning(f"[PDF Parser] 全局文本提取失败: {e}")

        # 按报表类型分组匹配结果: {statement_type: (best_items, best_currency, best_period)}
        type_results: Dict[str, Tuple[List[ParsedItem], str, str, int]] = {}

        # 第一轮：按检测到的报表类型匹配
        for table in all_tables_data:
            # 识别报表类型
            table_text = ""
            for row in table[:10]:
                for cell in row[:10]:
                    if cell:
                        table_text += str(cell) + " "

            detected_type = "balance_sheet"
            for stmt_type, keywords in STATEMENT_TYPE_KEYWORDS.items():
                for kw in keywords:
                    if kw.lower() in table_text.lower():
                        detected_type = stmt_type
                        break
                if detected_type != "balance_sheet":
                    break

            # 检测货币单位和期间（优先使用表格内检测，fallback到全局）
            currency_unit = global_currency
            period_text = global_period
            if "万元" in table_text:
                currency_unit = "万元"
            m = re.search(r'(\d{4})\s*年度?', table_text)
            if m:
                period_text = f"{m.group(1)}年度"

            # 识别表头行和数据列
            header_idx, name_col, value_col, prev_value_col = self._detect_pdf_table_columns(table)

            if name_col < 0 or value_col < 0:
                continue

            subjects_list = STATEMENT_SUBJECTS.get(detected_type, BALANCE_SHEET_SUBJECTS)
            subject_map = self._subject_maps.get(detected_type, {})

            items: List[ParsedItem] = []
            for row_idx in range(header_idx + 1, len(table)):
                row = table[row_idx]
                if name_col >= len(row) or row[name_col] is None:
                    continue

                raw_name = str(row[name_col]).strip() if row[name_col] else ""
                clean_name = self._clean_subject_name(raw_name)
                if not clean_name:
                    continue

                value = None
                if value_col < len(row) and row[value_col] is not None:
                    value = self._to_float(str(row[value_col]))

                prev_value = None
                if prev_value_col >= 0 and prev_value_col < len(row) and row[prev_value_col] is not None:
                    prev_value = self._to_float(str(row[prev_value_col]))

                if value is None and prev_value is None:
                    continue

                std_name, std_code, confidence = self._match_subject(
                    clean_name, detected_type, subject_map, subjects_list
                )

                if confidence > 0:
                    item = ParsedItem(
                        subject_name=std_name,
                        subject_code=std_code,
                        subject_name_raw=raw_name,
                        value=value,
                        previous_value=prev_value,
                        cell_address=f"PDF_T{len(all_tables_data)}_R{row_idx+1}",
                        row=row_idx + 1,
                        col=value_col + 1,
                        confidence=confidence,
                    )
                    items.append(item)

            if items:
                existing = type_results.get(detected_type)
                if not existing or len(items) > existing[3]:
                    type_results[detected_type] = (items, currency_unit, period_text, len(items))

        # 第二轮：对未分类或匹配不足的表格，尝试跨报表类型匹配
        all_type_keys = ["balance_sheet", "income_statement", "cash_flow_statement"]
        for table in all_tables_data:
            table_text = ""
            for row in table[:10]:
                for cell in row[:10]:
                    if cell:
                        table_text += str(cell) + " "

            for stmt_type in all_type_keys:
                existing = type_results.get(stmt_type)
                if existing and existing[3] >= 10:
                    continue  # 已有足够匹配，跳过

                subjects_list = STATEMENT_SUBJECTS[stmt_type]
                subject_map = self._subject_maps[stmt_type]

                header_idx, name_col, value_col, prev_value_col = self._detect_pdf_table_columns(table)
                if name_col < 0 or value_col < 0:
                    continue

                items = []
                for row_idx in range(header_idx + 1, len(table)):
                    row = table[row_idx]
                    if name_col >= len(row) or row[name_col] is None:
                        continue
                    raw_name = str(row[name_col]).strip() if row[name_col] else ""
                    clean_name = self._clean_subject_name(raw_name)
                    if not clean_name:
                        continue
                    value = self._to_float(str(row[value_col])) if value_col < len(row) and row[value_col] else None
                    prev_value = self._to_float(str(row[prev_value_col])) if prev_value_col >= 0 and prev_value_col < len(row) and row[prev_value_col] else None
                    if value is None and prev_value is None:
                        continue
                    std_name, std_code, confidence = self._match_subject(
                        clean_name, stmt_type, subject_map, subjects_list
                    )
                    if confidence > 0:
                        items.append(ParsedItem(
                            subject_name=std_name,
                            subject_code=std_code,
                            subject_name_raw=raw_name,
                            value=value,
                            previous_value=prev_value,
                            cell_address=f"PDF_R{row_idx+1}",
                            row=row_idx + 1,
                            col=value_col + 1,
                            confidence=confidence,
                        ))

                if items and (not existing or len(items) > existing[3]):
                    currency_unit = global_currency
                    period_text = global_period
                    if "万元" in table_text:
                        currency_unit = "万元"
                    m = re.search(r'(\d{4})\s*年度?', table_text)
                    if m:
                        period_text = f"{m.group(1)}年度"
                    type_results[stmt_type] = (items, currency_unit, period_text, len(items))

        if not type_results:
            raise ValueError("PDF中未检测到可提取的财务表格，建议上传Excel版本")

        # 为每种报表类型创建 ParsedStatement
        total_items = 0
        total_confidence = 0.0
        for stmt_type in all_type_keys:
            result_data = type_results.get(stmt_type)
            if not result_data:
                continue

            items, currency_unit, period_text, matched_count = result_data

            if matched_count >= 20:
                stmt_confidence_label = "high"
            elif matched_count >= 10:
                stmt_confidence_label = "medium"
            else:
                stmt_confidence_label = "low"

            confidences = [item.confidence for item in items]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            total_confidence += avg_confidence * len(items)
            total_items += len(items)

            extra_info: Dict[str, Any] = {}
            if stmt_confidence_label == "low":
                extra_info["warning"] = (
                    f"PDF解析仅匹配到{matched_count}个科目，解析置信度较低，建议上传Excel版本以获得更准确的结果"
                )
            elif stmt_confidence_label == "medium":
                extra_info["info"] = f"PDF解析匹配到{matched_count}个科目，建议核对关键数据"

            statement = ParsedStatement(
                statement_type=stmt_type,
                statement_name=STATEMENT_TYPE_NAMES.get(stmt_type, "财务报表"),
                sheet_name="PDF",
                items=items,
                total_items=len(items),
                parse_confidence=round(avg_confidence, 4),
                data_start_row=1,
                data_end_row=len(items),
                value_col=0,
                prev_value_col=0,
                currency_unit=currency_unit,
                period_text=period_text,
                extra=extra_info,
            )
            statements.append(statement)
            logger.info(
                f"[PDF Parser] {statement.statement_name} 解析完成，"
                f"共提取 {len(items)} 个科目，置信度: {stmt_confidence_label}"
            )

        # 计算整体置信度标签
        overall_avg_confidence = total_confidence / total_items if total_items > 0 else 0
        if total_items >= 20:
            confidence_label = "high"
        elif total_items >= 10:
            confidence_label = "medium"
        else:
            confidence_label = "low"

        logger.info(
            f"[PDF Parser] PDF解析完成，共识别 {len(statements)} 张报表，"
            f"{total_items} 个科目，整体置信度: {confidence_label}"
        )

        return statements, confidence_label

    def _clean_pdf_table(self, table: List[List[Optional[str]]]) -> List[List[Optional[str]]]:
        """
        清洗PDF提取的表格数据

        - 过滤全空行
        - 去除None值为空字符串
        - 合并跨行单元格（将上一行的值填充到当前None单元格）
        - 去除过短的行
        """
        cleaned: List[List[Optional[str]]] = []
        last_non_empty: List[Optional[str]] = []

        for row in table:
            # 将None转为空字符串并去除首尾空格
            processed_row: List[Optional[str]] = []
            non_empty_count = 0
            for cell in row:
                if cell is None:
                    processed_row.append(None)
                else:
                    val = str(cell).strip()
                    if val:
                        processed_row.append(val)
                        non_empty_count += 1
                    else:
                        processed_row.append(None)

            # 合并跨行单元格：如果当前单元格为空但上一行有值，使用上一行的值（适用于科目名列）
            if last_non_empty and non_empty_count < len(processed_row) / 2:
                merged_row = list(processed_row)
                for i in range(len(merged_row)):
                    if merged_row[i] is None and i < len(last_non_empty) and last_non_empty[i] is not None:
                        # 对前两列（行号列和科目名列）进行向下合并
                        if i <= 1:
                            merged_row[i] = last_non_empty[i]
                processed_row = merged_row
            else:
                last_non_empty = list(processed_row)

            # 至少有1个非空单元格才算有效行
            if any(c is not None and str(c).strip() for c in processed_row):
                cleaned.append(processed_row)

        # 过滤过短的表格（少于3行无法构成有效财务数据）
        if len(cleaned) < 3:
            return []

        return cleaned

    def _infer_name_column(
        self,
        table: List[List[Optional[str]]],
        header_row_idx: int,
        row_index_keywords: List[str],
    ) -> int:
        """
        智能推断科目名称列

        当表头中没有明确的"项目"/"科目"等关键词时，通过分析数据行的文本特征来推断
        哪一列是科目名称列。跳过行号列（纯数字序列），优先选择包含中文文本最多的列。

        Args:
            table: 清洗后的表格数据
            header_row_idx: 推断的表头行索引
            row_index_keywords: 行号列关键词列表

        Returns:
            科目名称列的索引（0-based），默认返回1
        """
        max_col = max((len(row) for row in table), default=0)
        if max_col <= 2:
            # 只有1-2列，默认第1列（或第0列）
            return 1 if max_col > 1 else 0

        best_col = 1  # 默认第1列（第0列通常是行号）
        best_score = 0

        # 分析每列的数据特征（从表头后开始，最多分析30行）
        scan_start = header_row_idx + 1
        scan_end = min(scan_start + 30, len(table))

        for col in range(min(max_col, 8)):
            # 跳过表头行检查是否是行号列
            if header_row_idx < len(table):
                header_cell = table[header_row_idx][col] if col < len(table[header_row_idx]) else None
                if header_cell and isinstance(header_cell, str):
                    if any(kw in header_cell.strip() for kw in row_index_keywords):
                        continue

            text_count = 0
            numeric_count = 0
            has_chinese = False

            for row_idx in range(scan_start, scan_end):
                if col >= len(table[row_idx]):
                    continue
                cell = table[row_idx][col]
                if cell is None:
                    continue
                cell_str = str(cell).strip()
                if not cell_str:
                    continue

                # 检查是否为纯数字（可能是行号列）
                if self._is_numeric_string(cell_str):
                    numeric_count += 1
                else:
                    text_count += 1
                    # 检查是否包含中文
                    if any('\u4e00' <= ch <= '\u9fff' for ch in cell_str):
                        has_chinese = True

            # 评分：优先选择包含中文且文本比例高的列
            # 如果该列全是数字（行号列），跳过
            total = text_count + numeric_count
            if total == 0:
                continue

            if numeric_count > 0 and text_count == 0:
                # 纯数字列，可能是行号或金额列，跳过
                continue

            # 评分权重：中文 > 文本比例
            score = text_count + (10 if has_chinese else 0)
            if score > best_score:
                best_score = score
                best_col = col

        return best_col

    def _detect_pdf_table_columns(
        self, table: List[List[Optional[str]]]
    ) -> Tuple[int, int, int, int]:
        """
        检测PDF表格中的表头行和数据列

        Returns:
            (header_row_idx, name_col, value_col, prev_value_col)
        """
        # 科目名称列关键词（不含"行次"，避免将行号列误识别为科目列）
        name_keywords = ["项目", "科目", "科目名称", "项 目", "项目名称"]
        # 行次/序号关键词（用于识别需要跳过的列）
        row_index_keywords = ["行次", "序号", "编号", "行 次"]
        header_row_idx = -1
        name_col = -1

        max_scan = min(15, len(table))

        for i in range(max_scan):
            row = table[i]
            for j, cell in enumerate(row[:min(8, len(row))]):
                if cell and isinstance(cell, str):
                    cell_clean = cell.strip()
                    if any(kw in cell_clean for kw in name_keywords):
                        header_row_idx = i
                        name_col = j
                        break
            if header_row_idx >= 0:
                break

        if name_col < 0:
            # 未找到明确的科目名称列，尝试智能推断
            # 先尝试找包含"合计"的行来定位表头区域
            header_row_idx = 0
            for i in range(min(20, len(table))):
                row = table[i]
                for cell in row:
                    if cell and isinstance(cell, str) and ("合计" in cell or "总计" in cell):
                        header_row_idx = max(0, i - 5)
                        break
                if header_row_idx > 0:
                    break

            # 智能推断科目名称列：跳过行号列，优先选择文本内容较多的列
            name_col = self._infer_name_column(table, header_row_idx, row_index_keywords)

        # 找数值列
        value_col = -1
        prev_value_col = -1
        numeric_cols: List[Tuple[int, int]] = []

        start_col = name_col + 1
        max_col = max((len(row) for row in table), default=0)

        # 识别需要排除的非金额列（如行次、序号列）
        skip_cols = set()
        if header_row_idx >= 0 and header_row_idx < len(table):
            header_row = table[header_row_idx]
            for j, cell in enumerate(header_row):
                if cell and isinstance(cell, str):
                    cell_stripped = cell.strip()
                    if any(kw in cell_stripped for kw in ["行次", "序号", "编号", "No", "NO", "行 次", "行"]):
                        skip_cols.add(j)

        for col in range(start_col, min(max_col, start_col + 8)):
            if col in skip_cols:
                continue
            numeric_count = 0
            col_values: List[float] = []
            for row in table[header_row_idx+1:min(header_row_idx+25, len(table))]:
                if col < len(row) and row[col] is not None:
                    cell_str = str(row[col])
                    if self._is_numeric_string(cell_str):
                        numeric_count += 1
                        val = self._to_float(cell_str)
                        if val is not None:
                            col_values.append(val)
            # 检测是否为行次列：值为从1开始的严格连续递增整数
            is_row_index_col = False
            if col_values and len(col_values) >= 2:
                sorted_vals = sorted(set(col_values))
                if (len(sorted_vals) == len(col_values) and
                    sorted_vals[0] == 1 and
                    all(sorted_vals[i] == i + 1 for i in range(len(sorted_vals)))):
                    is_row_index_col = True
            if numeric_count >= 2 and not is_row_index_col:
                numeric_cols.append((col, numeric_count))

        numeric_cols.sort(key=lambda x: x[1], reverse=True)

        # 通过表头语义判断当前期列和上期列
        current_col_by_header = -1
        prev_col_by_header = -1
        if header_row_idx >= 0 and header_row_idx < len(table):
            header_row = table[header_row_idx]
            current_keywords = ["期末余额", "期末数", "期末", "本期金额", "本期数", "本期", "年末余额", "年末数", "本月数", "本年金额", "本年数", "本年"]
            prev_keywords = ["期初余额", "期初数", "期初", "上期金额", "上期数", "上期", "年初余额", "年初数", "上月数", "上年金额", "上年数", "上年"]
            for col_idx, _ in numeric_cols:
                if col_idx < len(header_row) and header_row[col_idx]:
                    header_text = str(header_row[col_idx]).strip()
                    if any(kw in header_text for kw in current_keywords):
                        current_col_by_header = col_idx
                    if any(kw in header_text for kw in prev_keywords):
                        prev_col_by_header = col_idx

        if current_col_by_header >= 0 and prev_col_by_header >= 0:
            value_col = current_col_by_header
            prev_value_col = prev_col_by_header
        elif len(numeric_cols) >= 2:
            cols_sorted = sorted([numeric_cols[0][0], numeric_cols[1][0]])
            prev_value_col = cols_sorted[0]
            value_col = cols_sorted[1]
        elif len(numeric_cols) == 1:
            value_col = numeric_cols[0][0]
            prev_value_col = -1
        else:
            # 找不到明确的数值列，默认科目列后第一列
            value_col = name_col + 1 if name_col + 1 < max_col else -1
            prev_value_col = -1

        return header_row_idx, name_col, value_col, prev_value_col


# ============================================================================
# 便捷函数
# ============================================================================

def parse_financial_file(file_path: str) -> ParseResult:
    """
    便捷函数：解析财务报表文件

    支持 Excel (.xlsx/.xls)、CSV、PDF 格式，根据文件扩展名自动选择解析器。

    Args:
        file_path: 财务报表文件路径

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
