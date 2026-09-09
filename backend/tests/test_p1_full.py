"""
P1 阶段全面测试脚本

测试内容：
1. 模板模式生成（质量分/字数/引用/章节完整性）
2. 进度回调功能
3. 线程安全机制（并发下引用ID不重复、质量统计不丢失）
4. 质量评分体系（8维度）
5. 跨章节一致性校验
6. LLM 并发模式（可选）
"""
import sys
import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator
from app.config import settings

test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

# 全局测试结果
test_results = []


def test(name, func):
    """测试包装器"""
    print(f"\n{'='*60}")
    print(f"  🧪 {name}")
    print(f"{'='*60}")
    try:
        result = func()
        print(f"  ✅ PASS")
        test_results.append((name, "PASS", ""))
        return result
    except AssertionError as e:
        print(f"  ❌ FAIL: {e}")
        test_results.append((name, "FAIL", str(e)))
        return None
    except Exception as e:
        print(f"  💥 ERROR: {e}")
        import traceback
        traceback.print_exc()
        test_results.append((name, "ERROR", str(e)))
        return None


def load_test_data():
    """加载测试数据"""
    parser = FinanceParser()
    pr = parser.parse_file(test_file)
    calc = FinanceCalculator()
    mr = calc.calculate(pr.statements)
    chk = ArticulationChecker()
    ar = chk.check(pr.statements)
    return pr, mr, ar


def test_template_mode():
    """1. 模板模式生成测试"""
    pr, mr, ar = load_test_data()
    gen = ReportGenerator(use_llm=False)
    report = gen.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度')

    # 基础断言
    assert report is not None, "报告生成失败"
    assert len(report.chapters) == 10, f"章节数应为10，实际{len(report.chapters)}"
    assert report.total_words > 15000, f"字数应>15000，实际{report.total_words}"
    assert report.total_citations > 100, f"引用数应>100，实际{report.total_citations}"
    assert report.quality_score >= 78, f"质量分应>=78，实际{report.quality_score}"
    assert report.report_no.startswith("RPT"), f"报告编号格式错误: {report.report_no}"
    assert "测试公司" in report.report_title, "报告标题应包含公司名"

    # 每章检查
    for i, ch in enumerate(report.chapters, 1):
        assert str(ch.chapter_no) == str(i), f"第{i}章编号错误，实际={ch.chapter_no}"
        assert ch.chapter_title, f"第{i}章标题为空"
        assert len(ch.sections) > 0, f"第{i}章没有小节"
        total_cits = sum(len(s.citations) for s in ch.sections)
        assert total_cits > 0, f"第{i}章没有引用"

    # extra 字段检查
    assert report.extra is not None, "extra 为空"
    assert "quality_breakdown" in report.extra, "缺少 quality_breakdown"
    assert "consistency_check" in report.extra, "缺少 consistency_check"
    assert "perf" in report.extra, "缺少 perf"

    perf = report.extra["perf"]
    assert "llm_mode" in perf, "perf 缺少 llm_mode"
    assert "total_cost_seconds" in perf, "perf 缺少 total_cost_seconds"
    assert "total_words" in perf, "perf 缺少 total_words"
    assert perf["llm_mode"] == "none", f"模板模式应为 none，实际{perf['llm_mode']}"

    print(f"  章节数: {len(report.chapters)}")
    print(f"  总字数: {report.total_words}")
    print(f"  总引用: {report.total_citations}")
    print(f"  质量分: {report.quality_score}")
    print(f"  耗时: {perf['total_cost_seconds']}s")
    print(f"  LLM模式: {perf['llm_mode']}")

    return report


def test_progress_callback():
    """2. 进度回调功能测试"""
    pr, mr, ar = load_test_data()

    progress_log = []
    call_count = 0
    last_progress = 0
    progress_mono_inc = True

    def on_progress(sub_stage, sub_progress, message):
        nonlocal call_count, last_progress, progress_mono_inc
        call_count += 1
        if sub_progress < last_progress:
            progress_mono_inc = False
        last_progress = max(last_progress, sub_progress)
        progress_log.append((sub_stage, sub_progress, message))

    gen = ReportGenerator(use_llm=False, progress_callback=on_progress)
    report = gen.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度')

    # 断言
    assert call_count > 5, f"进度回调次数应>5，实际{call_count}"
    assert progress_mono_inc, "进度不是单调递增的"
    assert last_progress == 100, f"最终进度应为100%，实际{last_progress}%"

    # 检查关键阶段是否存在
    stages = [s for s, _, _ in progress_log]
    assert "init" in stages, "缺少 init 阶段"
    assert "template" in stages, "缺少 template 阶段"
    assert "quality" in stages, "缺少 quality 阶段"
    assert "complete" in stages, "缺少 complete 阶段"

    print(f"  回调次数: {call_count}")
    print(f"  最终进度: {last_progress}%")
    print(f"  单调递增: {'是' if progress_mono_inc else '否'}")
    print(f"  阶段列表: {list(set(stages))}")
    print(f"  进度节点:")
    for stage, prog, msg in progress_log:
        print(f"    [{stage:10s}] {prog:3d}%  {msg}")

    # 测试 generate 方法覆盖 progress_callback
    progress_log2 = []
    def on_progress2(sub_stage, sub_progress, message):
        progress_log2.append((sub_stage, sub_progress, message))

    gen2 = ReportGenerator(use_llm=False, progress_callback=on_progress)
    report2 = gen2.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度',
                           progress_callback=on_progress2)
    assert len(progress_log2) > 5, "generate 参数覆盖回调失败"

    return True


