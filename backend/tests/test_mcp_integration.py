"""
验证 MCP Server 能读取到分析引擎写入的数据
"""
import sys
import os

# 添加路径
backend_dir = os.path.join(os.path.dirname(__file__), '..')
mcp_dir = os.path.join(backend_dir, '..', 'mcp-server')
sys.path.insert(0, os.path.abspath(mcp_dir))
sys.path.insert(0, os.path.abspath(backend_dir))

from db import (
    get_metrics_by_task,
    get_audit_results_by_task,
    get_report_by_task,
    get_conflicts_by_task,
    get_db_path,
)
import sqlite3


def main():
    db_path = get_db_path()
    print(f'数据库路径: {db_path}')
    print(f'数据库存在: {os.path.exists(db_path)}')

    # 使用分析服务创建测试数据
    from app.database import SessionLocal, Base, engine
    from app.models import UploadTask
    from app.services.analysis_service import AnalysisService

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 创建测试任务
        task = UploadTask(
            task_no='MCP_TEST_001',
            task_name='MCP集成测试任务',
            company_name='MCP测试公司',
            report_period='2025年度',
            task_status='pending',
            progress_percent=0,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        task_id = task.id
        print(f'创建测试任务: task_id={task_id}')

        # 运行分析
        test_file = os.path.join(os.path.dirname(__file__), 'test_financial_data.xlsx')
        service = AnalysisService(db=db)
        result = service.start_analysis(task_id, test_file)
        print(f'分析完成: {result["success"]}')

        db.commit()
    finally:
        db.close()

    # 通过 MCP 的 db 函数读取数据
    print()
    print('=' * 60)
    print('MCP Server 数据读取验证')
    print('=' * 60)

    # 1. 指标
    metrics = get_metrics_by_task(task_id)
    print(f'\n财务指标: {len(metrics)} 项')
    for m in metrics[:5]:
        print(f'  - {m["metric_name"]}: {m["display_value"]} [{m["health_status"]}]')
        # 验证关键字段
        assert 'metric_code' in m
        assert 'metric_name' in m
        assert 'metric_value' in m
        assert 'health_status' in m
        assert 'formula_desc' in m

    # 2. 勾稽校验
    audits = get_audit_results_by_task(task_id)
    print(f'\n勾稽校验: {len(audits)} 项')
    for a in audits[:3]:
        print(f'  - {a["check_code"]} {a["check_name"]}: {a["status"]}')
        assert 'rule_code' in a
        assert 'check_status' in a
        assert 'analysis_conclusion' in a

    # 3. 报告
    report = get_report_by_task(task_id)
    print(f'\n报告: {report["report_title"] if report else "无"}')
    if report:
        assert 'report_no' in report
        assert 'total_words' in report
        assert 'generation_status' in report

    # 4. 冲突
    conflicts = get_conflicts_by_task(task_id)
    print(f'\n冲突项: {len(conflicts)} 项')
    for c in conflicts[:2]:
        print(f'  - {c["subject_name"]}: {c["severity"]}')

    print()
    print('MCP Server 数据读取验证全部通过！')

    # 清理
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f'DELETE FROM financial_items WHERE task_id = {task_id}')
    cursor.execute(f'DELETE FROM statements WHERE task_id = {task_id}')
    cursor.execute(f'DELETE FROM metrics_results WHERE task_id = {task_id}')
    cursor.execute(f'DELETE FROM audit_results WHERE task_id = {task_id}')
    cursor.execute(f'DELETE FROM conflict_items WHERE task_id = {task_id}')
    cursor.execute(f'DELETE FROM reports WHERE task_id = {task_id}')
    cursor.execute(f'DELETE FROM upload_tasks WHERE id = {task_id}')
    conn.commit()
    conn.close()
    print('测试数据已清理')


if __name__ == '__main__':
    main()
