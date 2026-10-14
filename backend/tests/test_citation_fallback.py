"""测试：引用标注后处理兜底效果"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.report_generator import ReportGenerator
from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')
parser = FinanceParser()
pr = parser.parse_file(test_file)
calc = FinanceCalculator()
mr = calc.calculate(pr.statements)

gen = ReportGenerator()
fb = gen._build_metric_fact_base(mr.metrics)

# 测试场景1：完全没有引用标注（模拟 LLM 全忘的情况）
test_no_markers = """
公司盈利能力分析：
本期毛利率仅8.00%，远低于行业平均水平。
净利率为-11.00%，营业利润率-9.80%，均为负值。
净资产收益率跌至-43.48%，股东权益被严重侵蚀。
总资产收益率约为-11.76%，资产获利能力不足。
成本费用利润率为-8.95%，反映成本控制能力较弱。
每股收益为-0.55元，每股盈利为负。
"""

# 测试场景2：部分有标注（模拟 LLM 漏了几个）
test_partial = """
公司盈利能力分析：
本期毛利率[毛利率]仅8.00%，远低于行业平均水平。
净利率为-11.00%，营业利润率[营业利润率]-9.80%，均为负值。
净资产收益率跌至-43.48%，股东权益被严重侵蚀。
总资产收益率[总资产收益率]约为-11.76%，资产获利能力不足。
成本费用利润率为-8.95%，反映成本控制能力较弱。
每股收益为-0.55元，每股盈利为负。
"""

# 测试场景3：Ch6 成长能力（模拟 Ch6 经常 0% 的情况）
test_growth = """
公司成长能力分析：
营业收入增长率为-37.50%，营收大幅下滑。
净利润增长率暴跌至-766.67%，亏损急剧扩大。
总资产增长率达22.62%，规模逆势扩张。
净资产增长率为-49.40%，净资产大幅缩水。
营业利润增长率更是低至-590.00%。
"""

scenarios = [
    ("完全无标注", test_no_markers),
    ("部分标注", test_partial),
    ("成长能力(模拟Ch6)", test_growth),
]

print("=" * 70)
print("  引用标注后处理兜底测试")
print("=" * 70)

all_pass = True
for label, text in scenarios:
    result = gen._process_citation_markers(text, fb)
    print(f"\n【{label}】")
    print(f"  引用覆盖率: {result['coverage_rate']}%")
    print(f"  引用数量: {result['citation_count']}")
    
    # 检查提及的指标有多少
    mentioned = 0
    for name in fb["metrics_by_name"].keys():
        if name in text:
            mentioned += 1
    
    print(f"  提及指标数: {mentioned}")
    print(f"  有引用的指标数: {len(result['citations'])}")
    
    # 看看处理后的文本前 300 字
    print(f"  处理后前300字:")
    preview = result['processed_text'][:300]
    for line in preview.split('\n'):
        if line.strip():
            print(f"    {line}")
    
    status = "✅" if result['coverage_rate'] >= 90 else "❌"
    print(f"  结果: {status} {'通过' if result['coverage_rate'] >= 90 else '未通过'}")
    
    if result['coverage_rate'] < 90:
        all_pass = False

print("\n" + "=" * 70)
if all_pass:
    print("  ✅ 全部测试通过！兜底逻辑有效")
else:
    print("  ❌ 部分测试未通过，需要优化")
print("=" * 70)
