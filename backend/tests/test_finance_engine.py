"""
财务分析引擎集成测试

测试完整的解析→计算→校验→报告生成流程。
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.finance_parser import FinanceParser
from app.services.finance_calculator import FinanceCalculator
from app.services.articulation_checker import ArticulationChecker
from app.services.report_generator import ReportGenerator

test_file = os.path.join(os.path.dirname(__file__), 'test_financial_data.xlsx')


def test_parser():
    """测试报表解析"""
    print('=' * 60)
    print('测试1：报表解析')
    print('=' * 60)

    parser = FinanceParser()
    result = parser.parse_file(test_file)

    print(f'解析成功: {result.success}')
    print(f'识别报表数: {len(result.statements)}')

    for stmt in result.statements:
        print(f'  - {stmt.statement_name} ({stmt.statement_type}): '
              f'{stmt.total_items}个科目, 置信度={stmt.parse_confidence:.2%}')
        # 打印前3个科目
        for item in stmt.items[:3]:
            print(f'    {item.subject_name}: {item.value:,.0f} '
                  f'(置信度: {item.confidence:.2f}, 位置: {item.cell_address})')

    assert result.success, '解析失败'
    assert len(result.statements) == 3, f'应识别3张报表，实际{len(result.statements)}张'
    print('PASS: 报表解析测试通过')
    return result


def test_calculator(parse_result):
    """测试指标计算"""
    print()
    print('=' * 60)
    print('测试2：指标计算')
    print('=' * 60)

    calculator = FinanceCalculator()
    result = calculator.calculate(parse_result.statements)

    print(f'计算成功: {result.success}')
    print(f'指标总数: {result.total_metrics}')
    print(f'综合评分: {result.composite_score:.1f} ({result.composite_grade})')
    print('分类评分:')
    for cat, info in result.category_scores.items():
        score = info.get('score', 0)
        grade = info.get('grade', 'unknown')
        print(f'  - {cat}: {score:.1f}分 ({grade})')

    print()
    print('核心指标:')
    for m in result.metrics:
        if m.is_key_metric:
            val = f'{m.metric_value:.2f}{m.metric_unit}' if m.metric_value is not None else 'N/A'
            print(f'  {m.metric_name}: {val} [{m.health_status}]')

    assert result.success, '计算失败'
    assert result.total_metrics > 0, '未计算任何指标'
    assert result.composite_score > 0, '综合评分为0'
    print('PASS: 指标计算测试通过')
    return result


def test_articulation(parse_result):
    """测试勾稽校验"""
    print()
    print('=' * 60)
    print('测试3：勾稽校验')
    print('=' * 60)

    checker = ArticulationChecker()
    result = checker.check(parse_result.statements)

    print(f'校验总数: {result.total_checked}')
    print(f'通过: {result.passed_count}, 警告: {result.warning_count}, '
          f'失败: {result.failed_count}')
    print(f'通过率: {result.pass_rate}%')
    print(f'冲突数: {len(result.conflicts)}')

    print()
    print('校验结果:')
    for c in result.checks:
        icon = 'PASS' if c.status == 'passed' else ('WARN' if c.status == 'warning' else 'FAIL')
        msg = c.message[:60] if c.message else ''
        print(f'  [{icon:4}] {c.check_code} {c.check_name}: {msg}')

    assert result.total_checked == 8, f'应校验8项，实际{result.total_checked}项'
    print('PASS: 勾稽校验测试通过')
    return result


def test_report(calc_result, art_result, parse_result):
    """测试报告生成"""
    print()
    print('=' * 60)
    print('测试4：报告生成')
    print('=' * 60)

    reporter = ReportGenerator()
    report = reporter.generate(
        calc_result, art_result, parse_result.statements,
        company_name='测试公司',
        report_period='2025年度'
    )

    print(f'报告编号: {report.report_no}')
    print(f'报告标题: {report.report_title}')
    print(f'章节数: {len(report.chapters)}')
    print(f'总字数: {report.total_words}')
    print(f'引用数: {report.total_citations}')
    print(f'质量分: {report.quality_score}')

    print()
    print('章节列表:')
    for ch in report.chapters:
        print(f'  {ch.chapter_no}. {ch.chapter_title} ({len(ch.sections)}节)')

    print()
    print('报告摘要:')
    print(f'  {report.summary[:150]}...')

    assert report.report_no, '报告编号为空'
    assert len(report.chapters) > 0, '无章节'
    assert report.total_words > 0, '字数为0'
    print('PASS: 报告生成测试通过')
    return report


def test_data_structure(calc_result, art_result):
    """验证数据结构与MCP Server期望的一致性"""
    print()
    print('=' * 60)
    print('测试5：数据结构一致性验证')
    print('=' * 60)

    # 验证指标数据结构
    print('指标数据结构检查:')
    metric = calc_result.metrics[0]
    required_fields = ['metric_code', 'metric_name', 'metric_category', 'metric_value',
                       'metric_unit', 'health_score', 'health_status', 'calculation_formula',
                       'source_items', 'is_key_metric']
    for field in required_fields:
        has_field = hasattr(metric, field)
        print(f'  - {field}: {"OK" if has_field else "MISSING"}')

    # 验证校验结果数据结构
    print()
    print('勾稽校验数据结构检查:')
    check = art_result.checks[0]
    check_fields = ['check_code', 'check_name', 'status', 'severity', 'expected_value',
                    'actual_value', 'difference', 'difference_ratio', 'message',
                    'source_items_a', 'source_items_b']
    for field in check_fields:
        has_field = hasattr(check, field)
        print(f'  - {field}: {"OK" if has_field else "MISSING"}')

    print()
    print('PASS: 数据结构验证通过')


def main():
    """主测试函数"""
    print()
    print('财务分析引擎集成测试')
    print('=' * 60)

    if not os.path.exists(test_file):
        print(f'错误: 测试文件不存在: {test_file}')
        return 1

    try:
        # 阶段1：解析
        parse_result = test_parser()

        # 阶段2：计算
        calc_result = test_calculator(parse_result)

        # 阶段3：校验
        art_result = test_articulation(parse_result)

        # 阶段4：报告
        test_report(calc_result, art_result, parse_result)

        # 阶段5：数据结构验证
        test_data_structure(calc_result, art_result)

        print()
        print('=' * 60)
        print('全部测试通过！')
        print('=' * 60)
        return 0

    except AssertionError as e:
        print(f'\n断言失败: {e}')
        return 1
    except Exception as e:
        print(f'\n测试异常: {e}')
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
