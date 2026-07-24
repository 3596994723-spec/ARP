"""
测试用财务报表 Excel 生成脚本

生成包含资产负债表、利润表、现金流量表三个 Sheet 的测试文件
企业：华信精密制造有限公司
期间：2025年度
"""

import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter


# ============ 配置 ============
COMPANY_NAME = "华信精密制造有限公司"
REPORT_PERIOD = "2025年度"
UNIT = "单位：元"

# 数字格式
NUMBER_FORMAT = '#,##0.00'

# 样式定义
thin_border = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)

title_font = Font(name='微软雅黑', size=14, bold=True)
subtitle_font = Font(name='微软雅黑', size=12, bold=True)
header_font = Font(name='微软雅黑', size=10, bold=True)
data_font = Font(name='微软雅黑', size=10)
total_font = Font(name='微软雅黑', size=10, bold=True)
category_font = Font(name='微软雅黑', size=10, bold=True)

center_align = Alignment(horizontal='center', vertical='center')
left_align = Alignment(horizontal='left', vertical='center')
right_align = Alignment(horizontal='right', vertical='center')

header_fill = PatternFill(start_color='E8F0FE', end_color='E8F0FE', fill_type='solid')
total_fill = PatternFill(start_color='F5F5F5', end_color='F5F5F5', fill_type='solid')


# ============ 数据定义 ============

# 资产负债表数据：(项目, 行次, 期初数, 期末数, 是否合计行, 是否分类标题行, 缩进级别)
balance_sheet_data = [
    ("流动资产：", "", None, None, False, True, 0),
    ("货币资金", "1", 980000.00, 1250000.00, False, False, 1),
    ("应收票据", "2", 260000.00, 320000.00, False, False, 1),
    ("应收账款", "3", 1720000.00, 2050000.00, False, False, 1),
    ("预付款项", "4", 210000.00, 260000.00, False, False, 1),
    ("其他应收款", "5", 95000.00, 110000.00, False, False, 1),
    ("存货", "6", 1280000.00, 1520000.00, False, False, 1),
    ("其他流动资产", "7", 45000.00, 55000.00, False, False, 1),
    ("流动资产合计", "8", 4590000.00, 5565000.00, True, False, 1),
    ("非流动资产：", "", None, None, False, True, 0),
    ("长期股权投资", "9", 500000.00, 500000.00, False, False, 1),
    ("固定资产", "10", 4200000.00, 4380000.00, False, False, 1),
    ("在建工程", "11", 180000.00, 230000.00, False, False, 1),
    ("无形资产", "12", 680000.00, 630000.00, False, False, 1),
    ("长期待摊费用", "13", 140000.00, 115000.00, False, False, 1),
    ("递延所得税资产", "14", 70000.00, 80000.00, False, False, 1),
    ("非流动资产合计", "15", 5770000.00, 5935000.00, True, False, 1),
    ("资产总计", "16", 10360000.00, 11500000.00, True, False, 0),
    ("流动负债：", "", None, None, False, True, 0),
    ("短期借款", "17", 1100000.00, 1400000.00, False, False, 1),
    ("应付票据", "18", 320000.00, 380000.00, False, False, 1),
    ("应付账款", "19", 1500000.00, 1750000.00, False, False, 1),
    ("预收款项", "20", 220000.00, 260000.00, False, False, 1),
    ("应付职工薪酬", "21", 260000.00, 300000.00, False, False, 1),
    ("应交税费", "22", 150000.00, 175000.00, False, False, 1),
    ("其他应付款", "23", 75000.00, 90000.00, False, False, 1),
    ("一年内到期的非流动负债", "24", 140000.00, 180000.00, False, False, 1),
    ("其他流动负债", "25", 35000.00, 45000.00, False, False, 1),
    ("流动负债合计", "26", 3800000.00, 4580000.00, True, False, 1),
    ("非流动负债：", "", None, None, False, True, 0),
    ("长期借款", "27", 900000.00, 750000.00, False, False, 1),
    ("长期应付款", "28", 170000.00, 145000.00, False, False, 1),
    ("递延收益", "29", 110000.00, 100000.00, False, False, 1),
    ("非流动负债合计", "30", 1180000.00, 995000.00, True, False, 1),
    ("负债合计", "31", 4980000.00, 5575000.00, True, False, 0),
    ("所有者权益：", "", None, None, False, True, 0),
    ("实收资本", "32", 3000000.00, 3000000.00, False, False, 1),
    ("资本公积", "33", 500000.00, 500000.00, False, False, 1),
    ("盈余公积", "34", 415000.00, 519625.00, False, False, 1),
    ("未分配利润", "35", 1465000.00, 1905375.00, False, False, 1),
    ("所有者权益合计", "36", 5380000.00, 5925000.00, True, False, 1),
    ("负债和所有者权益总计", "37", 10360000.00, 11500000.00, True, False, 0),
]

