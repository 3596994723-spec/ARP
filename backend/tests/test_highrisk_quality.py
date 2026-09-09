"""
高风险测试数据 - 完整报告生成与质量保障验证
"""
import sys
import os
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator


def main():
    # 高风险测试数据
    test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

    print("=" * 70)
    print("  高风险测试数据 - 质量保障验证")
    print("  (华盛科技 - 财务恶化案例)")
    print("=" * 70)

    # 1. 解析报表
    print("\n[1/4] 解析财务报表...")
    parser = FinanceParser()
    parse_result = parser.parse_file(test_file)
    print(f"  ✓ 解析成功: {len(parse_result.statements)} 张报表")
    for s in parse_result.statements:
        print(f"    - {s.statement_name}: {len(s.items)} 个科目")

    # 2. 计算指标
    print("\n[2/4] 计算财务指标...")
    calculator = FinanceCalculator()
    metrics_result = calculator.calculate(parse_result.statements)
    print(f"  ✓ 计算完成: 总分 {metrics_result.composite_score:.1f} / {metrics_result.composite_grade}")
    success_count = len([m for m in metrics_result.metrics if m.metric_value is not None])
    print(f"    共 {metrics_result.total_metrics} 个指标，成功 {success_count} 个")

    # 统计各健康等级的指标数
    status_counts = {}
    for m in metrics_result.metrics:
        if m.metric_value is not None:
            s = m.health_status or 'unknown'
            status_counts[s] = status_counts.get(s, 0) + 1
    print(f"    健康分布: {status_counts}")

    # 3. 勾稽校验
    print("\n[3/4] 勾稽关系校验...")
    checker = ArticulationChecker()
    articulation_result = checker.check(parse_result.statements)
    print(f"  ✓ 校验完成: 通过率 {articulation_result.pass_rate}%")
    print(f"    共 {articulation_result.total_checked} 项，通过 {articulation_result.passed_count}，失败 {articulation_result.failed_count}")

    # 4. 生成报告（无LLM模式）
    print("\n[4/4] 生成报告 (无LLM模式)...")
    generator = ReportGenerator(use_llm=False)
    report = generator.generate(
        metrics_result=metrics_result,
        articulation_result=articulation_result,
        statements=parse_result.statements,
        report_type="standard",
        company_name="华盛科技(高风险)",
        report_period="2025年度",
    )
    print(f"  ✓ 报告生成成功!")
    print(f"    报告ID: {report.report_no}")
    print(f"    章节数: {len(report.chapters)}")
    print(f"    总字数: {report.total_words}")
    print(f"    引用数: {report.total_citations}")
    print(f"    质量分: {report.quality_score}")
    print(f"    综合评级: {metrics_result.composite_grade}")

    # 质量评分明细
    extra = report.extra or {}
    quality_breakdown = extra.get('quality_breakdown', {})
    if quality_breakdown:
        print(f"\n  📊 质量评分明细:")
        for key, val in quality_breakdown.items():
            score = val.get('score', 0)
            max_score = val.get('max_score', 0)
            print(f"    - {key}: {score}/{max_score}")

    # 一致性检查
    consistency = extra.get('consistency_check', {})
    if consistency:
        print(f"\n  🔗 跨章节一致性:")
        print(f"    - 一致: {consistency.get('consistent')}")
        print(f"    - 得分: {consistency.get('consistency_score')}%")
        print(f"    - 检查指标数: {consistency.get('metrics_checked', 0)}")
        print(f"    - 重复指标数: {consistency.get('total_checked', 0)}")
        if consistency.get('inconsistencies'):
            print(f"    - 问题数: {len(consistency['inconsistencies'])}")
            for inc in consistency['inconsistencies'][:3]:
                print(f"      • {inc.get('type')}: {inc.get('metric')}")

    # 章节概览
    print(f"\n  📑 章节概览:")
    for ch in report.chapters:
        section_count = len(ch.sections)
        ch_citations = sum(len(s.citations) for s in ch.sections)
        print(f"    第{ch.chapter_no}章 {ch.chapter_title}: {section_count}节, {ch_citations}条引用")

    # 抽样查看关键章节的引用（第4章偿债能力，高风险案例应该有警示）
    for ch in report.chapters:
        if ch.chapter_no == "4":
            print(f"\n  🔍 第4章 (偿债能力) 引用详情:")
            for sec in ch.sections:
                if sec.citations:
                    print(f"    节 {sec.section_no} {sec.section_title}:")
                    for cit in sec.citations[:2]:
                        desc = cit.get('description', cit.description if hasattr(cit, 'description') else str(cit)[:50])
                        print(f"      • {desc[:80]}")
                    if len(sec.citations) > 2:
                        print(f"      ... 共 {len(sec.citations)} 条")

    # 保存报告
    output_path = os.path.join(os.path.dirname(__file__), '..', '_highrisk_test_report.json')
    report_dict = {
        "report_no": report.report_no,
        "report_title": report.report_title,
        "quality_score": report.quality_score,
        "total_words": report.total_words,
        "total_citations": report.total_citations,
        "is_llm_polished": report.is_llm_polished,
        "extra": report.extra,
        "chapters": [
            {
                "chapter_no": ch.chapter_no,
                "chapter_title": ch.chapter_title,
                "summary": ch.summary,
                "sections": [
                    {
                        "section_no": s.section_no,
                        "section_title": s.section_title,
                        "content": s.content,
                        "metrics": s.metrics,
                        "citations": s.citations,
                    }
                    for s in ch.sections
                ],
            }
            for ch in report.chapters
        ],
    }
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report_dict, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n  💾 报告已保存到: {output_path}")

    print("\n" + "=" * 70)
    print("  ✅ 高风险数据验证完成!")
    print("=" * 70)


if __name__ == '__main__':
    main()
