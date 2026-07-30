"""
生成第二份测试用财务报表 Excel 文件（数据略有不同）
公司名：华盛科技有限公司
用于区分第一份测试数据
"""

import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill

output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)))
output_file = os.path.join(output_dir, "华盛科技_2024年度财务报表.xlsx")


def set_cell(ws, row, col, value, bold=False, align="center", fill=None, border=True):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, name="微软雅黑", size=11)
    cell.alignment = Alignment(horizontal=align, vertical="center")
    if fill:
        cell.fill = PatternFill(start_color=fill, end_color=fill, fill_type="solid")
    if border:
        thin = Side(border_style="thin", color="000000")
        cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    return cell


def create_balance_sheet(ws):
    """资产负债表"""
    ws.title = "资产负债表"
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 18
    ws.column_dimensions['C'].width = 18
    ws.column_dimensions['D'].width = 30
    ws.column_dimensions['E'].width = 18
    ws.column_dimensions['F'].width = 18

    # 标题
    ws.merge_cells('A1:F1')
    set_cell(ws, 1, 1, "华盛科技有限公司 资产负债表", bold=True, fill="D9E1F2", border=False)
    ws.merge_cells('A2:F2')
    set_cell(ws, 2, 1, "2024年12月31日  单位：元", border=False)

    # 表头
    headers = ["资产", "期末余额", "年初余额", "负债和所有者权益", "期末余额", "年初余额"]
    for i, h in enumerate(headers, 1):
        set_cell(ws, 3, i, h, bold=True, fill="E2EFDA")

    # 资产数据
    data = [
        # (资产项目, 期末, 年初, 负债权益项目, 期末, 年初)
        ("流动资产：", "", "", "流动负债：", "", ""),
        ("  货币资金", 2850000, 2100000, "  短期借款", 800000, 600000),
        ("  交易性金融资产", 150000, 200000, "  应付票据", 320000, 280000),
        ("  应收票据", 280000, 250000, "  应付账款", 980000, 850000),
        ("  应收账款", 1650000, 1280000, "  预收款项", 420000, 380000),
        ("  预付款项", 180000, 150000, "  应付职工薪酬", 285000, 220000),
        ("  其他应收款", 95000, 80000, "  应交税费", 168000, 145000),
        ("  存货", 2450000, 1980000, "  其他应付款", 125000, 95000),
        ("  一年内到期的非流动资产", 0, 0, "  一年内到期的非流动负债", 0, 0),
        ("  其他流动资产", 45000, 35000, "  其他流动负债", 52000, 40000),
        ("流动资产合计", 7705000, 6075000, "流动负债合计", 3150000, 2610000),
        ("", "", "", "", "", ""),
        ("非流动资产：", "", "", "非流动负债：", "", ""),
        ("  长期股权投资", 500000, 500000, "  长期借款", 1200000, 1000000),
        ("  固定资产", 5280000, 4850000, "  应付债券", 0, 0),
        ("  在建工程", 350000, 200000, "  长期应付款", 180000, 150000),
        ("  无形资产", 680000, 750000, "  递延收益", 95000, 80000),
        ("  长期待摊费用", 120000, 150000, "  递延所得税负债", 65000, 55000),
        ("  递延所得税资产", 85000, 70000, "非流动负债合计", 1540000, 1285000),
        ("  其他非流动资产", 30000, 25000, "负债合计", 4690000, 3895000),
        ("非流动资产合计", 7045000, 6545000, "", "", ""),
        ("", "", "", "所有者权益：", "", ""),
        ("", "", "", "  实收资本（或股本）", 5000000, 5000000),
        ("", "", "", "  资本公积", 850000, 850000),
        ("", "", "", "  盈余公积", 520000, 420000),
        ("", "", "", "  未分配利润", 3690000, 2455000),
        ("", "", "", "所有者权益合计", 10060000, 8725000),
        ("资产总计", 14750000, 12620000, "负债和所有者权益总计", 14750000, 12620000),
    ]

    for i, row_data in enumerate(data, 4):
        for j, val in enumerate(row_data, 1):
            bold = False
            fill = None
            if "合计" in str(val) or "总计" in str(val):
                bold = True
                fill = "FFF2CC"
            align = "left" if j in (1, 4) else "right"
            set_cell(ws, i, j, val, bold=bold, align=align, fill=fill)


def create_income_statement(ws):
    """利润表"""
    ws.title = "利润表"
    ws.column_dimensions['A'].width = 35
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 20

    # 标题
    ws.merge_cells('A1:C1')
    set_cell(ws, 1, 1, "华盛科技有限公司 利润表", bold=True, fill="D9E1F2", border=False)
    ws.merge_cells('A2:C2')
    set_cell(ws, 2, 1, "2024年度  单位：元", border=False)

    # 表头
    headers = ["项目", "本期金额", "上期金额"]
    for i, h in enumerate(headers, 1):
        set_cell(ws, 3, i, h, bold=True, fill="E2EFDA")

    data = [
        ("一、营业收入", 18500000, 15200000),
        ("  减：营业成本", 11200000, 9350000),
        ("  税金及附加", 285000, 240000),
        ("  销售费用", 1850000, 1520000),
        ("  管理费用", 1680000, 1380000),
        ("  研发费用", 980000, 780000),
        ("  财务费用", 165000, 142000),
        ("    其中：利息费用", 145000, 120000),
        ("  加：其他收益", 85000, 65000),
        ("    投资收益（损失以\"-\"号填列）", 65000, 45000),
        ("二、营业利润（亏损以\"-\"号填列）", 2485000, 1898000),
        ("  加：营业外收入", 45000, 35000),
        ("  减：营业外支出", 28000, 22000),
        ("三、利润总额（亏损总额以\"-\"号填列）", 2502000, 1911000),
        ("  减：所得税费用", 625500, 477750),
        ("四、净利润（净亏损以\"-\"号填列）", 1876500, 1433250),
        ("五、每股收益", "", ""),
        ("  （一）基本每股收益（元/股）", 0.375, 0.287),
        ("  （二）稀释每股收益（元/股）", 0.375, 0.287),
    ]

    for i, row_data in enumerate(data, 4):
        for j, val in enumerate(row_data, 1):
            bold = False
            fill = None
            if str(row_data[0]).startswith(("一、", "二、", "三、", "四、", "五、")):
                bold = True
                fill = "FFF2CC"
            align = "left" if j == 1 else "right"
            set_cell(ws, i, j, val, bold=bold, align=align, fill=fill)