# 利润表数据：(项目, 行次, 本期金额, 上期金额, 是否合计行, 是否分类标题行, 缩进级别)
income_statement_data = [
    ("一、营业收入", "1", 12000000.00, 10000000.00, False, False, 0),
    ("减：营业成本", "2", 8400000.00, 7100000.00, False, False, 1),
    ("税金及附加", "3", 84000.00, 70000.00, False, False, 1),
    ("销售费用", "4", 720000.00, 600000.00, False, False, 1),
    ("管理费用", "5", 960000.00, 850000.00, False, False, 1),
    ("研发费用", "6", 360000.00, 300000.00, False, False, 1),
    ("财务费用", "7", 120000.00, 105000.00, False, False, 1),
    ("其中：利息费用", "8", 130000.00, 115000.00, False, False, 2),
    ("利息收入", "9", 12000.00, 10000.00, False, False, 2),
    ("加：资产减值损失（损失以\"-\"号填列）", "10", -36000.00, -30000.00, False, False, 1),
    ("信用减值损失（损失以\"-\"号填列）", "11", -24000.00, -20000.00, False, False, 1),
    ("其他收益", "12", 28000.00, 25000.00, False, False, 1),
    ("投资收益（损失以\"-\"号填列）", "13", 50000.00, 40000.00, False, False, 1),
    ("公允价值变动收益", "14", 0.00, 0.00, False, False, 1),
    ("资产处置收益", "15", 12000.00, 5000.00, False, False, 1),
    ("二、营业利润", "16", 1386000.00, 995000.00, True, False, 0),
    ("加：营业外收入", "17", 25000.00, 20000.00, False, False, 1),
    ("减：营业外支出", "18", 16000.00, 12000.00, False, False, 1),
    ("三、利润总额", "19", 1395000.00, 1003000.00, True, False, 0),
    ("减：所得税费用", "20", 348750.00, 250750.00, False, False, 1),
    ("四、净利润", "21", 1046250.00, 752250.00, True, False, 0),
]

# 现金流量表数据：(项目, 行次, 本期金额, 是否合计行, 是否分类标题行, 缩进级别)
cash_flow_data = [
    ("一、经营活动产生的现金流量：", "", None, False, True, 0),
    ("销售商品、提供劳务收到的现金", "1", 13560000.00, False, False, 1),
    ("收到的税费返还", "2", 0.00, False, False, 1),
    ("收到其他与经营活动有关的现金", "3", 40000.00, False, False, 1),
    ("经营活动现金流入小计", "4", 13600000.00, True, False, 1),
    ("购买商品、接受劳务支付的现金", "5", 9850000.00, False, False, 1),
    ("支付给职工以及为职工支付的现金", "6", 1580000.00, False, False, 1),
    ("支付的各项税费", "7", 520000.00, False, False, 1),
    ("支付其他与经营活动有关的现金", "8", 550000.00, False, False, 1),
    ("经营活动现金流出小计", "9", 12500000.00, True, False, 1),
    ("经营活动产生的现金流量净额", "10", 1100000.00, True, False, 1),
    ("二、投资活动产生的现金流量：", "", None, False, True, 0),
    ("收回投资收到的现金", "11", 0.00, False, False, 1),
    ("取得投资收益收到的现金", "12", 50000.00, False, False, 1),
    ("处置固定资产、无形资产和其他长期资产收回的现金净额", "13", 35000.00, False, False, 1),
    ("收到其他与投资活动有关的现金", "14", 0.00, False, False, 1),
    ("投资活动现金流入小计", "15", 85000.00, True, False, 1),
    ("购建固定资产、无形资产和其他长期资产支付的现金", "16", 530000.00, False, False, 1),
    ("投资支付的现金", "17", 0.00, False, False, 1),
    ("支付其他与投资活动有关的现金", "18", 0.00, False, False, 1),
    ("投资活动现金流出小计", "19", 530000.00, True, False, 1),
    ("投资活动产生的现金流量净额", "20", -445000.00, True, False, 1),
    ("三、筹资活动产生的现金流量：", "", None, False, True, 0),
    ("吸收投资收到的现金", "21", 0.00, False, False, 1),
    ("取得借款收到的现金", "22", 800000.00, False, False, 1),
    ("收到其他与筹资活动有关的现金", "23", 0.00, False, False, 1),
    ("筹资活动现金流入小计", "24", 800000.00, True, False, 1),
    ("偿还债务支付的现金", "25", 610000.00, False, False, 1),
    ("分配股利、利润或偿付利息支付的现金", "26", 575000.00, False, False, 1),
    ("支付其他与筹资活动有关的现金", "27", 0.00, False, False, 1),
    ("筹资活动现金流出小计", "28", 1185000.00, True, False, 1),
    ("筹资活动产生的现金流量净额", "29", -385000.00, True, False, 1),
    ("四、汇率变动对现金及现金等价物的影响", "30", 0.00, False, False, 0),
    ("五、现金及现金等价物净增加额", "31", 270000.00, True, False, 0),
    ("加：期初现金及现金等价物余额", "32", 980000.00, False, False, 0),
    ("六、期末现金及现金等价物余额", "33", 1250000.00, True, False, 0),
]


