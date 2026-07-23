from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database import get_db
from app.models import Statement, FinancialItem, UploadTask, User
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/statements", tags=["报表数据"])


@router.get("")
async def list_statements(
    task_id: int | None = Query(None, description="任务ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取报表列表"""
    query = db.query(Statement).filter(Statement.is_deleted == False)
    
    if task_id:
        query = query.filter(Statement.task_id == task_id)
    
    statements = query.order_by(Statement.created_at.asc()).all()
    
    items = []
    type_name_map = {
        "balance_sheet": "资产负债表",
        "income_statement": "利润表",
        "cash_flow_statement": "现金流量表",
        "balance": "资产负债表",
        "income": "利润表",
        "cashflow": "现金流量表",
    }
    
    for s in statements:
        items.append({
            "statement_id": s.id,
            "statement_type": s.statement_type,
            "statement_type_name": type_name_map.get(s.statement_type, s.statement_name),
            "statement_name": s.statement_name,
            "sheet_name": s.sheet_name,
            "period_start": s.period_start.isoformat() if s.period_start else None,
            "period_end": s.period_end.isoformat() if s.period_end else None,
            "period_type": s.period_type,
            "currency_unit": s.currency_unit,
            "total_items": s.total_items,
            "is_balanced": s.is_balanced,
        })
    
    return success_response({
        "items": items,
        "total": len(items),
    })


@router.get("/{statement_id}")
async def get_statement_detail(
    statement_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取单张报表详情"""
    statement = db.query(Statement).filter(
        Statement.id == statement_id,
        Statement.is_deleted == False
    ).first()
    
    if not statement:
        raise HTTPException(status_code=404, detail="报表不存在")
    
    type_name_map = {
        "balance_sheet": "资产负债表",
        "income_statement": "利润表",
        "cash_flow_statement": "现金流量表",
        "balance": "资产负债表",
        "income": "利润表",
        "cashflow": "现金流量表",
    }
    
    result = {
        "statement_id": statement.id,
        "statement_type": statement.statement_type,
        "statement_type_name": type_name_map.get(statement.statement_type, statement.statement_name),
        "statement_name": statement.statement_name,
        "sheet_name": statement.sheet_name,
        "period_start": statement.period_start.isoformat() if statement.period_start else None,
        "period_end": statement.period_end.isoformat() if statement.period_end else None,
        "period_type": statement.period_type,
        "currency_unit": statement.currency_unit,
        "total_items": statement.total_items,
        "is_balanced": statement.is_balanced,
        "data_start_row": statement.data_start_row,
        "data_end_row": statement.data_end_row,
        "file_id": statement.file_id,
    }
    
    return success_response(result)


@router.get("/{statement_id}/items")
async def get_statement_items(
    statement_id: int,
    keyword: str | None = Query(None, description="按科目名称搜索"),
    category: str | None = Query(None, description="按科目类别筛选"),
    period_value: str | None = Query(None, description="期间值：current/previous"),
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取报表科目列表，支持搜索和筛选"""
    statement = db.query(Statement).filter(
        Statement.id == statement_id,
        Statement.is_deleted == False
    ).first()
    
    if not statement:
        raise HTTPException(status_code=404, detail="报表不存在")
    
    query = db.query(FinancialItem).filter(
        FinancialItem.statement_id == statement_id,
        FinancialItem.is_deleted == False
    )
    
    # 关键词搜索
    if keyword:
        keyword_lower = f"%{keyword}%"
        query = query.filter(
            or_(
                FinancialItem.subject_name_raw.like(keyword_lower),
                FinancialItem.subject_name_std.like(keyword_lower),
                FinancialItem.subject_code.like(keyword_lower),
            )
        )
    
    # 类别筛选
    if category:
        query = query.filter(FinancialItem.subject_category == category)
    
    # 期间筛选
    if period_value:
        query = query.filter(FinancialItem.period_value == period_value)
    
    total = query.count()
    items = query.order_by(
        FinancialItem.row_number.asc().nullslast(),
        FinancialItem.id.asc()
    ).offset((page-1)*page_size).limit(page_size).all()
    
    result_items = []
    for item in items:
        result_items.append({
            "item_id": item.id,
            "subject_code": item.subject_code,
            "subject_name_raw": item.subject_name_raw,
            "subject_name_std": item.subject_name_std,
            "subject_category": item.subject_category,
            "original_value": item.original_value,
            "normalized_value": item.normalized_value,
            "display_value": f"{item.normalized_value or item.original_value:,.2f}" if (item.normalized_value is not None or item.original_value is not None) else "-",
            "period_value": item.period_value,
            "row_number": item.row_number,
            "col_number": item.col_number,
            "cell_address": item.cell_address,
            "line_no": item.line_no,
            "is_calculated": item.is_calculated,
            "formula_expr": item.formula_expr,
            "sheet_name": statement.sheet_name,
            "statement_name": statement.statement_name,
        })
    
    return success_response({
        "statement_id": statement_id,
        "statement_name": statement.statement_name,
        "sheet_name": statement.sheet_name,
        "items": result_items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })
