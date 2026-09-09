"""
报告生成性能基准测试

用途：建立性能基线，优化前后对比
运行方式：python -m tests.benchmark_report
"""
import sys
import os
import time
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator

# ============================================================
# 测试用例配置
# ============================================================
TEST_CASES = [
    {
        "name": "高风险数据_华盛科技",
        "file": os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx'),
    },
]


def run_benchmark(file_path: str, use_llm: bool = False, warmup: int = 1, runs: int = 3):
    """运行单次基准测试"""
    # 准备数据（不计入报告生成时间）
    parser = FinanceParser()
    pr = parser.parse_file(file_path)
    calc = FinanceCalculator()
    mr = calc.calculate(pr.statements)
    chk = ArticulationChecker()
    ar = chk.check(pr.statements)

    results = {
        "use_llm": use_llm,
        "runs": runs,
        "warmup": warmup,
        "runs_detail": [],
        "avg": {},
    }

    total_runs = warmup + runs

    for i in range(total_runs):
        is_warmup = i < warmup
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
        elapsed = round(t1 - t0, 4)

        perf = report.extra.get('perf', {}) if report.extra else {}
        run_detail = {
            "run_index": i + 1,
            "is_warmup": is_warmup,
            "total_seconds": elapsed,
            "total_words": report.total_words,
            "chapter_count": len(report.chapters),
            "citation_count": report.total_citations,
            "quality_score": report.quality_score,
            "template_cost_seconds": perf.get('template_cost_seconds'),
            "llm_cost_seconds": perf.get('llm_cost_seconds'),
            "quality_cost_seconds": perf.get('quality_cost_seconds'),
            "llm_task_count": perf.get('llm_task_count'),
        }
        results["runs_detail"].append(run_detail)

        if not is_warmup:
            print(f"  Run {i - warmup + 1}/{runs}: {elapsed:.3f}s "
                  f"| {report.total_words}字 | {len(report.chapters)}章 | "
                  f"{report.total_citations}引用 | 质量分 {report.quality_score}")

    # 计算平均值（排除 warmup）
    valid_runs = [r for r in results["runs_detail"] if not r["is_warmup"]]
    if valid_runs:
        results["avg"] = {
            "total_seconds": round(sum(r["total_seconds"] for r in valid_runs) / len(valid_runs), 4),
            "total_words": int(sum(r["total_words"] for r in valid_runs) / len(valid_runs)),
            "chapter_count": int(sum(r["chapter_count"] for r in valid_runs) / len(valid_runs)),
            "citation_count": int(sum(r["citation_count"] for r in valid_runs) / len(valid_runs)),
            "quality_score": round(sum(r["quality_score"] for r in valid_runs) / len(valid_runs), 1),
        }

    return results


def main():
    print("=" * 70)
    print("  报告生成性能基准测试")
    print("=" * 70)

    all_results = {}

    for case in TEST_CASES:
        name = case["name"]
        file_path = case["file"]

        if not os.path.exists(file_path):
            print(f"\n⚠️  测试文件不存在: {file_path}，跳过 {name}")
            continue

        print(f"\n▶ 测试用例: {name}")
        print(f"  文件: {os.path.basename(file_path)}")

        # 无 LLM 模式
        print(f"\n  --- 无 LLM 模式（模板生成）---")
        no_llm_result = run_benchmark(file_path, use_llm=False, warmup=1, runs=5)
        avg = no_llm_result["avg"]
        print(f"  平均耗时: {avg['total_seconds']:.4f}s")
        print(f"  平均字数: {avg['total_words']}")
        print(f"  平均引用: {avg['citation_count']}")
        print(f"  平均质量分: {avg['quality_score']}")

        all_results[name] = {
            "no_llm": no_llm_result,
            "has_llm": None,
        }

        # LLM 模式（可选，需要配置 API key）
        try:
            from app.config import settings
            if settings.LLM_ENABLED and settings.DOUBAO_API_KEY:
                print(f"\n  --- 有 LLM 模式 ---")
                llm_result = run_benchmark(file_path, use_llm=True, warmup=0, runs=2)
                avg_llm = llm_result["avg"]
                print(f"  平均耗时: {avg_llm['total_seconds']:.4f}s")
                print(f"  平均字数: {avg_llm['total_words']}")
                print(f"  平均引用: {avg_llm['citation_count']}")
                print(f"  平均质量分: {avg_llm['quality_score']}")
                all_results[name]["has_llm"] = llm_result
            else:
                print(f"\n  ℹ️  LLM 未配置，跳过有 LLM 模式测试")
        except Exception as e:
            print(f"\n  ℹ️  LLM 模式测试跳过: {e}")

    # 输出汇总
    print("\n" + "=" * 70)
    print("  基准测试结果汇总")
    print("=" * 70)

    for name, res in all_results.items():
        print(f"\n📊 {name}:")
        no_llm_avg = res["no_llm"]["avg"]
        print(f"   无LLM模式: {no_llm_avg['total_seconds']:.4f}s | "
              f"{no_llm_avg['total_words']}字 | {no_llm_avg['citation_count']}引用 | "
              f"质量分 {no_llm_avg['quality_score']}")

        if res["has_llm"]:
            llm_avg = res["has_llm"]["avg"]
            print(f"   有LLM模式: {llm_avg['total_seconds']:.4f}s | "
                  f"{llm_avg['total_words']}字 | {llm_avg['citation_count']}引用 | "
                  f"质量分 {llm_avg['quality_score']}")

    # 保存结果到文件
    output_path = os.path.join(os.path.dirname(__file__), '..', 'output', 'benchmark_results.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n💾 详细结果已保存到: {output_path}")


if __name__ == '__main__':
    main()
