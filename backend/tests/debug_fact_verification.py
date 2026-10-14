"""P2-2 调试：查看 Ch3 和 Ch5 事实校验的具体问题"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

print("=" * 70)
print("  调试：Ch3 和 Ch5 事实校验详细问题")
print("=" * 70)

parser = FinanceParser()
pr = parser.parse_file(test_file)
calc = FinanceCalculator()
mr = calc.calculate(pr.statements)
chk = ArticulationChecker()
ar = chk.check(pr.statements)

# 我们需要拿到每个章节的原始 LLM 文本和事实基准库，然后手动调用 _verify_llm_facts
# 最简单的办法：先生成报告，然后从 quality_stats 里找 issues 详情

# 但 quality_stats 里只存了 issues 的数量，没有存具体内容
# 所以我们需要 monkey-patch 一下，或者直接用生成器的方法

t0 = time.perf_counter()
gen = ReportGenerator(use_llm=True)

# 在生成前，我们先把 _detect_hallucination 包一层，把 issues 存下来
original_detect = gen._detect_hallucination
debug_issues = {}

def debug_detect(text, fact_base, section_label=""):
    result = original_detect(text, fact_base, section_label)
    debug_issues[section_label] = {
        "fact_result": result["fact_result"],
        "all_issues": result["issues"],
        "text_sample": text[:500],
    }
    return result

gen._detect_hallucination = debug_detect

report = gen.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度')
elapsed = time.perf_counter() - t0

print(f"\n生成完成，耗时 {elapsed:.1f}s")
print()

# 输出 Ch3 和 Ch5 的详细问题
for label in ["Ch3-盈利能力", "Ch5-营运效率", "Ch4-偿债能力"]:
    if label not in debug_issues:
        print(f"[跳过] {label} 不在调试结果中（可能被降级了）")
        continue

    data = debug_issues[label]
    fact_result = data["fact_result"]
    all_issues = data["all_issues"]

    print("=" * 70)
    print(f"  {label}")
    print("=" * 70)
    print(f"  事实准确率：{fact_result['accuracy']}%")
    print(f"  总断言数（去重后）：{fact_result['total_claims']}")
    print(f"  正确断言数：{fact_result['correct_claims']}")
    print(f"  问题数：{len(fact_result['issues'])}")
    print()

    # 输出事实校验的具体问题
    print("  --- 事实校验问题 ---")
    for i, issue in enumerate(fact_result["issues"]):
        print(f"  [{i+1}] {issue['metric']}")
        print(f"       类型: {issue['type']}")
        print(f"       严重度: {issue['severity']}")
        print(f"       LLM陈述值: {issue['stated']}")
        print(f"       实际期望值: {issue['expected']}")
        print(f"       误差: {issue['error_pct']}%")
        print()

    # 输出其他幻觉问题（未知指标等）
    other_issues = [iss for iss in all_issues if iss.get("type") not in ("value_error", "value_deviation")]
    if other_issues:
        print("  --- 其他幻觉问题 ---")
        for i, issue in enumerate(other_issues):
            print(f"  [{i+1}] {issue['type']}: {issue.get('term', issue.get('count', ''))}")
            print(f"       严重度: {issue['severity']}")
        print()

    # 输出文本前 500 字，看看 LLM 是怎么写的
    print("  --- LLM 文本前 500 字 ---")
    print(data["text_sample"])
    print()

print("=" * 70)
print("  调试完成")
print("=" * 70)
