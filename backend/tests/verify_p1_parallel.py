"""
P1-1 验证脚本：测试 LLM 并发生成效果

对比：串行模式 vs 并发模式
"""
import sys
import os
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator
from app.config import settings

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

def run_test(use_llm, parallel):
    """运行一次测试，返回耗时和报告信息"""
    # 准备数据
    parser = FinanceParser()
    pr = parser.parse_file(test_file)
    calc = FinanceCalculator()
    mr = calc.calculate(pr.statements)
    chk = ArticulationChecker()
    ar = chk.check(pr.statements)

    # 临时修改并发配置
    old_parallel = settings.PERF_LLM_PARALLEL
    settings.PERF_LLM_PARALLEL = parallel

    try:
        t0 = time.perf_counter()
        gen = ReportGenerator(use_llm=use_llm)
        report = gen.generate(
            metrics_result=mr,
            articulation_result=ar,
            statements=pr.statements,
            report_type='standard',
            company_name='测试公司',
            report_period='2025年度',
        )
        t1 = time.perf_counter()
        elapsed = t1 - t0

        perf = report.extra.get('perf', {}) if report.extra else {}
        return {
            "elapsed": elapsed,
            "report": report,
            "perf": perf,
        }
    finally:
        settings.PERF_LLM_PARALLEL = old_parallel


def main():
    print("=" * 70)
    print("  P1-1 LLM 并发优化验证")
    print("=" * 70)
    print(f"\nLLM 模型: {settings.LLM_MODEL}")
    print(f"API Key: {'已配置' if settings.LLM_API_KEY else '未配置'}")

    if not settings.LLM_API_KEY:
        print("\n❌ 未配置 API Key，无法运行 LLM 模式测试")
        return

    # 1. 纯模板模式基线
    print("\n" + "-" * 70)
    print("  【1/3】纯模板模式（基线）")
    print("-" * 70)
    res = run_test(use_llm=False, parallel=False)
    print(f"  总耗时: {res['elapsed']:.3f}s")
    print(f"  字数: {res['report'].total_words}")
    print(f"  质量分: {res['report'].quality_score}")
    print(f"  LLM 模式: {res['perf'].get('llm_mode')}")

    # 2. LLM 串行模式
    print("\n" + "-" * 70)
    print("  【2/3】LLM 串行模式（对比基线）")
    print("-" * 70)
    res_serial = run_test(use_llm=True, parallel=False)
    perf_s = res_serial['perf']
    print(f"  总耗时: {res_serial['elapsed']:.3f}s")
    print(f"  字数: {res_serial['report'].total_words}")
    print(f"  质量分: {res_serial['report'].quality_score}")
    print(f"  LLM 模式: {perf_s.get('llm_mode')}")

    # 3. LLM 并发模式
    print("\n" + "-" * 70)
    print(f"  【3/3】LLM 并发模式（{settings.PERF_LLM_MAX_WORKERS} 并发）")
    print("-" * 70)
    res_parallel = run_test(use_llm=True, parallel=True)
    perf_p = res_parallel['perf']
    print(f"  总耗时: {res_parallel['elapsed']:.3f}s")
    print(f"  字数: {res_parallel['report'].total_words}")
    print(f"  质量分: {res_parallel['report'].quality_score}")

    # 详细性能数据
    print("\n  📊 并发性能详情:")
    print(f"    LLM 任务数: {perf_p.get('total_tasks', '?')}")
    print(f"    并发数: {perf_p.get('max_workers', '?')}")
    print(f"    LLM 总耗时: {perf_p.get('total_cost_seconds', '?')}s")
    print(f"    单任务平均: {perf_p.get('avg_task_cost_seconds', '?')}s")
    print(f"    最快任务: {perf_p.get('min_task_cost_seconds', '?')}s")
    print(f"    最慢任务: {perf_p.get('max_task_cost_seconds', '?')}s")
    print(f"    加速比: {perf_p.get('speedup_ratio', '?')}x")
    print(f"    成功: {perf_p.get('success_count', '?')}, "
          f"降级: {perf_p.get('fallback_count', '?')}, "
          f"失败: {perf_p.get('failed_count', '?')}")

    task_times = perf_p.get('task_times', {})
    if task_times:
        print(f"\n  📋 各任务耗时:")
        for label, cost in task_times.items():
            print(f"    {label}: {cost}s")

    # 对比总结
    print("\n" + "=" * 70)
    print("  🎯 效果对比总结")
    print("=" * 70)

    serial_time = res_serial['elapsed']
    parallel_time = res_parallel['elapsed']
    speedup = serial_time / max(parallel_time, 0.001)

    print(f"\n  纯模板: {res['elapsed']:.3f}s")
    print(f"  LLM串行: {serial_time:.3f}s")
    print(f"  LLM并发: {parallel_time:.3f}s")
    print(f"  加速比: {speedup:.2f}x")
    print(f"  时间减少: {(1 - parallel_time/serial_time)*100:.1f}%")

    quality_s = res_serial['report'].quality_score
    quality_p = res_parallel['report'].quality_score
    print(f"\n  串行质量分: {quality_s}")
    print(f"  并发质量分: {quality_p}")
    print(f"  质量变化: {'+' if quality_p >= quality_s else ''}{quality_p - quality_s:.1f}分")

    print("\n✅ P1-1 验证完成！")


if __name__ == '__main__':
    main()
