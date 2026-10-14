"""快速查看关键指标的实际值，用于反推误匹配原因"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

parser = FinanceParser()
pr = parser.parse_file(test_file)
calc = FinanceCalculator()
mr = calc.calculate(pr.statements)

print("=" * 70)
print("  关键指标实际值")
print("=" * 70)

target_metrics = [
    "毛利率", "净利率", "净资产收益率", "总资产收益率", "营业利润率",
    "销售净利率", "销售毛利率",
    "流动比率", "速动比率", "现金比率", "资产负债率", "利息保障倍数",
    "应收账款周转率", "存货周转率", "总资产周转率", "流动资产周转率",
    "营业周期", "应收账款周转天数", "存货周转天数",
    "营业收入增长率", "净利润增长率", "总资产增长率",
    "经营现金流比率", "现金销售比率", "现金流动负债比",
]

for m in mr.metrics:
    if m.metric_name in target_metrics:
        val = m.metric_value
        unit = m.metric_unit
        # 格式化显示
        if unit == "%" and val is not None:
            display = f"{val*100:.2f}%"
        elif val is not None:
            display = f"{val:.4f} {unit}"
        else:
            display = "None"
        print(f"  {m.metric_name:<20} = {display}  (原始值: {val})")

print("=" * 70)
