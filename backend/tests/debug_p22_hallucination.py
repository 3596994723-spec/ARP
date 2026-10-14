"""P2-2 调试版：查看幻觉检测具体问题"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

print("=" * 70)
print("  P2-2 调试：查看幻觉检测具体问题")
print("=" * 70)

parser = FinanceParser()
pr = parser.parse_file(test_file)
calc = FinanceCalculator()
mr = calc.calculate(pr.statements)
chk = ArticulationChecker()
ar = chk.check(pr.statements)

t0 = time.perf_counter()
gen = ReportGenerator(use_llm=True)
report = gen.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度')
elapsed = time.perf_counter() - t0

print(f"\n总耗时: {elapsed:.1f}s")
print(f"总字数: {report.total_words}")
print(f"总引用: {report.total_citations}")
print(f"质量分: {report.quality_score}")
print()

# 调试：打印每个章节的幻觉检测详情
print("=" * 70)
print("  各章节幻觉检测详情")
print("=" * 70)

# 我们需要拿到每个章节的 hallu_result，但 quality_stats 里没有存 issues
# 让我们直接看日志输出里的信息
# 不过 quality_stats 里有 hallucination_issues（总问题数）和 fact_issues（事实问题数）
# 差值就是其他问题（未知指标、主观断言等）

quality_stats = gen._quality_stats if hasattr(gen, '_quality_stats') else {}

print(f"\n  {'章节':<18} {'模式':<6} {'事实问题':<8} {'总问题':<8} {'其他问题':<8} {'置信度':<8}")
print("  " + "-" * 60)

for ch in report.chapters:
    lbl = ch.title[:15] if len(ch.title) > 15 else ch.title
    stats = quality_stats.get(ch.title, {})
    is_llm = ch.title in quality_stats

    if is_llm:
        fact_issues = stats.get('fact_issues', 0)
        total_issues = stats.get('hallucination_issues', 0)
        other_issues = total_issues - fact_issues
        hallu_conf = stats.get('hallucination_confidence', 0)
        mode = "LLM"
    else:
        fact_issues = 0
        total_issues = 0
        other_issues = 0
        hallu_conf = 0
        mode = "模板"

    print(f"  {lbl:<18} {mode:<6} {fact_issues:>5}个  {total_issues:>5}个  {other_issues:>5}个  {hallu_conf:>5.1f}%")

print()
print("  说明：")
print("    - 事实问题：数值校验发现的问题")
print("    - 其他问题：未知指标、主观断言等（=总问题-事实问题）")
print("    - 如果其他问题很多，可能是未知指标检测太严")

# ========================================
# 8维质量明细
# ========================================
print()
bd = report.extra.get("quality_breakdown", {})
print("=== 8维质量明细 ===")
for key, val in bd.items():
    if isinstance(val, dict) and "score" in val:
        bar = "█" * int(val["score"] / val["max_score"] * 20)
        print(f"  {key:25s}: {val['score']:5.1f}/{val['max_score']:3.0f}  {bar}")

# ========================================
# 分析深度详情
# ========================================
print()
depth = bd.get("analysis_depth", {})
print("=== 分析深度详情 ===")
print(f"  评分模式: {depth.get('scoring_mode')}")
print(f"  总分: {depth.get('score')}/{depth.get('max_score')}")
print(f"  1.结构完整性: {depth.get('structure_score')} ({depth.get('structure_found')})")
print(f"  2.深度工具多样性: {depth.get('depth_tools_score')} ({depth.get('depth_tools_count')})")
print(f"     使用了: {depth.get('depth_tools_used')}")
print(f"  3.逻辑链条深度: {depth.get('logic_depth_score')} ({depth.get('logic_items_found')})")
print(f"  4.证据支撑密度: {depth.get('evidence_score')}")
print(f"     平均证据比例: {depth.get('avg_evidence_ratio')}%")

# ========================================
# 性能数据
# ========================================
perf = report.extra.get("perf", {})
print()
print("=== 性能数据 ===")
print(f"  加速比: {perf.get('speedup_ratio')}x")
print(f"  成功: {perf.get('success_count')}, 降级: {perf.get('fallback_count')}, 失败: {perf.get('failed_count')}")

print()
print("=" * 70)
print("  调试完成")
print("=" * 70)
