"""
端到端测试脚本：验证 MCP Server 全流程（解析→计算→校验→生成报告）

直接调用 server.py 中的工具函数，不经过 MCP 协议层。
用于本地验证所有阶段功能正常。
"""

import os
import sys
import traceback

# 将 mcp-server 根目录加入 path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

# 先运行数据库迁移
import migrate_add_content
print("=" * 60)
print("步骤0: 运行数据库迁移")
print("=" * 60)
migrate_success = migrate_add_content.migrate()
if not migrate_success:
    print("数据库迁移失败！")
    sys.exit(1)
print()

# 导入工具函数
from server import (
    parse_statement,
    calculate_metrics,
    check_articulation,
    generate_report,
    get_task_progress,
    get_financial_metrics,
    get_conflict_list,
    get_report_preview,
)


def check_result(name: str, result: dict, expected_code: int = 0) -> bool:
    """检查结果是否成功"""
    success = result.get("code") == expected_code
    status = "✓ PASS" if success else "✗ FAIL"
    print(f"{status}: {name}")
    if not success:
        print(f"  错误: code={result.get('code')}, message={result.get('message')}")
    return success


def main():
    test_excel = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "test_data",
        "test_financial_statement.xlsx"
    )

    if not os.path.exists(test_excel):
        print(f"错误：测试文件不存在: {test_excel}")
        print("请先运行 test_data/generate_test_data.py 生成测试文件")
        sys.exit(1)

    all_passed = True
    task_id = None

    print("=" * 60)
    print("阶段2-4端到端测试开始")
    print("=" * 60)
    print(f"测试文件: {test_excel}")
    print()

    # ---- 步骤1: 解析财务报表 ----
    print("-" * 60)
    print("步骤1: parse_statement - 解析财务报表")
    print("-" * 60)
    result = parse_statement(test_excel, "all")
    if not check_result("parse_statement", result):
        all_passed = False
        print("解析失败，终止测试")
        sys.exit(1)

    data = result.get("data", {})
    task_id = data.get("task_id")
    print(f"  task_id: {task_id}")
    print(f"  data_source: {data.get('data_source')}")
    print(f"  statements_count: {data.get('statements_count')}")
    print(f"  items_count: {data.get('items_count')}")
    print(f"  parse_confidence: {data.get('parse_confidence')}%")
    assert data.get("data_source") == "real_parse", "data_source 应该是 real_parse"
    assert data.get("statements_count", 0) >= 2, "应该至少识别到2张报表"
    print()

    # ---- 步骤2: 计算财务指标 ----
    print("-" * 60)
    print("步骤2: calculate_metrics - 计算财务指标")
    print("-" * 60)
    result = calculate_metrics(task_id)
    if not check_result("calculate_metrics", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  total_metrics: {data.get('total_metrics')}")
        print(f"  data_source: {data.get('data_source')}")
        print(f"  composite_score: {data.get('composite_score')}")
        print(f"  composite_grade: {data.get('composite_grade_label')}")
        assert data.get("data_source") == "real_calculated", "data_source 应该是 real_calculated"
        assert data.get("total_metrics", 0) >= 20, f"应该计算至少20个指标，实际{data.get('total_metrics')}"
    print()

    # ---- 步骤3: 勾稽校验 ----
    print("-" * 60)
    print("步骤3: check_articulation - 勾稽关系校验")
    print("-" * 60)
    result = check_articulation(task_id)
    if not check_result("check_articulation", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  total_checked: {data.get('total_checked')}")
        print(f"  passed_count: {data.get('passed_count')}")
        print(f"  warning_count: {data.get('warning_count')}")
        print(f"  failed_count: {data.get('failed_count')}")
        print(f"  pass_rate: {data.get('pass_rate')}%")
        print(f"  data_source: {data.get('data_source')}")
        assert data.get("data_source") == "real_checked", "data_source 应该是 real_checked"
        assert data.get("total_checked", 0) >= 5, f"应该至少校验5项，实际{data.get('total_checked')}"
    print()

    # ---- 步骤4: 查看进度（75%） ----
    print("-" * 60)
    print("步骤4: get_task_progress - 查看进度（校验后）")
    print("-" * 60)
    result = get_task_progress(task_id)
    if not check_result("get_task_progress (75%)", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  progress_percent: {data.get('progress_percent')}%")
        print(f"  current_stage: {data.get('current_stage_name')}")
        print(f"  metrics_calculated: {data.get('result_summary', {}).get('metrics_calculated')}")
        print(f"  conflicts_found: {data.get('result_summary', {}).get('conflicts_found')}")
        print(f"  report_generated: {data.get('result_summary', {}).get('report_generated')}")
        assert data.get("progress_percent", 0) >= 70, "进度应该>=70%"
        assert data.get("result_summary", {}).get("metrics_calculated", 0) > 0, "应该有计算好的指标"
    print()

    # ---- 步骤5: 生成报告 ----
    print("-" * 60)
    print("步骤5: generate_report - 生成财务分析报告")
    print("-" * 60)
    result = generate_report(task_id, "standard")
    if not check_result("generate_report", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  report_no: {data.get('report_no')}")
        print(f"  report_title: {data.get('report_title')}")
        print(f"  total_words: {data.get('total_words')}")
        print(f"  quality_score: {data.get('quality_score')}")
        print(f"  chapters_count: {len(data.get('chapters', []))}")
        print(f"  content_length: {len(data.get('content', ''))} 字符")
        print(f"  data_source: {data.get('data_source')}")
        assert data.get("data_source") == "real_generated", "data_source 应该是 real_generated"
        assert len(data.get("content", "")) > 100, "报告内容应该超过100字符"
        assert len(data.get("chapters", [])) > 0, "应该有章节数据"
        # 打印报告前500字符预览
        content_preview = data.get("content", "")[:500]
        print(f"\n  报告预览（前500字符）:")
        for line in content_preview.split("\n")[:15]:
            print(f"    {line}")
    print()

    # ---- 步骤6: 查看进度（100%） ----
    print("-" * 60)
    print("步骤6: get_task_progress - 查看进度（报告生成后）")
    print("-" * 60)
    result = get_task_progress(task_id)
    if not check_result("get_task_progress (100%)", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  progress_percent: {data.get('progress_percent')}%")
        print(f"  current_stage: {data.get('current_stage_name')}")
        print(f"  metrics_calculated: {data.get('result_summary', {}).get('metrics_calculated')}")
        print(f"  conflicts_found: {data.get('result_summary', {}).get('conflicts_found')}")
        print(f"  audits_passed: {data.get('result_summary', {}).get('audits_passed')}")
        print(f"  report_generated: {data.get('result_summary', {}).get('report_generated')}")
        assert data.get("progress_percent", 0) >= 99, "进度应该是100%"
        assert data.get("result_summary", {}).get("report_generated") == True, "报告应该已生成"
    print()

    # ---- 步骤7: 二次调用 generate_report（幂等性测试） ----
    print("-" * 60)
    print("步骤7: generate_report - 二次调用（验证从数据库读取）")
    print("-" * 60)
    result = generate_report(task_id, "standard")
    if not check_result("generate_report (idempotent)", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  data_source: {data.get('data_source')}")
        print(f"  content_length: {len(data.get('content', ''))} 字符")
        print(f"  chapters_count: {len(data.get('chapters', []))}")
        assert data.get("data_source") == "database", "二次调用 data_source 应该是 database"
        assert len(data.get("content", "")) > 100, "从DB读取的报告内容也应该完整"
    print()

    # ---- 步骤8: get_financial_metrics ----
    print("-" * 60)
    print("步骤8: get_financial_metrics - 查询财务指标详情")
    print("-" * 60)
    result = get_financial_metrics(task_id)
    if not check_result("get_financial_metrics", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  total_count: {data.get('total_count')}")
        print(f"  category_count: {data.get('category_count')}")
        assert data.get("total_count", 0) > 0, "应该有指标数据"
    print()

    # ---- 步骤9: get_conflict_list ----
    print("-" * 60)
    print("步骤9: get_conflict_list - 获取勾稽冲突列表")
    print("-" * 60)
    result = get_conflict_list(task_id)
    if not check_result("get_conflict_list", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  total_count: {data.get('total_count')}")
        print(f"  high_count: {data.get('high_count')}")
        print(f"  medium_count: {data.get('medium_count')}")
        print(f"  low_count: {data.get('low_count')}")
    print()

    # ---- 步骤10: get_report_preview ----
    print("-" * 60)
    print("步骤10: get_report_preview - 获取报告预览")
    print("-" * 60)
    result = get_report_preview(task_id)
    if not check_result("get_report_preview", result):
        all_passed = False
    else:
        data = result.get("data", {})
        print(f"  report_exists: {data.get('report_exists', True)}")
        print(f"  chapter_count: {data.get('chapter_count')}")
        print(f"  data_source: {data.get('data_source')}")
        print(f"  chapters:")
        for ch in data.get("chapters", [])[:5]:
            print(f"    - {ch.get('chapter_no')}. {ch.get('chapter_title')}: {ch.get('summary', '')[:50]}")
        assert data.get("data_source") == "real_report", "应该使用真实报告章节"
        assert data.get("chapter_count", 0) > 0, "应该有章节"
    print()

    # ---- 总结 ----
    print("=" * 60)
    print("测试总结")
    print("=" * 60)
    if all_passed:
        print("✓ 所有测试通过！阶段2-4全流程验证成功。")
        print(f"  task_id = {task_id}")
        print()
        print("下一步:")
        print("  1. 启动 MCP Server: python mcp-server/server.py --transport streamable-http --port 8000")
        print("  2. 启动 cpolar 暴露公网地址")
        print("  3. 在扣子更新插件URL并测试")
    else:
        print("✗ 部分测试失败，请检查错误信息。")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n✗ 测试执行异常: {e}")
        traceback.print_exc()
        sys.exit(1)
