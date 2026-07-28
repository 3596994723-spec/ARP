from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import UploadTask, Statement, User
from app.utils.response import success_response
from app.routers.auth import get_current_user
from app.services.parse_diagnostic_service import get_diagnostic_service, ParseErrorCategory

router = APIRouter(prefix="/parse", tags=["解析"])


def _get_demo_statements(task_id: int) -> list:
    """返回demo报表数据（仅开发环境）"""
    return [
        {
            "statement_id": 1,
            "task_id": task_id,
            "statement_type": "balance_sheet",
            "statement_name": "资产负债表",
            "period_type": "年度",
            "currency_unit": "元",
            "sheet_name": "资产负债表",
            "total_items": 42,
            "is_balanced": True
        },
        {
            "statement_id": 2,
            "task_id": task_id,
            "statement_type": "income_statement",
            "statement_name": "利润表",
            "period_type": "年度",
            "currency_unit": "元",
            "sheet_name": "利润表",
            "total_items": 28,
            "is_balanced": True
        },
        {
            "statement_id": 3,
            "task_id": task_id,
            "statement_type": "cash_flow_statement",
            "statement_name": "现金流量表",
            "period_type": "年度",
            "currency_unit": "元",
            "sheet_name": "现金流量表",
            "total_items": 35,
            "is_balanced": True
        }
    ]


def _get_demo_items() -> list:
    """返回demo科目数据（仅开发环境）"""
    demo_items = []
    bs_items = [
        ("货币资金", 1500000, 1200000),
        ("应收账款", 800000, 650000),
        ("存货", 600000, 500000),
        ("流动资产合计", 3200000, 2680000),
        ("固定资产", 1400000, 1320000),
        ("非流动资产合计", 1800000, 1790000),
        ("资产总计", 5000000, 4470000),
        ("短期借款", 600000, 500000),
        ("应付账款", 520000, 450000),
        ("流动负债合计", 1520000, 1380000),
        ("长期借款", 1230000, 1100000),
        ("负债合计", 2750000, 2480000),
        ("实收资本", 1000000, 1000000),
        ("未分配利润", 800000, 540000),
        ("所有者权益合计", 2250000, 1990000),
        ("负债及所有者权益总计", 5000000, 4470000),
    ]

    row = 1
    for name, val, prev in bs_items:
        demo_items.append({
            "item_id": len(demo_items) + 1,
            "statement_id": 1,
            "subject_name_raw": name,
            "subject_name_std": name,
            "original_value": val,
            "normalized_value": val,
            "row_number": row,
            "cell_address": f"C{row+2}",
            "line_no": str(row)
        })
        row += 1

    return demo_items


