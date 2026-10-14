"""单元测试：验证事实校验的误匹配过滤是否有效"""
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
fact_base = gen._build_metric_fact_base(mr.metrics)

# 模拟 LLM 可能输出的文本（包含各种误匹配场景）
test_text = """公司盈利能力处于极弱水平。
毛利率[毛利率]仅8.00%，净利率[净利率]为-11.00%，净资产收益率[净资产收益率]跌至-43.48%。
毛利率[毛利率]8.00%本身已处于行业需警惕区间（15%以下）。
从毛利率到营业利润率高达17.8个百分点的落差，暴露费用管控失效。
营业利润率[营业利润率]-9.80%进一步下滑至负值区间。
毛利率远低于25%-40%的良好区间。
速动比率[速动比率]仅0.50倍，处于警示状态。
现金比率[现金比率]更是低至0.02倍，即时偿付能力几乎为零。
"""

print("=" * 70)
print("  事实校验单元测试")
print("=" * 70)

result = gen._verify_llm_facts(test_text, fact_base, "测试")

print(f"\n准确率: {result['accuracy']}%")
print(f"总断言数: {result['total_claims']}")
print(f"正确断言数: {result['correct_claims']}")
print(f"问题数: {len(result['issues'])}")

# 输出所有匹配到的指标（从 fact_base 里检查哪些被匹配到了）
print("\n所有指标匹配状态:")
for name, fact in fact_base["metrics_by_name"].items():
    if name in ["毛利率", "营业利润率", "速动比率", "现金比率", "净利率", "净资产收益率", "总资产收益率", "成本费用利润率"]:
        found = False
        for iss in result['issues']:
            if iss['metric'] == name:
                found = True
                break
        # 如果不在 issues 里，也可能是 correct 的，但我们的接口没返回
        # 简单起见，我们再单独调用一次 _verify 看看哪些被匹配了
        print(f"  {name}: 期望值={fact['value']:.4f} {fact['unit']}")

if result['issues']:
    print("\n问题列表:")
    for i, issue in enumerate(result['issues']):
        print(f"  [{i+1}] {issue['metric']}: {issue['type']}")
        print(f"       陈述值: {issue['stated']}")
        print(f"       期望值: {issue['expected']}")
        print(f"       误差: {issue['error_pct']}%")
        print(f"       严重度: {issue['severity']}")

print("\n" + "=" * 70)
print("  预期结果：")
print("   ✅ 毛利率：匹配到 8.00%（正确），不匹配 15%（阈值），不匹配 17.8（差值）")
print("   ✅ 营业利润率：匹配到 -9.80%（正确），不匹配 17.8（差值）")
print("   ✅ 速动比率：匹配到 0.50（正确）")
print("   ✅ 现金比率：匹配到 0.02（正确）")
print("=" * 70)