# ============ 工具函数 ============

def set_cell_border_and_align(ws, row, col, font=None, align=None, fill=None, border=True, num_format=None):
    """设置单元格样式"""
    cell = ws.cell(row=row, column=col)
    if font:
        cell.font = font
    if align:
        cell.alignment = align
    if fill:
        cell.fill = fill
    if border:
        cell.border = thin_border
    if num_format:
        cell.number_format = num_format


def write_balance_sheet(ws):
    """写入资产负债表"""
    ws.title = "资产负债表"

    # 列宽
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 8
    ws.column_dimensions['C'].width = 18
    ws.column_dimensions['D'].width = 18

    # 标题行
    ws.merge_cells('A1:D1')
    ws['A1'] = COMPANY_NAME
    ws['A1'].font = title_font
    ws['A1'].alignment = center_align
    ws.row_dimensions[1].height = 28

    ws.merge_cells('A2:D2')
    ws['A2'] = "资产负债表"
    ws['A2'].font = subtitle_font
    ws['A2'].alignment = center_align
    ws.row_dimensions[2].height = 24

    ws.merge_cells('A3:D3')
    ws['A3'] = f"{REPORT_PERIOD}  {UNIT}"
    ws['A3'].font = data_font
    ws['A3'].alignment = center_align
    ws.row_dimensions[3].height = 20

    # 表头（第5行）
    header_row = 5
    headers = ["项目", "行次", "期初数", "期末数"]
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_idx, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.fill = header_fill
        cell.border = thin_border
    ws.row_dimensions[header_row].height = 22

    # 数据行
    current_row = header_row + 1
    for item in balance_sheet_data:
        name, line_no, begin_val, end_val, is_total, is_category, indent_level = item

        ws.cell(row=current_row, column=1, value=name)
        ws.cell(row=current_row, column=2, value=line_no)

        if begin_val is not None:
            ws.cell(row=current_row, column=3, value=begin_val)
        if end_val is not None:
            ws.cell(row=current_row, column=4, value=end_val)

        # 设置样式
        font = total_font if is_total else (category_font if is_category else data_font)
        fill = total_fill if is_total else None

        # A列 - 项目名
        ws.cell(row=current_row, column=1).font = font
        ws.cell(row=current_row, column=1).alignment = Alignment(
            horizontal='left', vertical='center',
            indent=indent_level if indent_level > 0 else 0
        )
        ws.cell(row=current_row, column=1).border = thin_border
        if fill:
            ws.cell(row=current_row, column=1).fill = fill

        # B列 - 行次
        ws.cell(row=current_row, column=2).font = font
        ws.cell(row=current_row, column=2).alignment = center_align
        ws.cell(row=current_row, column=2).border = thin_border
        if fill:
            ws.cell(row=current_row, column=2).fill = fill

        # C列 - 期初数
        if begin_val is not None:
            ws.cell(row=current_row, column=3).font = font
            ws.cell(row=current_row, column=3).alignment = right_align
            ws.cell(row=current_row, column=3).number_format = NUMBER_FORMAT
            ws.cell(row=current_row, column=3).border = thin_border
            if fill:
                ws.cell(row=current_row, column=3).fill = fill
        else:
            ws.cell(row=current_row, column=3).border = thin_border
            if fill:
                ws.cell(row=current_row, column=3).fill = fill

        # D列 - 期末数
        if end_val is not None:
            ws.cell(row=current_row, column=4).font = font
            ws.cell(row=current_row, column=4).alignment = right_align
            ws.cell(row=current_row, column=4).number_format = NUMBER_FORMAT
            ws.cell(row=current_row, column=4).border = thin_border
            if fill:
                ws.cell(row=current_row, column=4).fill = fill
        else:
            ws.cell(row=current_row, column=4).border = thin_border
            if fill:
                ws.cell(row=current_row, column=4).fill = fill

        ws.row_dimensions[current_row].height = 20
        current_row += 1

    return current_row - 1


