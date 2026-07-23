"""
测试分析服务的数据库写入功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.database import SessionLocal, Base, engine
from app.models import (
    UploadTask, Statement, FinancialItem,
    MetricsResult, AuditResult, ConflictItem, Report,
)
from app.services.analysis_service import AnalysisService


def main():
    # 确保表存在
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # 创建一个测试任务
        task = UploadTask(
            task_no='TEST_DB_001',
            task_name='数据库写入测试',
            company_name='测试公司',
            report_period='2025年度',
            task_status='pending',
            progress_percent=0,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        print(f'创建测试任务: task_id={task.id}')

        # 启动分析
        test_file = os.path.join(os.path.dirname(__file__), 'test_financial_data.xlsx')
        service = AnalysisService(db=db)
        result = service.start_analysis(task.id, test_file)

        print()
        print('=' * 60)
        print('数据库写入测试')
        print('=' * 60)
        print('成功:', result['success'])
        print('阶段结果:')
        for stage, info in result.get('stage_results', {}).items():
            status = '成功' if info.get('success') else '失败'
            print(f'  - {stage}: {status}')

        # 验证数据库中的数据
        metrics_count = db.query(MetricsResult).filter(MetricsResult.task_id == task.id).count()
        audits_count = db.query(AuditResult).filter(AuditResult.task_id == task.id).count()
        conflicts_count = db.query(ConflictItem).filter(ConflictItem.task_id == task.id).count()
        reports_count = db.query(Report).filter(Report.task_id == task.id).count()
        stmts_count = db.query(Statement).filter(Statement.task_id == task.id).count()
        items_count = db.query(FinancialItem).filter(FinancialItem.task_id == task.id).count()

        print()
        print('数据库记录数:')
        print(f'  - 报表 (statements): {stmts_count}')
        print(f'  - 财务科目 (financial_items): {items_count}')
        print(f'  - 财务指标 (metrics_results): {metrics_count}')
        print(f'  - 勾稽校验 (audit_results): {audits_count}')
        print(f'  - 冲突项 (conflict_items): {conflicts_count}')
        print(f'  - 报告 (reports): {reports_count}')

        # 验证任务状态
        task = db.query(UploadTask).filter(UploadTask.id == task.id).first()
        print(f'任务状态: {task.task_status}')
        print(f'任务进度: {task.progress_percent}%')
        print(f'当前阶段: {task.current_stage}')

        # 验证数据完整性
        assert stmts_count == 3, f'应写入3张报表，实际{stmts_count}张'
        assert items_count > 0, '未写入财务科目'
        assert metrics_count == 32, f'应写入32个指标，实际{metrics_count}个'
        assert audits_count == 8, f'应写入8项校验，实际{audits_count}项'
        assert reports_count == 1, f'应写入1份报告，实际{reports_count}份'
        assert task.task_status == 'completed', f'任务状态应为completed，实际为{task.task_status}'
        assert task.progress_percent == 100, f'进度应为100%，实际为{task.progress_percent}%'

        # 抽查一条指标数据
        sample_metric = db.query(MetricsResult).filter(
            MetricsResult.task_id == task.id,
            MetricsResult.metric_code == 'ROE',
        ).first()
        if sample_metric:
            print()
            print('抽查指标 (ROE):')
            print(f'  名称: {sample_metric.metric_name}')
            print(f'  分类: {sample_metric.metric_category}')
            print(f'  数值: {sample_metric.metric_value}')
            print(f'  单位: {sample_metric.metric_unit}')
            print(f'  评价: {sample_metric.evaluation_level}')
            print(f'  公式: {sample_metric.formula_desc}')

        # 抽查一条校验数据
        sample_audit = db.query(AuditResult).filter(
            AuditResult.task_id == task.id,
            AuditResult.rule_code == 'G02',
        ).first()
        if sample_audit:
            print()
            print('抽查校验 (G02):')
            print(f'  名称: {sample_audit.rule_name}')
            print(f'  状态: {sample_audit.check_status}')
            print(f'  严重程度: {sample_audit.severity_level}')
            print(f'  结论: {sample_audit.analysis_conclusion[:50]}...')

        # 抽查报告数据
        sample_report = db.query(Report).filter(Report.task_id == task.id).first()
        if sample_report:
            print()
            print('抽查报告:')
            print(f'  编号: {sample_report.report_no}')
            print(f'  标题: {sample_report.report_title}')
            print(f'  字数: {sample_report.total_words}')
            print(f'  引用数: {sample_report.total_citations}')
            print(f'  质量分: {sample_report.quality_score}')

        print()
        print('所有数据库写入测试通过！')

    finally:
        # 清理测试数据
        db.query(FinancialItem).filter(FinancialItem.task_id == task.id).delete()
        db.query(Statement).filter(Statement.task_id == task.id).delete()
        db.query(MetricsResult).filter(MetricsResult.task_id == task.id).delete()
        db.query(AuditResult).filter(AuditResult.task_id == task.id).delete()
        db.query(ConflictItem).filter(ConflictItem.task_id == task.id).delete()
        db.query(Report).filter(Report.task_id == task.id).delete()
        db.query(UploadTask).filter(UploadTask.id == task.id).delete()
        db.commit()
        print('测试数据已清理')

        db.close()


if __name__ == '__main__':
    main()
