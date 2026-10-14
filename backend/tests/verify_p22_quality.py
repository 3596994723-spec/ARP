"""P2-2 验证：事实校验优化 + 引用密度提升"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

print("=" * 70)
print("  P2-2 验证：事实校验优化 + 引用密度提升")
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

# ========================================
# 8维质量明细
# ========================================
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
print("=== 分析深度详情（LLM新4维度）===")
print(f"  评分模式: {depth.get('scoring_mode')}")
print(f"  总分: {depth.get('score')}/{depth.get('max_score')}")
print(f"  1.结构完整性: {depth.get('structure_score')} ({depth.get('structure_found')})")
print(f"     包含: {depth.get('structure_items')}")
print(f"  2.深度工具多样性: {depth.get('depth_tools_score')} ({depth.get('depth_tools_count')})")
print(f"     使用了: {depth.get('depth_tools_used')}")
print(f"  3.逻辑链条深度: {depth.get('logic_depth_score')} ({depth.get('logic_items_found')})")
print(f"     包含: {depth.get('logic_items')}")
print(f"  4.证据支撑密度: {depth.get('evidence_score')} ({depth.get('evidence_method')})")
print(f"     平均证据比例: {depth.get('avg_evidence_ratio')}%")

# ========================================
# 各章节质量详情（重点看盈利、偿债是否被降级）
# ========================================
print()
print("=== 各章节质量详情 ===")
quality_stats = gen._quality_stats if hasattr(gen, '_quality_stats') else {}

print(f"  {'章节':<18} {'模式':<6} {'事实准确':<10} {'引用覆盖':<10} {'幻觉置信':<10} {'问题数':<8}")
print("  " + "-" * 65)

llm_count = 0
fallback_count = 0
total_cite_cov = 0
total_fact_acc = 0
total_hallu_conf = 0

# 直接遍历 quality_stats 输出各章节质量
all_labels = [
    "Ch2-综合概览", "Ch3-盈利能力", "Ch4-偿债能力", "Ch5-营运效率",
    "Ch6-成长能力", "Ch7-现金流", "Ch8-债务结构", "Ch9-风险分析", "Ch10-结论建议"
]

print(f"  {'章节':<18} {'模式':<6} {'事实准确':<10} {'引用覆盖':<10} {'幻觉置信':<10} {'问题数':<8}")
print("  " + "-" * 65)

llm_count = 0
fallback_count = 0
total_cite_cov = 0
total_fact_acc = 0
total_hallu_conf = 0

for label in all_labels:
    stats = quality_stats.get(label, {})
    is_llm = label in quality_stats
    lbl = label[:15]

    if is_llm:
        llm_count += 1
        fact_acc = stats.get('fact_accuracy', 0)
        cite_cov = stats.get('citation_coverage', 0)
        hallu_conf = stats.get('hallucination_confidence', 0)
        issues = stats.get('fact_issues', 0)
        total_cite_cov += cite_cov
        total_fact_acc += fact_acc
        total_hallu_conf += hallu_conf
        mode = "LLM"
    else:
        fallback_count += 1
        fact_acc = 0
        cite_cov = 0
        hallu_conf = 0
        issues = 0
        mode = "模板"

    print(f"  {lbl:<18} {mode:<6} {fact_acc:>6.1f}%   {cite_cov:>6.1f}%   {hallu_conf:>6.1f}%   {issues:>4}个")

# ========================================
# 性能数据
# ========================================
perf = report.extra.get("perf", {})
print()
print("=== 性能数据 ===")
print(f"  LLM模式: {perf.get('llm_mode')}")
print(f"  任务数: {perf.get('total_tasks')}, 并发数: {perf.get('max_workers')}")
print(f"  加速比: {perf.get('speedup_ratio')}x")
print(f"  成功: {perf.get('success_count')}, 降级: {perf.get('fallback_count')}, 失败: {perf.get('failed_count')}")

# ========================================
# 验证结论
# ========================================
print()
print("=" * 70)
print("  验证结论")
print("=" * 70)

# 1. 误杀问题
if fallback_count == 0:
    print("  [OK] 误杀问题解决：0 个章节被降级（P2-1 时是 2 个）")
elif fallback_count == 1:
    print(f"  [~] 部分改善：{fallback_count} 个章节被降级（P2-1 时是 2 个）")
else:
    print(f"  [!] 仍有 {fallback_count} 个章节被降级，需要进一步优化")

# 2. 引用密度
if llm_count > 0:
    avg_cite = total_cite_cov / llm_count
    avg_fact = total_fact_acc / llm_count
    avg_hallu = total_hallu_conf / llm_count
    print(f"\n  LLM章节平均质量：")
    print(f"    - 事实准确率：{avg_fact:.1f}%")
    print(f"    - 引用覆盖率：{avg_cite:.1f}%")
    print(f"    - 幻觉置信度：{avg_hallu:.1f}%")

    if avg_cite >= 90:
        print(f"  [OK] 引用密度大幅提升：平均 {avg_cite:.1f}%（P2-1 时 ~45%）")
    elif avg_cite >= 70:
        print(f"  [~] 引用密度有所提升：平均 {avg_cite:.1f}%（P2-1 时 ~45%）")
    else:
        print(f"  [!] 引用密度提升不明显：平均 {avg_cite:.1f}%")

# 3. 分析深度
depth_score = depth.get('score', 0)
if depth_score >= 12:
    print(f"\n  [OK] 分析深度保持：{depth_score}/15 分（目标 >=12）")
else:
    print(f"\n  [~] 分析深度：{depth_score}/15 分")

print()
print("=" * 70)
print("  验证完成")
print("=" * 70)