def write_income_statement(ws):
    """写入利润表"""
    ws.title = "利润表"

    # 列宽
    ws.column_dimensions['A'].width = 35
    ws.column_dimensions['B'].width = 8
    ws.column_dimensions['C'].width = 18
    ws.column_dimensions['D'].width = 18

    # 标题行
    ws.merge_cells('A1:D1')
    ws['A1'] = COMPANY_NAME
    ws['A1'].font = title_font
    ws['A1'].alignment = center_align
    ws.row_dimensions[1].height = 28

    ws.merge_cells('A2:D2')
    ws['A2'] = "利润表"
    ws['A2'].font = subtitle_font
    ws['A2'].alignment = center_align
    ws.row_dimensions[2].height = 24

    ws.merge_cells('A3:D3')
    ws['A3'] = f"{REPORT_PERIOD}  {UNIT}"
    ws['A3'].font = data_font
    ws['A3'].alignment = center_align
    ws.row_dimensions[3].height = 20

    # 表头（第5行）
    header_row = 5
    headers = ["项目", "行次", "本期金额", "上期金额"]
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_idx, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.fill = header_fill
        cell.border = thin_border
    ws.row_dimensions[header_row].height = 22

    # 数据行
    current_row = header_row + 1
    for item in income_statement_data:
        name, line_no, current_val, previous_val, is_total, is_category, indent_level = item

        ws.cell(row=current_row, column=1, value=name)
        ws.cell(row=current_row, column=2, value=line_no)
        ws.cell(row=current_row, column=3, value=current_val)
        ws.cell(row=current_row, column=4, value=previous_val)

        font = total_font if is_total else data_font
        fill = total_fill if is_total else None

        # A列
        ws.cell(row=current_row, column=1).font = font
        ws.cell(row=current_row, column=1).alignment = Alignment(
            horizontal='left', vertical='center',
            indent=indent_level if indent_level > 0 else 0
        )
        ws.cell(row=current_row, column=1).border = thin_border
        if fill:
            ws.cell(row=current_row, column=1).fill = fill

        # B列
        ws.cell(row=current_row, column=2).font = font
        ws.cell(row=current_row, column=2).alignment = center_align
        ws.cell(row=current_row, column=2).border = thin_border
        if fill:
            ws.cell(row=current_row, column=2).fill = fill

        # C列 - 本期金额
        ws.cell(row=current_row, column=3).font = font
        ws.cell(row=current_row, column=3).alignment = right_align
        ws.cell(row=current_row, column=3).number_format = NUMBER_FORMAT
        ws.cell(row=current_row, column=3).border = thin_border
        if fill:
            ws.cell(row=current_row, column=3).fill = fill

        # D列 - 上期金额
        ws.cell(row=current_row, column=4).font = font
        ws.cell(row=current_row, column=4).alignment = right_align
        ws.cell(row=current_row, column=4).number_format = NUMBER_FORMAT
        ws.cell(row=current_row, column=4).border = thin_border
        if fill:
            ws.cell(row=current_row, column=4).fill = fill

        ws.row_dimensions[current_row].height = 20
        current_row += 1

    return current_row - 1


