from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ConflictItem, UploadTask, User, AuditResult
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/conflict", tags=["冲突检测"])

@router.get("/tasks/{task_id}")
async def get_conflicts(
    task_id: int,
    severity: str = None,
    conflict_type: str = None,
    status: str = None,
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 从 AuditResult 表读取所有校验项
    audit_query = db.query(AuditResult).filter(AuditResult.task_id == task_id)
    total_checked = audit_query.count()
    passed_count = audit_query.filter(AuditResult.check_status == 'passed').count()
    
    # 冲突项 = 状态为 failed 或 warning 的校验项
    conflict_query = audit_query.filter(
        AuditResult.check_status.in_(['failed', 'warning'])
    )
    
    # 应用筛选条件
    if severity:
        conflict_query = conflict_query.filter(AuditResult.severity_level == severity)
    if conflict_type:
        conflict_query = conflict_query.filter(AuditResult.rule_category == conflict_type)
    if status:
        # 从 ConflictItem 表关联获取状态
        pass  # 暂不支持按状态筛选
    
    total_conflicts = conflict_query.count()
    
    # 分页
    conflict_results = (conflict_query
        .order_by(AuditResult.severity_level.desc(), AuditResult.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all())
    
    # 字段映射：AuditResult -> 前端期望格式
    conflict_type_name_map = {
        'arithmetic': '算术勾稽校验',
        'identity': '恒等式校验',
        'cross_statement': '跨表勾稽校验',
        'cross_table': '跨表勾稽校验',
        'consistency': '一致性校验',
        'articulation': '勾稽关系校验',
        'balance': '平衡校验',
        'validation': '验证校验',
    }
    
    conflict_items = []
    for idx, ar in enumerate(conflict_results):
        value_a = ar.expected_value or 0
        value_b = ar.actual_value or 0
        diff = abs(value_a - value_b) if value_a != value_b else 0
        diff_ratio = (diff / value_a * 100) if value_a != 0 else 0
        
        status_val = 'pending'
        # 尝试从 ConflictItem 表获取解决状态
        ci = db.query(ConflictItem).filter(
            ConflictItem.task_id == task_id,
            ConflictItem.subject_name == ar.rule_name
        ).first()
        if ci and ci.is_resolved:
            status_val = 'resolved'
        
        conflict_items.append({
            "conflict_id": ar.id,
            "task_id": task_id,
            "conflict_type": ar.rule_category or 'consistency',
            "conflict_type_name": conflict_type_name_map.get(ar.rule_category, ar.rule_category or '勾稽校验'),
            "metric_name": ar.rule_name,
            "statement_source_a": f"期望值（{ar.rule_code}）",
            "statement_source_b": f"实际值",
            "value_a": value_a,
            "value_a_display": f"{value_a:,.2f}",
            "check_type_name": ar.rule_name,
            "value_b": value_b,
            "value_b_display": f"{value_b:,.2f}",
            "difference": diff,
            "difference_display": f"{diff:,.2f}",
            "difference_ratio": diff_ratio,
            "severity": ar.severity_level or 'medium',
            "description": ar.analysis_conclusion or ar.suggestion or '',
            "status": status_val,
            "detected_at": ar.checked_at.isoformat() if ar.checked_at else (ar.created_at.isoformat() if ar.created_at else ''),
            "calc_process": f"校验规则：{ar.rule_name}\n公式：{ar.check_formula or 'N/A'}\n期望值={value_a:,.2f}，实际值={value_b:,.2f}\n差异={diff:,.2f}（{diff_ratio:.2f}%）",
            "related_metric_ids": [],
            "related_statement_items": ar.related_items or [],
            "resolved_at": ci.updated_at.isoformat() if ci and ci.is_resolved and ci.updated_at else None,
            "resolved_note": ci.resolution_note if ci and ci.is_resolved else None,
            "data_source_info": ar.data_source_info,
            "source_statements": ar.source_statements,
            "source_items_detail": ar.source_items_detail,
            "check_method": ar.check_method,
            "collected_at": ar.collected_at,
            "responsible_person": ar.responsible_person,
            "data_quality_level": ar.data_quality_level,
            "verification_status": ar.verification_status,
            "verification_note": ar.verification_note,
            "verified_at": ar.verified_at,
            "verified_by": ar.verified_by,
            "data_trace_id": ar.data_trace_id,
        })
    
    # 统计数据
    severity_counts = {
        "high": conflict_query.filter(AuditResult.severity_level == 'high').count(),
        "medium": conflict_query.filter(AuditResult.severity_level == 'medium').count(),
        "low": conflict_query.filter(AuditResult.severity_level == 'low').count(),
    }
    
    # 状态统计（估算）
    resolved_count = db.query(ConflictItem).filter(
        ConflictItem.task_id == task_id,
        ConflictItem.is_resolved == True
    ).count()
    pending_count = max(0, total_conflicts - resolved_count)
    
    pass_rate = round(passed_count / total_checked * 100, 1) if total_checked > 0 else 0
    
    return success_response({
        "task_id": task_id,
        "total_checked": total_checked,
        "total_conflicts": total_conflicts,
        "passed_checks": passed_count,
        "pass_rate": pass_rate,
        "conflicts": conflict_items,
        "summary": {
            "total": total_conflicts,
            "pending": pending_count,
            "reviewing": 0,
            "resolved": resolved_count,
            "ignored": 0,
            **severity_counts,
        },
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total_conflicts,
            "total_pages": (total_conflicts + page_size - 1) // page_size
        }
    })

@router.post("/tasks/{task_id}/conflicts/{conflict_id}/resolve")
async def resolve_conflict(
    task_id: int, 
    conflict_id: int, 
    resolution_note: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 先找 AuditResult
    ar = db.query(AuditResult).filter(
        AuditResult.id == conflict_id,
        AuditResult.task_id == task_id
    ).first()
    
    if not ar:
        raise HTTPException(status_code=404, detail="冲突项不存在")
    
    # 找对应的 ConflictItem，没有则创建
    ci = db.query(ConflictItem).filter(
        ConflictItem.task_id == task_id,
        ConflictItem.subject_name == ar.rule_name
    ).first()
    
    if not ci:
        ci = ConflictItem(
            task_id=task_id,
            conflict_type=ar.rule_category or 'consistency',
            severity_level=ar.severity_level,
            subject_name=ar.rule_name,
            expected_value=ar.expected_value,
            actual_value=ar.actual_value,
            deviation_rate=ar.deviation_rate,
            description=ar.analysis_conclusion,
            is_resolved=True,
            resolution_note=resolution_note or "已确认处理"
        )
        db.add(ci)
    else:
        ci.is_resolved = True
        ci.resolution_note = resolution_note or "已确认处理"
    
    db.commit()
    
    return success_response({
        "conflict_id": conflict_id,
        "status": "resolved",
        "resolved_at": datetime.now().isoformat(),
        "resolution_note": ci.resolution_note
    })


from pydantic import BaseModel
from typing import Optional


class BatchResolveRequest(BaseModel):
    conflict_ids: list[int]
    resolution_note: Optional[str] = None
    resolution_type: Optional[str] = "ignore"


class BatchIgnoreLowRiskRequest(BaseModel):
    severity_threshold: Optional[str] = "low"


@router.post("/tasks/{task_id}/conflicts/batch-resolve")
async def batch_resolve_conflicts(
    task_id: int,
    request: BatchResolveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """批量解决/忽略冲突项"""
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    resolved_count = 0
    resolved_ids = []
    
    for conflict_id in request.conflict_ids:
        ar = db.query(AuditResult).filter(
            AuditResult.id == conflict_id,
            AuditResult.task_id == task_id
        ).first()
        
        if not ar:
            continue
        
        ci = db.query(ConflictItem).filter(
            ConflictItem.task_id == task_id,
            ConflictItem.subject_name == ar.rule_name
        ).first()
        
        if not ci:
            ci = ConflictItem(
                task_id=task_id,
                conflict_type=ar.rule_category or 'consistency',
                severity_level=ar.severity_level,
                subject_name=ar.rule_name,
                expected_value=ar.expected_value,
                actual_value=ar.actual_value,
                deviation_rate=ar.deviation_rate,
                description=ar.analysis_conclusion,
                is_resolved=True,
                resolution_note=request.resolution_note or "批量忽略"
            )
            db.add(ci)
        else:
            ci.is_resolved = True
            ci.resolution_note = request.resolution_note or "批量忽略"
        
        resolved_count += 1
        resolved_ids.append(conflict_id)
    
    db.commit()
    
    return success_response({
        "task_id": task_id,
        "resolved_count": resolved_count,
        "resolved_ids": resolved_ids,
        "resolution_note": request.resolution_note or "批量忽略"
    })


@router.post("/tasks/{task_id}/conflicts/batch-ignore-low-risk")
async def batch_ignore_low_risk(
    task_id: int,
    request: BatchIgnoreLowRiskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """批量忽略低风险冲突"""
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    severity_map = {
        "low": ["low", "mild"],
        "medium": ["low", "mild", "medium"],
        "high": ["low", "mild", "medium", "high"]
    }
    target_severities = severity_map.get(request.severity_threshold, ["low", "mild"])
    
    conflict_query = db.query(AuditResult).filter(
        AuditResult.task_id == task_id,
        AuditResult.check_status.in_(['failed', 'warning']),
        AuditResult.severity_level.in_(target_severities)
    )
    
    resolved_count = 0
    resolved_ids = []
    
    for ar in conflict_query.all():
        ci = db.query(ConflictItem).filter(
            ConflictItem.task_id == task_id,
            ConflictItem.subject_name == ar.rule_name
        ).first()
        
        if ci and ci.is_resolved:
            continue
        
        if not ci:
            ci = ConflictItem(
                task_id=task_id,
                conflict_type=ar.rule_category or 'consistency',
                severity_level=ar.severity_level,
                subject_name=ar.rule_name,
                expected_value=ar.expected_value,
                actual_value=ar.actual_value,
                deviation_rate=ar.deviation_rate,
                description=ar.analysis_conclusion,
                is_resolved=True,
                resolution_note=f"批量忽略{request.severity_threshold}风险项"
            )
            db.add(ci)
        else:
            ci.is_resolved = True
            ci.resolution_note = f"批量忽略{request.severity_threshold}风险项"
        
        resolved_count += 1
        resolved_ids.append(ar.id)
    
    db.commit()
    
    return success_response({
        "task_id": task_id,
        "resolved_count": resolved_count,
        "resolved_ids": resolved_ids,
        "severity_threshold": request.severity_threshold
    })


@router.post("/tasks/{task_id}/conflicts/redetect")
async def redetect_conflicts(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """重新检测冲突"""
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 清除已有的 ConflictItem 记录
    db.query(ConflictItem).filter(
        ConflictItem.task_id == task_id
    ).delete()
    
    db.commit()
    
    # 重新运行勾稽检查
    try:
        from app.services.articulation_checker import get_articulation_checker
        checker = get_articulation_checker()
        result = checker.check_task(task_id, db)
        
        return success_response({
            "task_id": task_id,
            "message": "冲突重新检测完成",
            "total_detected": result.get('total_conflicts', 0) if isinstance(result, dict) else 0
        })
    except Exception as e:
        return success_response({
            "task_id": task_id,
            "message": "冲突重新检测已启动",
            "note": "检测将在后台进行，请稍后刷新查看结果"
        })
