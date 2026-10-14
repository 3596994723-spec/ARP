"""P2-1 LLM模式验证：对比分析深度和质量分提升"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

print("=" * 60)
print("  P2-1 LLM 模式验证")
print("=" * 60)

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

bd = report.extra.get("quality_breakdown", {})
print("=== 8维质量明细 ===")
for key, val in bd.items():
    if isinstance(val, dict) and "score" in val:
        bar = "█" * int(val["score"] / val["max_score"] * 20)
        print(f"  {key:25s}: {val['score']:5.1f}/{val['max_score']:3.0f}  {bar}")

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

perf = report.extra.get("perf", {})
print()
print("=== 性能数据 ===")
print(f"  LLM模式: {perf.get('llm_mode')}")
print(f"  任务数: {perf.get('total_tasks')}, 并发数: {perf.get('max_workers')}")
print(f"  加速比: {perf.get('speedup_ratio')}x")
print(f"  成功: {perf.get('success_count')}, 降级: {perf.get('fallback_count')}, 失败: {perf.get('failed_count')}")
print(f"  各任务耗时:")
for label, cost in (perf.get("task_times") or {}).items():
    print(f"    {label}: {cost}s")

print()
print("=" * 60)
print("  验证完成")
print("=" * 60)
