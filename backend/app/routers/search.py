"""
全局搜索API路由
支持跨报表、报告、指标、冲突的统一搜索
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models import User, UploadTask, Report, MetricsResult, ConflictItem
from app.routers.auth import get_current_user
from app.utils.response import success_response

router = APIRouter(prefix="/search", tags=["搜索"])

MAX_RESULTS_PER_TYPE = 5


@router.get("")
async def global_search(
    keyword: str = Query(..., min_length=1, description="搜索关键词"),
    scope: str = Query("all", description="搜索范围: all / tasks / reports / metrics / conflicts"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """全局搜索，支持跨模块关键词检索"""
    results = []

    search_pattern = f"%{keyword}%"

    # 1. 搜索上传任务
    if scope in ("all", "tasks"):
        tasks = (
            db.query(UploadTask)
            .filter(
                UploadTask.user_id == current_user.id,
                or_(
                    UploadTask.task_name.ilike(search_pattern),
                    UploadTask.company_name.ilike(search_pattern),
                    UploadTask.task_no.ilike(search_pattern),
                ),
            )
            .order_by(UploadTask.created_at.desc())
            .limit(MAX_RESULTS_PER_TYPE)
            .all()
        )
        for t in tasks:
            results.append({
                "type": "task",
                "type_label": "报表任务",
                "title": t.task_name,
                "description": f"{t.company_name or '未知公司'} · {t.report_period or '未知期间'}",
                "link": f"/dashboard/{t.id}",
                "match_field": (
                    "任务名称" if keyword.lower() in (t.task_name or "").lower()
                    else "公司名称" if keyword.lower() in (t.company_name or "").lower()
                    else "任务编号"
                ),
            })

    # 2. 搜索分析报告
    if scope in ("all", "reports"):
        reports = (
            db.query(Report)
            .join(UploadTask, Report.task_id == UploadTask.id)
            .filter(
                UploadTask.user_id == current_user.id,
                Report.is_deleted == False,
                Report.report_title.ilike(search_pattern),
            )
            .order_by(Report.created_at.desc())
            .limit(MAX_RESULTS_PER_TYPE)
            .all()
        )
        for r in reports:
            results.append({
                "type": "report",
                "type_label": "分析报告",
                "title": r.report_title,
                "description": f"报告编号: {r.report_no} · 版本: v{r.report_version}",
                "link": f"/reports/{r.id}",
                "match_field": "报告标题",
            })

    # 3. 搜索财务指标
    if scope in ("all", "metrics"):
        metrics = (
            db.query(MetricsResult)
            .join(UploadTask, MetricsResult.task_id == UploadTask.id)
            .filter(
                UploadTask.user_id == current_user.id,
                or_(
                    MetricsResult.metric_name.ilike(search_pattern),
                    MetricsResult.metric_category.ilike(search_pattern),
                    MetricsResult.metric_code.ilike(search_pattern),
                ),
            )
            .order_by(MetricsResult.created_at.desc())
            .limit(MAX_RESULTS_PER_TYPE)
            .all()
        )
        for m in metrics:
            results.append({
                "type": "metric",
                "type_label": "财务指标",
                "title": m.metric_name,
                "description": f"{m.metric_category} · {m.display_value or m.metric_value} {m.metric_unit}",
                "link": f"/dashboard/{m.task_id}",
                "match_field": (
                    "指标名称" if keyword.lower() in (m.metric_name or "").lower()
                    else "指标类别" if keyword.lower() in (m.metric_category or "").lower()
                    else "指标编码"
                ),
            })

    # 4. 搜索冲突检测
    if scope in ("all", "conflicts"):
        conflicts = (
            db.query(ConflictItem)
            .join(UploadTask, ConflictItem.task_id == UploadTask.id)
            .filter(
                UploadTask.user_id == current_user.id,
                or_(
                    ConflictItem.subject_name.ilike(search_pattern),
                    ConflictItem.conflict_type.ilike(search_pattern),
                    ConflictItem.description.ilike(search_pattern),
                ),
            )
            .order_by(ConflictItem.created_at.desc())
            .limit(MAX_RESULTS_PER_TYPE)
            .all()
        )
        for c in conflicts:
            severity_label = {"high": "严重", "medium": "中等", "low": "轻微"}.get(
                c.severity_level or "", ""
            )
            results.append({
                "type": "conflict",
                "type_label": "冲突检测",
                "title": c.subject_name or "未知项目",
                "description": f"{c.conflict_type} · {severity_label} · {c.description or ''}"[:120],
                "link": f"/conflicts/{c.task_id}",
                "match_field": (
                    "检测项目" if keyword.lower() in (c.subject_name or "").lower()
                    else "冲突类型" if keyword.lower() in (c.conflict_type or "").lower()
                    else "描述"
                ),
            })

    return success_response({
        "keyword": keyword,
        "scope": scope,
        "total": len(results),
        "results": results,
    })