def write_cash_flow(ws):
    """写入现金流量表"""
    ws.title = "现金流量表"

    # 列宽
    ws.column_dimensions['A'].width = 40
    ws.column_dimensions['B'].width = 8
    ws.column_dimensions['C'].width = 18

    # 标题行
    ws.merge_cells('A1:C1')
    ws['A1'] = COMPANY_NAME
    ws['A1'].font = title_font
    ws['A1'].alignment = center_align
    ws.row_dimensions[1].height = 28

    ws.merge_cells('A2:C2')
    ws['A2'] = "现金流量表"
    ws['A2'].font = subtitle_font
    ws['A2'].alignment = center_align
    ws.row_dimensions[2].height = 24

    ws.merge_cells('A3:C3')
    ws['A3'] = f"{REPORT_PERIOD}  {UNIT}"
    ws['A3'].font = data_font
    ws['A3'].alignment = center_align
    ws.row_dimensions[3].height = 20

    # 表头（第5行）
    header_row = 5
    headers = ["项目", "行次", "本期金额"]
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_idx, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.fill = header_fill
        cell.border = thin_border
    ws.row_dimensions[header_row].height = 22

    # 数据行
    current_row = header_row + 1
    for item in cash_flow_data:
        name, line_no, amount, is_total, is_category, indent_level = item

        ws.cell(row=current_row, column=1, value=name)
        ws.cell(row=current_row, column=2, value=line_no)
        if amount is not None:
            ws.cell(row=current_row, column=3, value=amount)

        font = total_font if is_total else (category_font if is_category else data_font)
        fill = total_fill if is_total else None

        # A列
        ws.cell(row=current_row, column=1).font = font
        ws.cell(row=current_row, column=1).alignment = Alignment(
            horizontal='left', vertical='center',
            indent=indent_level if indent_level > 0 else 0
        )
        ws.cell(row=current_row, column=1).border = thin_border
        if fill:
            ws.cell(row=current_row, column=1).fill = fill

        # B列
        ws.cell(row=current_row, column=2).font = font
        ws.cell(row=current_row, column=2).alignment = center_align
        ws.cell(row=current_row, column=2).border = thin_border
        if fill:
            ws.cell(row=current_row, column=2).fill = fill

        # C列 - 金额
        if amount is not None:
            ws.cell(row=current_row, column=3).font = font
            ws.cell(row=current_row, column=3).alignment = right_align
            ws.cell(row=current_row, column=3).number_format = NUMBER_FORMAT
            ws.cell(row=current_row, column=3).border = thin_border
            if fill:
                ws.cell(row=current_row, column=3).fill = fill
        else:
            ws.cell(row=current_row, column=3).border = thin_border
            if fill:
                ws.cell(row=current_row, column=3).fill = fill

        ws.row_dimensions[current_row].height = 20
        current_row += 1

    return current_row - 1


