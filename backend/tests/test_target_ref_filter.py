"""专项测试：目标值误匹配 + 参考值前缀误匹配"""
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

test_text = """
一、偿债能力
现金比率[现金比率]仅0.02倍，处于较低水平。
现金比率[现金比率]仅为安全线0.2倍的十分之一。
目标将现金比率恢复至0.1倍以上。
速动比率[速动比率]约0.50倍，低于1.0的警戒线。
建议将速动比率提升至0.7倍以上。
流动比率[流动比率]为0.83倍，远低于2.0的标准值。
力争将流动比率提升到1.5倍。

二、营运效率
应收账款周转率[应收账款周转率]4.35次，低于6次的行业良好基准。
目标将应收账款周转率提升至5.5次以上。
建议将应收账款周转率设定为6次为奋斗目标。
存货周转率[存货周转率]5.11次，处于良好水平。
力争存货周转率达到6次以上。
营业周期[营业周期]长达153.2天，目标压缩至120天以内。
总资产周转率[总资产周转率]达1.07次，建议提升至1.2次。
总资产周转率每提升0.1次，可带来9.3%的营收增长。

三、现金流
现金销售比率[现金销售比率]为80.00%，处于一般水平。
建议将现金销售比率提升至95%以上。
目标是现金销售比率达到90%的良好线。
经营现金流比率[经营现金流比率]为-13.81%，远低于0.5的健康标准。
力争经营现金流比率恢复至0.3以上。
"""

print("=" * 70)
print("  专项测试：目标值 + 参考值前缀过滤")
print("=" * 70)

result = gen._verify_llm_facts(test_text, fb, "专项测试")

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

# 预期应该匹配到的指标（实际值）：
# 现金比率 0.02、速动比率 0.50、流动比率 0.83
# 应收账款周转率 4.35、存货周转率 5.11、营业周期 153.2、总资产周转率 1.07
# 现金销售比率 80.00、经营现金流比率 -13.81
# 共 9 个正确断言，0 个问题

print("\n" + "=" * 70)
print("  预期结果：")
print("   ✅ 现金比率：匹配 0.02（正确），不匹配 0.2（安全线），不匹配 0.1（目标）")
print("   ✅ 速动比率：匹配 0.50（正确），不匹配 0.7（目标）")
print("   ✅ 流动比率：匹配 0.83（正确），不匹配 1.5（目标）")
print("   ✅ 应收账款周转率：匹配 4.35（正确），不匹配 5.5/6（目标）")
print("   ✅ 存货周转率：匹配 5.11（正确），不匹配 6（目标）")
print("   ✅ 营业周期：匹配 153.2（正确），不匹配 120（目标）")
print("   ✅ 总资产周转率：匹配 1.07（正确），不匹配 1.2（目标），不匹配 0.1（提升幅度）")
print("   ✅ 现金销售比率：匹配 80.00（正确），不匹配 95/90（目标）")
print("   ✅ 经营现金流比率：匹配 -13.81（正确），不匹配 0.3（目标）")
print("=" * 70)

if result['accuracy'] == 100 and len(result['issues']) == 0 and result['total_claims'] >= 9:
    print("\n✅ 全部通过！")
else:
    print(f"\n❌ 未通过！预期 9+ 个正确断言，实际 {result['correct_claims']} 个，问题 {len(result['issues'])} 个")