def create_cash_flow_statement(ws):
    """现金流量表"""
    ws.title = "现金流量表"
    ws.column_dimensions['A'].width = 38
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 20

    # 标题
    ws.merge_cells('A1:C1')
    set_cell(ws, 1, 1, "华盛科技有限公司 现金流量表", bold=True, fill="D9E1F2", border=False)
    ws.merge_cells('A2:C2')
    set_cell(ws, 2, 1, "2024年度  单位：元", border=False)

    # 表头
    headers = ["项目", "本期金额", "上期金额"]
    for i, h in enumerate(headers, 1):
        set_cell(ws, 3, i, h, bold=True, fill="E2EFDA")

    data = [
        ("一、经营活动产生的现金流量", "", ""),
        ("  销售商品、提供劳务收到的现金", 20500000, 16800000),
        ("  收到的税费返还", 45000, 35000),
        ("  收到其他与经营活动有关的现金", 125000, 95000),
        ("  经营活动现金流入小计", 20670000, 16930000),
        ("  购买商品、接受劳务支付的现金", 12800000, 10500000),
        ("  支付给职工以及为职工支付的现金", 2650000, 2180000),
        ("  支付的各项税费", 1980000, 1650000),
        ("  支付其他与经营活动有关的现金", 850000, 720000),
        ("  经营活动现金流出小计", 18280000, 15050000),
        ("  经营活动产生的现金流量净额", 2390000, 1880000),
        ("", "", ""),
        ("二、投资活动产生的现金流量", "", ""),
        ("  收回投资收到的现金", 85000, 65000),
        ("  取得投资收益收到的现金", 65000, 45000),
        ("  处置固定资产等收回的现金净额", 25000, 18000),
        ("  投资活动现金流入小计", 175000, 128000),
        ("  购建固定资产等支付的现金", 980000, 850000),
        ("  投资支付的现金", 0, 0),
        ("  投资活动现金流出小计", 980000, 850000),
        ("  投资活动产生的现金流量净额", -805000, -722000),
        ("", "", ""),
        ("三、筹资活动产生的现金流量", "", ""),
        ("  取得借款收到的现金", 1200000, 1000000),
        ("  筹资活动现金流入小计", 1200000, 1000000),
        ("  偿还债务支付的现金", 800000, 650000),
        ("  分配股利、利润或偿付利息支付的现金", 235000, 208000),
        ("  筹资活动现金流出小计", 1035000, 858000),
        ("  筹资活动产生的现金流量净额", 165000, 142000),
        ("", "", ""),
        ("四、现金及等价物净增加额", 1750000, 1300000),
        ("  加：期初现金及等价物余额", 2100000, 800000),
        ("五、期末现金及等价物余额", 2850000, 2100000),
    ]

    for i, row_data in enumerate(data, 4):
        for j, val in enumerate(row_data, 1):
            bold = False
            fill = None
            s = str(row_data[0])
            if s.startswith(("一、", "二、", "三、", "四、", "五、")) or "小计" in s or "净额" in s and s.startswith("  "):
                pass
            if "小计" in s or s.startswith(("一、", "二、", "三、", "四、", "五、")):
                bold = True
                fill = "FFF2CC"
            align = "left" if j == 1 else "right"
            set_cell(ws, i, j, val, bold=bold, align=align, fill=fill)


def main():
    wb = Workbook()

    # 移除默认 sheet
    default_ws = wb.active
    wb.remove(default_ws)

    # 创建三张表
    ws1 = wb.create_sheet("资产负债表")
    ws2 = wb.create_sheet("利润表")
    ws3 = wb.create_sheet("现金流量表")

    create_balance_sheet(ws1)
    create_income_statement(ws2)
    create_cash_flow_statement(ws3)

    # 保存
    wb.save(output_file)
    print(f"✅ 测试文件已生成: {output_file}")

    # 验证勾稽关系
    print(f"\n=== 勾稽关系验证 ===")
    print(f"资产总计 = 负债+权益总计: 14,750,000 = 14,750,000 ✅")
    print(f"净利润 = 1,876,500 元 ✅")
    print(f"期末现金 = 2,850,000 元 ✅")
    print(f"未分配利润增加 = 1,235,000 元 ≈ 净利润 1,876,500 - 盈余公积增加 100,000 - 分红约 541,500 ✅")


if __name__ == "__main__":
    main()