def test_thread_safety():
    """3. 线程安全机制测试"""
    print("  测试引用计数器线程安全...")

    gen = ReportGenerator(use_llm=False)
    num_threads = 10
    cites_per_thread = 100

    def add_citations(thread_id):
        results = []
        for i in range(cites_per_thread):
            cite = gen._add_citation(f"test-{thread_id}-{i}", f"src-{thread_id}")
            results.append(cite["citation_id"])
        return results

    all_cite_ids = []
    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = [executor.submit(add_citations, i) for i in range(num_threads)]
        for future in as_completed(futures):
            all_cite_ids.extend(future.result())

    total_expected = num_threads * cites_per_thread
    assert len(all_cite_ids) == total_expected, f"引用总数应为{total_expected}，实际{len(all_cite_ids)}"

    # 检查是否有重复ID
    unique_ids = set(all_cite_ids)
    duplicates = len(all_cite_ids) - len(unique_ids)
    assert duplicates == 0, f"存在 {duplicates} 个重复的引用ID"

    # 检查ID范围
    assert min(all_cite_ids) == 1, f"最小ID应为1，实际{min(all_cite_ids)}"
    assert max(all_cite_ids) == total_expected, f"最大ID应为{total_expected}，实际{max(all_cite_ids)}"

    print(f"  ✅ 引用计数器安全: {total_expected} 个引用，0重复")

    # 测试质量统计线程安全
    print("  测试质量统计线程安全...")
    gen2 = ReportGenerator(use_llm=False)
    num_stats = 50

    def add_stat(stat_id):
        gen2._record_quality_stat(f"section-{stat_id}", {"score": stat_id, "data": f"test-{stat_id}"})

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(add_stat, i) for i in range(num_stats)]
        for future in as_completed(futures):
            future.result()

    quality_stats = getattr(gen2, '_quality_stats', {})
    assert len(quality_stats) == num_stats, f"质量统计数应为{num_stats}，实际{len(quality_stats)}"
    for i in range(num_stats):
        key = f"section-{i}"
        assert key in quality_stats, f"缺少统计项 {key}"
        assert quality_stats[key]["score"] == i, f"统计项 {key} 数据错误"

    print(f"  ✅ 质量统计安全: {num_stats} 个统计项，全部正确")

    # 测试降级标记线程安全
    print("  测试降级标记线程安全...")
    gen3 = ReportGenerator(use_llm=False)
    assert gen3._llm_fallback == False, "初始降级状态应为False"

    def mark_fallback():
        gen3._mark_llm_fallback()

    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(mark_fallback) for _ in range(100)]
        for future in as_completed(futures):
            future.result()

    assert gen3._llm_fallback == True, "降级标记未正确设置"
    print(f"  ✅ 降级标记安全: 100次并发标记，最终状态正确")

    return True


def test_quality_scoring():
    """4. 质量评分体系测试"""
    pr, mr, ar = load_test_data()
    gen = ReportGenerator(use_llm=False)
    report = gen.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度')

    breakdown = report.extra.get("quality_breakdown", {})
    assert breakdown, "质量明细为空"

    # 检查8个维度
    expected_dims = [
        "data_accuracy",        # 数据准确性
        "citation_coverage",    # 引用覆盖度
        "analysis_depth",       # 分析深度
        "suggestion_actionability", # 建议可操作性
        "metric_completeness",  # 指标完整性
        "articulation",         # 勾稽通过率
        "chapter_completeness", # 章节完整性
        "consistency",          # 一致性
    ]

    total_score = 0
    print(f"  8维质量明细:")
    for dim in expected_dims:
        assert dim in breakdown, f"缺少维度 {dim}"
        info = breakdown[dim]
        assert "score" in info, f"维度 {dim} 缺少 score"
        assert "max_score" in info, f"维度 {dim} 缺少 max_score"
        score = info["score"]
        max_score = info["max_score"]
        total_score += score
        bar = "█" * int(score / max_score * 20)
        print(f"    {dim:20s}: {score:5.1f}/{max_score:3.0f}  {bar}")

    # 总分应等于各维度之和（允许0.1分误差）
    assert abs(total_score - report.quality_score) < 0.2, f"总分{report.quality_score}与维度和{total_score}不符"

    print(f"\n  总分: {total_score:.1f} / 100")
    print(f"  报告质量分: {report.quality_score}")
    print(f"  一致性: {'✅' if abs(total_score - report.quality_score) < 0.2 else '❌'}")

    # 一致性校验检查
    consistency = report.extra.get("consistency_check", {})
    assert "consistent" in consistency, "缺少 consistent 字段"
    assert "consistency_score" in consistency, "缺少 consistency_score 字段"
    assert "total_checked" in consistency, "缺少 total_checked 字段"
    print(f"\n  跨章节一致性:")
    print(f"    一致: {'是' if consistency['consistent'] else '否'}")
    print(f"    评分: {consistency['consistency_score']}")
    print(f"    检查数: {consistency['total_checked']}")

    return True


