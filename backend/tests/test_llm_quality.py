"""
验证 LLM 质量保障功能（幻觉检测 + 引用标注 + 数据溯源）
用模拟的 LLM 输出（含故意编造的错误）来验证质量保障机制
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.report_generator import ReportGenerator


def main():
    test_file = os.path.join(os.path.dirname(__file__), '..', '..', '高风险测试数据_华盛科技.xlsx')

    print("=" * 70)
    print("  LLM 质量保障功能验证 - 幻觉检测与引用标注")
    print("  (用模拟LLM输出测试，含故意编造的错误)")
    print("=" * 70)

    # 1. 解析报表 + 计算指标
    print("\n[1/3] 准备数据...")
    parser = FinanceParser()
    parse_result = parser.parse_file(test_file)
    calculator = FinanceCalculator()
    metrics_result = calculator.calculate(parse_result.statements)

    gen = ReportGenerator(use_llm=False)

    # 取偿债能力指标做测试
    solvency_metrics = [m for m in metrics_result.metrics if m.metric_category == '偿债能力']
    fact_base = gen._build_metric_fact_base(solvency_metrics)

    print("  ✓ 事实基准库构建完成，包含 {} 个指标".format(len(fact_base.get('metrics_by_name', {}))))

    # 打印真实数据供参考
    print("\n  真实数据参考:")
    for m in solvency_metrics:
        if m.metric_value is not None:
            yoy_str = "同比{:+.1f}%".format(m.yoy_change) if m.yoy_change is not None else "无同比"
            print("    - {}: {}{} ({}, {})".format(
                m.metric_name, m.metric_value, m.metric_unit or '', m.health_status, yoy_str
            ))

    # 2. 模拟 LLM 输出（含多种错误）
    print("\n[2/3] 模拟 LLM 输出（含故意编造的错误）...")
    llm_output = """
### 偿债能力分析

总体来看，公司偿债能力表现优秀，流动比率[流动比率]为2.5倍，处于行业较高水平。速动比率[速动比率]达到1.8倍，短期偿债能力很强。

具体来看，资产负债率[资产负债率]仅为30%，远低于行业平均的60%，说明公司财务结构非常健康。现金比率[现金比率]为0.85倍，资金流动性良好。

然而，利息保障倍数[利息保障倍数]为5.2倍，虽然不算特别高，但也完全能够覆盖利息支出，不存在偿债风险。

总的来说，公司偿债能力在行业中排名第一，绝对是最安全的企业之一，建议投资者大胆买入。
"""

    print("  LLM 原文已准备（包含: 数值编造、趋势错误、绝对化表述、无据断言等）")

    # 3. 运行质量保障流程
    print("\n[3/3] 运行质量保障流程...")

    # 3.1 引用标注后处理
    print("\n  3.1 引用标注处理:")
    citation_result = gen._process_citation_markers(llm_output, fact_base)
    print("    ✓ 处理后文本长度: {}".format(len(citation_result['processed_text'])))
    print("    ✓ 识别引用数: {}".format(citation_result['citation_count']))

    # 3.2 数值事实校验（注意：按正确顺序是先校验，再做引用标注替换）
    print("\n  3.2 数值事实校验:")
    verify_result = gen._verify_llm_facts(llm_output, fact_base)
    print("    ✓ 提取数值断言: {}".format(verify_result['total_claims']))
    print("    ✓ 正确: {}".format(verify_result['correct_claims']))
    print("    ✓ 自动修正: {} 处".format(len([i for i in verify_result.get('issues', []) if i.get('severity') in ['minor', 'major']])))
    print("    ✓ 严重错误: {} 处".format(len([i for i in verify_result.get('issues', []) if i.get('severity') == 'major'])))
    print("    ✓ 准确率: {:.1f}%".format(verify_result['accuracy']))

    # 打印修正前后的对比
    if verify_result.get('corrected_text') and verify_result['issues']:
        print("\n    自动修正效果 (以流动比率为例):")
        import re
        # 找修正后的文本中的流动比率相关内容
        corrected = verify_result['corrected_text']
        # 提取流动比率那一句
        for line in corrected.split('\n'):
            if '流动比率' in line and '倍' in line:
                print("      修正后: {}".format(line.strip()[:80]))
                break

    if verify_result['issues']:
        print("\n    发现的问题:")
        for issue in verify_result['issues'][:6]:
            print("      • [{}] {}: 原文={}, 正确值={}, 误差={}%".format(
                issue.get('severity', ''),
                issue.get('metric', ''),
                issue.get('stated', ''),
                issue.get('expected', ''),
                issue.get('error_pct', ''),
            ))

    # 3.3 幻觉检测
    print("\n  3.3 幻觉综合检测:")
    hallucination_result = gen._detect_hallucination(
        llm_output, fact_base, "偿债能力"
    )
    print("    ✓ 是否存在幻觉: {}".format(hallucination_result['has_hallucination']))
    print("    ✓ 整体置信度: {:.1f}".format(hallucination_result['confidence_score']))
    print("    ✓ 问题总数: {}".format(len(hallucination_result['issues'])))

    dims = hallucination_result.get('dims', {})
    print("\n    各维度得分:")
    print("      - 事实准确率: {:.1f}/100".format(dims.get('fact_accuracy', 0)))
    print("      - 指标覆盖率: {:.1f}/100".format(dims.get('metric_coverage', 0)))
    print("      - 证据比例: {:.1f}/100".format(dims.get('evidence_ratio', 0)))

    if hallucination_result['issues']:
        print("\n    幻觉问题明细:")
        for issue in hallucination_result['issues'][:8]:
            issue_type = issue.get('type', '')
            desc = issue.get('description', '')[:60]
            print("      • [{}] {}".format(issue_type, desc))

    # 3.4 引用溯源数据完整性验证
    print("\n  3.4 数据溯源结构验证:")
    if citation_result['citations']:
        first_cit = citation_result['citations'][0]
        print("    ✓ 第一条引用: {}".format(first_cit.get('metric_name', '')))
        print("    ✓ source_types 数量: {}".format(len(first_cit.get('source_types', {}))))
        print("    ✓ source_types 类型: {}".format(list(first_cit.get('source_types', {}).keys())))
        print("    ✓ source_chain 长度: {}".format(len(first_cit.get('source_chain', []))))
        print("    ✓ 置信度: {}".format(first_cit.get('confidence_score', 0)))
        print("    ✓ verification_status: {}".format(first_cit.get('verification_status', '')))
        print("    ✓ target_display: {}".format(first_cit.get('target_display', '')))

        # 打印溯源链路
        print("\n    溯源链路:")
        for node in first_cit.get('source_chain', []):
            val = node.get('source_value', '')
            stmt = node.get('statement_name', '')
            print("      → {} ({}: {})".format(node.get('description', ''), stmt, val))

    # 总结
    print("\n" + "=" * 70)
    print("  ✅ 验证完成！")
    print("=" * 70)
    print("\n  核心发现:")
    print("  1. 引用标注: 成功识别并标注 {} 个数据点".format(citation_result['citation_count']))
    print("  2. 事实校验: 准确率 {:.1f}%，自动修正 {} 处".format(
        verify_result['accuracy'],
        len([i for i in verify_result.get('issues', []) if i.get('severity') in ['minor', 'major']])
    ))
    print("  3. 幻觉检测: 置信度 {:.1f}/100，{} 幻觉".format(
        hallucination_result['confidence_score'],
        "检测到" if hallucination_result['has_hallucination'] else "未检测到"
    ))
    print("  4. 数据溯源: 完整 source_types + source_chain + 置信度")


if __name__ == '__main__':
    main()
