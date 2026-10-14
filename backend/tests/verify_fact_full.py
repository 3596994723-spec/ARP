"""P2-2 最终全面验证：32个指标全覆盖 + 各种边界情况"""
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

# 模拟 LLM 输出：覆盖各章节常见表述 + 各种误匹配场景
test_text = """
一、偿债能力分析
流动比率[流动比率]为0.83倍，较上年下降了0.15倍。
速动比率[速动比率]仅0.50倍，处于较低水平。
现金比率[现金比率]更是低至0.02倍，即时偿付能力几乎为零。
资产负债率[资产负债率]高达80.58%，远超60%的警戒线。
产权比率[产权比率]达到4.88倍，财务杠杆极高。
利息保障倍数[利息保障倍数]跌至-1.69倍，已无力支付利息。
流动负债占比[流动负债占比]为87.23%，非流动负债占比[非流动负债占比]约12.77%。
权益乘数[权益乘数]约为6.06倍，权益比率[权益比率]仅16.50%。
长期资本负债率[长期资本负债率]为38.41%。
从资产负债率到流动负债占比约7个百分点的差距。

二、盈利能力分析
毛利率[毛利率]仅8.00%，远低于25%-40%的良好区间。
营业利润率[营业利润率]-9.80%，进一步下滑至负值区间。
净利率[净利率]为-11.00%，较上年下降超过300个百分点。
从毛利率到营业利润率高达17.8个百分点的落差，暴露费用管控失效。
净资产收益率[净资产收益率]暴跌至-43.48%，亏损严重。
总资产收益率[总资产收益率]为-11.76%，资产获利能力为负。
成本费用利润率[成本费用利润率]约为-8.95%。
每股收益[每股收益]为-0.55元，股东回报为负。
毛利率8%本身已处于行业需警惕区间（15%以下）。

三、营运效率分析
应收账款周转率[应收账款周转率]为4.35次，存货周转率[存货周转率]约5.11次。
总资产周转率[总资产周转率]达到1.07次，固定资产周转率[固定资产周转率]为3.45次。
营业周期[营业周期]长达153.23天，资金周转效率低下。
总资产周转率较上年下降了0.3次。

四、成长能力分析
营业收入增长率[营业收入增长率]为-37.50%，营收大幅下滑。
净利润增长率[净利润增长率]暴跌至-766.67%，亏损急剧扩大。
总资产增长率[总资产增长率]达22.62%，规模逆势扩张。
净资产增长率[净资产增长率]为-49.40%，净资产大幅缩水。
营业利润增长率[营业利润增长率]更是低至-590.00%。
净利润同比下降超过700个百分点。

五、现金流分析
经营现金流比率[经营现金流比率]为-13.81%，经营现金流为负。
现金到期债务比[现金到期债务比]约-0.25倍，短期偿债压力大。
现金销售比率[现金销售比率]达80.00%，回款情况尚可。
全部资产现金回收率[全部资产现金回收率]为-10.70%。
"""

print("=" * 70)
print("  P2-2 最终验证：32指标全覆盖")
print("=" * 70)

result = gen._verify_llm_facts(test_text, fb, "全面测试")

print(f"\n准确率: {result['accuracy']}%")
print(f"总断言数: {result['total_claims']}")
print(f"正确断言数: {result['correct_claims']}")
print(f"问题数: {len(result['issues'])}")

if result['issues']:
    print("\n❌ 问题列表:")
    for i, issue in enumerate(result['issues']):
        print(f"  [{i+1}] {issue['metric']}: {issue['type']}")
        print(f"       陈述值: {issue['stated']}")
        print(f"       期望值: {issue['expected']}")
        print(f"       误差: {issue['error_pct']}%")
else:
    print("\n✅ 所有断言全部正确！")

# 检查哪些指标没被覆盖到
print("\n" + "=" * 70)
print("  指标覆盖情况")
print("=" * 70)

total = len(fb["metrics_by_name"])
covered = result['total_claims']
print(f"\n总指标数: {total}")
print(f"匹配到的指标数: {covered}")
print(f"覆盖率: {covered/total*100:.1f}%")

# 手动检查未覆盖的指标
import re
uncovered = []
for name, fact in fb["metrics_by_name"].items():
    escaped = re.escape(name)
    pat = (
        rf'{escaped}'
        r'(?:'
        r'(?:\[[^\]]+\])?'
        r'(?:更|甚至|已经|就|才|均|都|更是|甚至是|已经是|只有|几乎|将近|接近)?'
        r'(?:为|是|约|达|达到|高达|约为|为约|保持在|维持在|上升至|下降至|提升至|降低至|仅|仅为|跌至|低至|长达|暴跌至|攀升至|回升至|回落至|下滑至|增长至|减少至|下降到|上升到)'
        r'|'
        r'\[[^\]]+\]'
        r')'
        r'\s*(-?[0-9]+(?:\.[0-9]+)?)'
        r'\s*(%|倍|次|天|元|万元|亿元)?'
    )
    if not re.search(pat, test_text):
        uncovered.append(name)

if uncovered:
    print(f"\n⚠️  测试文本中未出现的指标（不是bug，是测试用例没覆盖）: {len(uncovered)}个")
    for n in uncovered:
        f = fb["metrics_by_name"][n]
        print(f"   - {n}: {f['value']:.4f} {f['unit']}")

print("\n" + "=" * 70)
print("  验证结论")
print("=" * 70)

if result['accuracy'] == 100 and len(result['issues']) == 0:
    print("\n✅ 验证通过！事实校验准确率 100%，无任何误匹配。")
    print(f"   - 覆盖指标: {covered}/{total}")
    print(f"   - 正确断言: {result['correct_claims']}")
    print(f"   - 问题数: {len(result['issues'])}")
else:
    print(f"\n❌ 验证未通过！准确率: {result['accuracy']}%，问题数: {len(result['issues'])}")

print("\n" + "=" * 70)
