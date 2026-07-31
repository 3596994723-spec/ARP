from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func, and_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import UploadTask, Report, MetricsResult, ConflictItem, AuditResult, User
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["工作台"])


@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取工作台统计数据：统计卡片、风险分布饼图、趋势折线图"""
    
    user_id = current_user.id
    
    # 统计总任务数
    total_tasks = db.query(UploadTask).filter(
        UploadTask.user_id == user_id,
        UploadTask.is_deleted == False
    ).count()
    
    # 已完成任务数
    completed_tasks = db.query(UploadTask).filter(
        UploadTask.user_id == user_id,
        UploadTask.is_deleted == False,
        UploadTask.task_status == 'completed'
    ).count()
    
    # 处理中任务数
    processing_tasks = db.query(UploadTask).filter(
        UploadTask.user_id == user_id,
        UploadTask.is_deleted == False,
        UploadTask.task_status.in_(['processing', 'parsing', 'analyzing'])
    ).count()
    
    # 报告总数
    total_reports = db.query(Report).filter(
        Report.is_deleted == False
    ).join(UploadTask, UploadTask.id == Report.task_id).filter(
        UploadTask.user_id == user_id
    ).count()
    
    # 计算指标总数（所有已完成任务的指标数之和）
    completed_task_ids = [t.id for t in db.query(UploadTask.id).filter(
        UploadTask.user_id == user_id,
        UploadTask.is_deleted == False,
        UploadTask.task_status == 'completed'
    ).all()]
    
    total_metrics = 0
    if completed_task_ids:
        total_metrics = db.query(MetricsResult).filter(
            MetricsResult.task_id.in_(completed_task_ids),
            MetricsResult.is_deleted == False
        ).count()
    
    # 统计冲突总数
    total_conflicts = 0
    if completed_task_ids:
        total_conflicts = db.query(AuditResult).filter(
            AuditResult.task_id.in_(completed_task_ids),
            AuditResult.check_status.in_(['failed', 'warning'])
        ).count()
    
    # 风险分布饼图数据
    risk_distribution = {
        "healthy": 0,
        "warning": 0,
        "critical": 0,
        "items": []
    }
    
    if completed_task_ids:
        # 统计所有已完成任务的指标健康分布
        all_metrics = db.query(MetricsResult).filter(
            MetricsResult.task_id.in_(completed_task_ids),
            MetricsResult.is_deleted == False
        ).all()
        
        for m in all_metrics:
            level = m.evaluation_level or 'normal'
            if level in ['excellent', 'good']:
                risk_distribution["healthy"] += 1
            elif level == 'warning':
                risk_distribution["warning"] += 1
            elif level == 'poor':
                risk_distribution["critical"] += 1
            else:
                risk_distribution["healthy"] += 1
    
    # 生成 items 数组
    total_metrics_count = risk_distribution["healthy"] + risk_distribution["warning"] + risk_distribution["critical"]
    if total_metrics_count > 0:
        risk_distribution["items"] = [
            {"name": "健康", "value": risk_distribution["healthy"], "color": "#10b981"},
            {"name": "警告", "value": risk_distribution["warning"], "color": "#f59e0b"},
            {"name": "异常", "value": risk_distribution["critical"], "color": "#ef4444"},
        ]
    
    # 趋势折线图数据（最近 7 天）
    trend_data = []
    today = datetime.now().date()
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        
        # 当天新创建的任务数
        day_start = datetime.combine(date, datetime.min.time())
        day_end = datetime.combine(date + timedelta(days=1), datetime.min.time())
        
        day_tasks = db.query(UploadTask).filter(
            UploadTask.user_id == user_id,
            UploadTask.is_deleted == False,
            UploadTask.created_at >= day_start,
            UploadTask.created_at < day_end
        ).count()
        
        # 当天完成的任务数
        day_completed = db.query(UploadTask).filter(
            UploadTask.user_id == user_id,
            UploadTask.is_deleted == False,
            UploadTask.task_status == 'completed',
            UploadTask.completed_at >= day_start,
            UploadTask.completed_at < day_end
        ).count()
        
        # 当天生成的报告数
        day_reports = db.query(Report).filter(
            Report.is_deleted == False,
            Report.generated_at >= day_start,
            Report.generated_at < day_end
        ).join(UploadTask, UploadTask.id == Report.task_id).filter(
            UploadTask.user_id == user_id
        ).count()
        
        trend_data.append({
            "date": date_str,
            "tasks_created": day_tasks,
            "tasks_completed": day_completed,
            "reports_generated": day_reports
        })
    
    # 最近的任务列表
    recent_tasks_query = db.query(UploadTask).filter(
        UploadTask.user_id == user_id,
        UploadTask.is_deleted == False
    ).order_by(UploadTask.updated_at.desc()).limit(5)
    
    recent_tasks = []
    for task in recent_tasks_query.all():
        # 关联报告信息
        report = db.query(Report).filter(
            Report.task_id == task.id,
            Report.is_deleted == False
        ).first()
        
        # 统计冲突数
        conflict_count = 0
        if task.task_status == 'completed':
            conflict_count = db.query(AuditResult).filter(
                AuditResult.task_id == task.id,
                AuditResult.check_status.in_(['failed', 'warning'])
            ).count()
        
        recent_tasks.append({
            "id": task.id,
            "task_name": task.task_name,
            "status": task.task_status,
            "report_generated": report is not None,
            "conflict_count": conflict_count,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None
        })
    
    return success_response({
        "stats_cards": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "processing_tasks": processing_tasks,
            "total_reports": total_reports,
            "total_metrics": total_metrics,
            "total_conflicts": total_conflicts
        },
        "risk_distribution": {
            "healthy": risk_distribution["healthy"],
            "warning": risk_distribution["warning"],
            "critical": risk_distribution["critical"],
            "items": risk_distribution["items"]
        },
        "trend_data": trend_data,
        "recent_tasks": recent_tasks
    })