@router.get("/tasks/{task_id}/status")
async def get_parse_status(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    # 构建诊断信息
    diagnostic = None
    if task.task_status == "failed" and task.error_message:
        diagnostic_service = get_diagnostic_service()
        error_detail = _diagnose_from_error_message(task.error_message, diagnostic_service)
        report = diagnostic_service.create_report(
            success=False,
            errors=[error_detail],
            file_info={"file_name": _get_task_file_info(task)["file_name"]}
        )
        diagnostic = diagnostic_service.report_to_dict(report)
    
    return success_response({
        "task_id": task_id,
        "task_status": task.task_status,
        "current_stage": task.current_stage,
        "progress_percent": task.progress_percent,
        "error_message": task.error_message,
        "diagnostic": diagnostic
    })


@router.get("/tasks/{task_id}/diagnostic")
async def get_parse_diagnostic(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    获取解析诊断报告
    
    当解析失败时，返回详细的错误分类、原因分析和修复建议。
    """
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    diagnostic_service = get_diagnostic_service()
    file_info = _get_task_file_info(task)

    if task.task_status == "success":
        report = diagnostic_service.create_report(
            success=True,
            file_info={"file_name": file_info["file_name"]}
        )
    else:
        errors = []

        if task.error_message:
            error_detail = _diagnose_from_error_message(task.error_message, diagnostic_service)
            errors.append(error_detail)

        report = diagnostic_service.create_report(
            success=task.task_status == "success",
            errors=errors,
            file_info=file_info
        )
    
    return success_response(diagnostic_service.report_to_dict(report))


def _get_task_file_info(task: UploadTask) -> dict:
    """
    从任务关联的文件中提取文件信息。
    优先取第一个文件的文件名和大小，没有文件则用 task_name 替代。
    """
    file_info = {
        "file_name": task.task_name or "未知文件",
        "file_size": None,
        "created_at": task.created_at.isoformat() if task.created_at else None,
    }

    if task.files and len(task.files) > 0:
        first_file = task.files[0]
        if first_file.original_filename:
            file_info["file_name"] = first_file.original_filename
        if first_file.file_size is not None:
            file_info["file_size"] = first_file.file_size

    return file_info


def _diagnose_from_error_message(error_msg: str, diagnostic_service) -> dict:
    """根据错误消息推断错误类型"""
    error_lower = error_msg.lower()
    
    if any(kw in error_lower for kw in ["格式", "format", "不支持", "invalid file", "badzip"]):
        category = ParseErrorCategory.FILE_FORMAT_ERROR
    elif any(kw in error_lower for kw in ["损坏", "corrupt", "无法读取", "truncated"]):
        category = ParseErrorCategory.FILE_CORRUPTED
    elif any(kw in error_lower for kw in ["加密", "password", "encrypted", "保护"]):
        category = ParseErrorCategory.FILE_ENCRYPTED
    elif any(kw in error_lower for kw in ["太大", "too large", "超过", "size"]):
        category = ParseErrorCategory.FILE_TOO_LARGE
    elif any(kw in error_lower for kw in ["超时", "timeout"]):
        category = ParseErrorCategory.PARSE_TIMEOUT
    elif any(kw in error_lower for kw in ["工作表", "sheet", "找不到"]):
        category = ParseErrorCategory.NO_VALID_SHEET
    elif any(kw in error_lower for kw in ["表头", "header", "列名"]):
        category = ParseErrorCategory.NO_HEADER_ROW
    elif any(kw in error_lower for kw in ["数据行", "no data", "空"]):
        category = ParseErrorCategory.NO_DATA_ROWS
    elif any(kw in error_lower for kw in ["模板", "template", "不匹配"]):
        category = ParseErrorCategory.UNKNOWN_TEMPLATE
    else:
        category = ParseErrorCategory.SYSTEM_ERROR
    
    return diagnostic_service.create_error(category)


@router.get("/tasks/{task_id}/statements")
async def get_statements(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    statements = db.query(Statement).filter(
        Statement.task_id == task_id,
        Statement.is_deleted == False
    ).all()
    
    if not statements:
        if settings.ENABLE_DEMO_DATA:
            statements_data = _get_demo_statements(task_id)
        else:
            statements_data = []
    else:
        statements_data = [{
            "statement_id": s.id,
            "task_id": s.task_id,
            "statement_type": s.statement_type,
            "statement_name": s.statement_name,
            "period_type": s.period_type,
            "currency_unit": s.currency_unit,
            "sheet_name": s.sheet_name,
            "total_items": s.total_items,
            "is_balanced": s.is_balanced
        } for s in statements]
    
    return success_response({
        "task_id": task_id,
        "total": len(statements_data),
        "statements": statements_data,
        "message": None if statements_data else "暂无解析数据，请先上传文件并完成解析"
    })


@router.get("/tasks/{task_id}/items")
async def get_financial_items(
    task_id: int,
    statement_type: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from app.models import FinancialItem
    query = db.query(FinancialItem).filter(
        FinancialItem.task_id == task_id,
        FinancialItem.is_deleted == False
    )
    if statement_type:
        query = query.join(Statement).filter(Statement.statement_type == statement_type)
    
    items = query.limit(500).all()
    
    if items:
        items_data = [{
            "item_id": i.id,
            "statement_id": i.statement_id,
            "subject_name_raw": i.subject_name_raw,
            "subject_name_std": i.subject_name_std,
            "original_value": i.original_value,
            "normalized_value": i.normalized_value,
            "row_number": i.row_number,
            "cell_address": i.cell_address,
            "line_no": i.line_no
        } for i in items]
    else:
        if settings.ENABLE_DEMO_DATA:
            items_data = _get_demo_items()
        else:
            items_data = []
    
    return success_response({
        "task_id": task_id,
        "total": len(items_data),
        "items": items_data,
        "message": None if items_data else "暂无科目数据，请先上传文件并完成解析"
    })