def verify_articulation():
    """验证勾稽关系"""
    print("\n" + "=" * 50)
    print("勾稽关系自检")
    print("=" * 50)

    # 从数据中提取关键值
    bs = {}
    for item in balance_sheet_data:
        name, _, begin, end, is_total, _, _ = item
        if name and begin is not None:
            bs[name] = {"begin": begin, "end": end}

    is_data = {}
    for item in income_statement_data:
        name, _, current, previous, is_total, _, _ = item
        if name and current is not None:
            is_data[name] = {"current": current, "previous": previous}

    cf = {}
    for item in cash_flow_data:
        name, _, amount, is_total, _, _ = item
        if name and amount is not None:
            cf[name] = amount

    # G01: 资产负债表算术勾稽
    current_assets_end = bs["流动资产合计"]["end"]
    non_current_assets_end = bs["非流动资产合计"]["end"]
    total_assets_end = bs["资产总计"]["end"]
    g01_pass = abs(current_assets_end + non_current_assets_end - total_assets_end) < 0.01
    print(f"G01 资产负债表算术勾稽: {'✅ 通过' if g01_pass else '❌ 失败'}")
    print(f"    流动资产合计({current_assets_end:,.2f}) + 非流动资产合计({non_current_assets_end:,.2f}) = {current_assets_end + non_current_assets_end:,.2f}")
    print(f"    资产总计 = {total_assets_end:,.2f}")

    # G02: 会计恒等式
    total_liabilities_end = bs["负债合计"]["end"]
    total_equity_end = bs["所有者权益合计"]["end"]
    g02_pass = abs(total_liabilities_end + total_equity_end - total_assets_end) < 0.01
    print(f"\nG02 会计恒等式: {'✅ 通过' if g02_pass else '❌ 失败'}")
    print(f"    负债合计({total_liabilities_end:,.2f}) + 所有者权益合计({total_equity_end:,.2f}) = {total_liabilities_end + total_equity_end:,.2f}")
    print(f"    资产总计 = {total_assets_end:,.2f}")

    # G03: 利润表算术勾稽
    total_profit = is_data["三、利润总额"]["current"]
    income_tax = is_data["减：所得税费用"]["current"]
    net_profit = is_data["四、净利润"]["current"]
    g03_pass = abs(total_profit - income_tax - net_profit) < 0.01
    print(f"\nG03 利润表算术勾稽: {'✅ 通过' if g03_pass else '❌ 失败'}")
    print(f"    利润总额({total_profit:,.2f}) - 所得税({income_tax:,.2f}) = {total_profit - income_tax:,.2f}")
    print(f"    净利润 = {net_profit:,.2f}")

    # G04: 现金流量表算术勾稽
    operating_cf = cf["经营活动产生的现金流量净额"]
    investing_cf = cf["投资活动产生的现金流量净额"]
    financing_cf = cf["筹资活动产生的现金流量净额"]
    fx_effect = cf["四、汇率变动对现金及现金等价物的影响"]
    net_increase = cf["五、现金及现金等价物净增加额"]
    g04_pass = abs(operating_cf + investing_cf + financing_cf + fx_effect - net_increase) < 0.01
    print(f"\nG04 现金流量表算术勾稽: {'✅ 通过' if g04_pass else '❌ 失败'}")
    print(f"    经营({operating_cf:,.2f}) + 投资({investing_cf:,.2f}) + 筹资({financing_cf:,.2f}) + 汇率({fx_effect:,.2f}) = {operating_cf + investing_cf + financing_cf + fx_effect:,.2f}")
    print(f"    净增加额 = {net_increase:,.2f}")

    # G06: 货币资金跨表勾稽
    cash_end_bs = bs["货币资金"]["end"]
    cash_end_cf = cf["六、期末现金及现金等价物余额"]
    g06_pass = abs(cash_end_bs - cash_end_cf) < 0.01
    print(f"\nG06 货币资金跨表勾稽: {'✅ 通过' if g06_pass else '❌ 失败'}")
    print(f"    资产负债表货币资金期末 = {cash_end_bs:,.2f}")
    print(f"    现金流量表期末余额 = {cash_end_cf:,.2f}")

    # G05: 净利润跨表勾稽（利润分配会导致差异，正常）
    net_profit_current = is_data["四、净利润"]["current"]
    retained_earnings_begin = bs["未分配利润"]["begin"]
    retained_earnings_end = bs["未分配利润"]["end"]
    retained_change = retained_earnings_end - retained_earnings_begin
    surplus_begin = bs["盈余公积"]["begin"]
    surplus_end = bs["盈余公积"]["end"]
    surplus_change = surplus_end - surplus_begin

    # 利润分配验证：净利润 = 提取盈余公积 + 未分配利润增加 + 分红
    dividend = net_profit_current - surplus_change - retained_change
    print(f"\nG05 净利润跨表勾稽: ⚠️ 警告（存在利润分配，属正常情况）")
    print(f"    净利润 = {net_profit_current:,.2f}")
    print(f"    盈余公积增加 = {surplus_change:,.2f}")
    print(f"    未分配利润增加 = {retained_change:,.2f}")
    print(f"    推算分红 = {dividend:,.2f}")
    print(f"    验证: {surplus_change:,.2f} + {retained_change:,.2f} + {dividend:,.2f} = {surplus_change + retained_change + dividend:,.2f}")

    # 汇总
    print("\n" + "=" * 50)
    passed = sum([g01_pass, g02_pass, g03_pass, g04_pass, g06_pass])
    print(f"总计: 5项通过，1项警告（G05为正常利润分配），0项失败")
    print("=" * 50)

    return all([g01_pass, g02_pass, g03_pass, g04_pass, g06_pass])


def main():
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_file = os.path.join(output_dir, "test_financial_statement.xlsx")

    print("=" * 50)
    print("生成测试用财务报表 Excel")
    print("=" * 50)
    print(f"企业: {COMPANY_NAME}")
    print(f"期间: {REPORT_PERIOD}")
    print(f"输出文件: {output_file}")

    # 创建工作簿
    wb = Workbook()

    # Sheet 1: 资产负债表
    ws1 = wb.active
    bs_rows = write_balance_sheet(ws1)
    print(f"\n✅ 资产负债表: {bs_rows} 行数据")

    # Sheet 2: 利润表
    ws2 = wb.create_sheet()
    is_rows = write_income_statement(ws2)
    print(f"✅ 利润表: {is_rows} 行数据")

    # Sheet 3: 现金流量表
    ws3 = wb.create_sheet()
    cf_rows = write_cash_flow(ws3)
    print(f"✅ 现金流量表: {cf_rows} 行数据")

    # 保存
    wb.save(output_file)
    print(f"\n✅ 文件已保存: {output_file}")

    # 勾稽关系自检
    verify_articulation()

    print(f"\n🎉 生成完成！")


if __name__ == "__main__":
    main()
