"""
生成高风险数据完整报告并保存为可查看的文件
输出：JSON（完整数据） + Markdown（易读格式）
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator


def generate_markdown(report) -> str:
    """将报告转换为 Markdown 格式"""
    lines = []
    lines.append("# {}".format(report.report_title))
    lines.append("")
    lines.append("> 报告编号：{}".format(report.report_no))
    lines.append("> 生成时间：{}".format(report.generation_time))
    lines.append("> 总字数：{}".format(report.total_words))
    lines.append("> 质量评分：{} / 100".format(report.quality_score))
    lines.append("")

    # 报告摘要
    lines.append("## 报告摘要")
    lines.append("")
    lines.append(report.summary or "（暂无摘要）")
    lines.append("")

    # 质量评分明细
    extra = report.extra or {}
    breakdown = extra.get('quality_breakdown', {})
    if breakdown:
        lines.append("## 质量评分明细")
        lines.append("")
        lines.append("| 维度 | 得分 | 满分 |")
        lines.append("|------|------|------|")
        for key, val in breakdown.items():
            lines.append("| {} | {} | {} |".format(
                key, val.get('score', 0), val.get('max_score', 0)
            ))
        lines.append("")

    # 各章节
    for ch in report.chapters:
        lines.append("## 第{}章 {}".format(ch.chapter_no, ch.chapter_title))
        lines.append("")
        if ch.summary:
            lines.append("**本章小结**：{}".format(ch.summary))
            lines.append("")

        for sec in ch.sections:
            lines.append("### {}. {} {}".format(sec.section_no, sec.section_title,
                "（{}条引用）".format(len(sec.citations)) if sec.citations else ""))
            lines.append("")
            lines.append(sec.content)
            lines.append("")

            if sec.citations:
                lines.append("**引用来源：**")
                lines.append("")
                for i, cit in enumerate(sec.citations, 1):
                    desc = cit.get('description', '') if isinstance(cit, dict) else getattr(cit, 'description', str(cit))
                    lines.append("{}. {}".format(i, desc))
                lines.append("")

    return "\n".join(lines)


def main():
    test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'output')
    os.makedirs(output_dir, exist_ok=True)

    print("=" * 70)
    print("  高风险测试数据 - 生成完整报告")
    print("=" * 70)

    # 1. 解析报表
    print("\n[1/4] 解析财务报表...")
    parser = FinanceParser()
    parse_result = parser.parse_file(test_file)
    print("  ✓ {} 张报表，共 {} 个科目".format(
        len(parse_result.statements),
        sum(len(s.items) for s in parse_result.statements)
    ))

    # 2. 计算指标
    print("\n[2/4] 计算财务指标...")
    calculator = FinanceCalculator()
    metrics_result = calculator.calculate(parse_result.statements)
    print("  ✓ 总分 {:.1f} / {}".format(
        metrics_result.composite_score,
        metrics_result.composite_grade
    ))

    # 3. 勾稽校验
    print("\n[3/4] 勾稽关系校验...")
    checker = ArticulationChecker()
    articulation_result = checker.check(parse_result.statements)
    print("  ✓ 通过率 {:.1f}%".format(articulation_result.pass_rate))

    # 4. 生成报告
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
    print("  ✓ 报告生成成功!")
    print("    章节: {} 章".format(len(report.chapters)))
    print("    字数: {}".format(report.total_words))
    print("    引用: {} 条".format(report.total_citations))
    print("    质量分: {}".format(report.quality_score))

    # 保存 JSON
    json_path = os.path.join(output_dir, '高风险测试报告_完整数据.json')
    report_dict = {
        "report_no": report.report_no,
        "report_title": report.report_title,
        "quality_score": report.quality_score,
        "total_words": report.total_words,
        "total_citations": report.total_citations,
        "is_llm_polished": report.is_llm_polished,
        "generation_time": report.generation_time,
        "summary": report.summary,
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
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(report_dict, f, ensure_ascii=False, indent=2, default=str)
    print("\n  💾 JSON 报告已保存: {}".format(json_path))

    # 保存 Markdown
    md_path = os.path.join(output_dir, '高风险测试报告_阅读版.md')
    md_content = generate_markdown(report)
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print("  💾 Markdown 阅读版: {}".format(md_path))

    print("\n" + "=" * 70)
    print("  ✅ 报告生成完成!")
    print("=" * 70)
    print("\n  文件路径:")
    print("  📄 JSON 完整数据: {}".format(os.path.abspath(json_path)))
    print("  📝 Markdown 阅读版: {}".format(os.path.abspath(md_path)))


if __name__ == '__main__':
    main()