def test_llm_parallel():
    """5. LLM 并发模式测试（如果配置了API Key）"""
    if not settings.LLM_API_KEY:
        print("  ⏭️  跳过：未配置 LLM_API_KEY")
        test_results.append(("LLM并发模式", "SKIP", "未配置API Key"))
        return True

    pr, mr, ar = load_test_data()

    progress_log = []
    def on_progress(sub_stage, sub_progress, message):
        progress_log.append((sub_stage, sub_progress, message))

    t0 = time.perf_counter()
    gen = ReportGenerator(use_llm=True, progress_callback=on_progress)
    report = gen.generate(mr, ar, pr.statements, 'standard', '测试公司', '2025年度')
    elapsed = time.perf_counter() - t0

    assert report is not None, "报告生成失败"
    assert len(report.chapters) == 10, f"章节数应为10，实际{len(report.chapters)}"

    perf = report.extra.get("perf", {})
    print(f"  总耗时: {elapsed:.3f}s")
    print(f"  LLM模式: {perf.get('llm_mode')}")
    print(f"  任务数: {perf.get('total_tasks', '?')}")
    print(f"  并发数: {perf.get('max_workers', '?')}")
    print(f"  加速比: {perf.get('speedup_ratio', '?')}x")
    print(f"  成功: {perf.get('success_count', '?')}, 降级: {perf.get('fallback_count', '?')}, 失败: {perf.get('failed_count', '?')}")

    task_times = perf.get("task_times", {})
    if task_times:
        print(f"  各任务耗时:")
        for label, cost in task_times.items():
            print(f"    {label}: {cost}s")

    # 检查 LLM 阶段的细粒度进度
    llm_progresses = [p for s, p, _ in progress_log if s == "llm"]
    if llm_progresses:
        print(f"\n  LLM阶段进度节点数: {len(llm_progresses)}")
        print(f"  LLM阶段进度范围: {min(llm_progresses)}% - {max(llm_progresses)}%")

    print(f"  总字数: {report.total_words}")
    print(f"  质量分: {report.quality_score}")

    return report


def main():
    print("\n" + "=" * 70)
    print("  🚀 P1 阶段全面测试")
    print("=" * 70)
    print(f"\n  测试文件: {os.path.basename(test_file)}")
    print(f"  LLM 启用: {settings.LLM_ENABLED}")
    print(f"  LLM API Key: {'已配置' if settings.LLM_API_KEY else '未配置'}")
    print(f"  LLM 并发: {settings.PERF_LLM_PARALLEL}")
    print(f"  最大并发: {settings.PERF_LLM_MAX_WORKERS}")

    # 1. 模板模式
    test("模板模式生成", test_template_mode)

    # 2. 进度回调
    test("进度回调功能", test_progress_callback)

    # 3. 线程安全
    test("线程安全机制", test_thread_safety)

    # 4. 质量评分
    test("质量评分体系", test_quality_scoring)

    # 5. LLM并发模式（可选）
    test("LLM并发模式", test_llm_parallel)

    # 汇总
    print("\n" + "=" * 70)
    print("  📊 测试结果汇总")
    print("=" * 70)
    passed = sum(1 for _, status, _ in test_results if status == "PASS")
    failed = sum(1 for _, status, _ in test_results if status == "FAIL")
    errors = sum(1 for _, status, _ in test_results if status == "ERROR")
    skipped = sum(1 for _, status, _ in test_results if status == "SKIP")

    for name, status, msg in test_results:
        icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "💥", "SKIP": "⏭️"}.get(status, "❓")
        print(f"  {icon} {name}: {status}")
        if msg and status != "PASS":
            print(f"     {msg}")

    print(f"\n  总计: {len(test_results)} 个测试")
    print(f"  ✅ 通过: {passed}")
    print(f"  ❌ 失败: {failed}")
    print(f"  💥 错误: {errors}")
    print(f"  ⏭️  跳过: {skipped}")

    if failed == 0 and errors == 0:
        print("\n  🎉 所有测试通过！")
    else:
        print(f"\n  ⚠️  有 {failed + errors} 个测试失败/错误")
        sys.exit(1)


if __name__ == '__main__':
    main()
