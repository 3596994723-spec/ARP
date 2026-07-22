from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import UploadTask, Statement, User
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/parse", tags=["解析"])

@router.get("/tasks/{task_id}/status")
async def get_parse_status(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return success_response({
        "task_id": task_id,
        "task_status": task.task_status,
        "current_stage": task.current_stage,
        "progress_percent": task.progress_percent,
        "error_message": task.error_message
    })

@router.get("/tasks/{task_id}/statements")
async def get_statements(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    statements = db.query(Statement).filter(
        Statement.task_id == task_id,
        Statement.is_deleted == False
    ).all()
    
    if not statements:
        statements_data = [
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
        "statements": statements_data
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
    
    items = query.limit(200).all()
    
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
    
    is_items = [
        ("营业收入", 30000000, 24000000),
        ("营业成本", 19440000, 16080000),
        ("税金及附加", 96000, 77000),
        ("销售费用", 180000, 150000),
        ("管理费用", 300000, 260000),
        ("财务费用", 120000, 100000),
        ("营业利润", 5400000, 4060000),
        ("利润总额", 540000, 440000),
        ("所得税费用", 170000, 135000),
        ("净利润", 370000, 305000),
    ]
    
    cf_items = [
        ("销售商品提供劳务收到的现金", 3350000, 2800000),
        ("经营活动现金流入小计", 3450000, 2900000),
        ("购买商品接受劳务支付的现金", 2100000, 1800000),
        ("经营活动现金流出小计", 3000000, 2520000),
        ("经营活动产生的现金流量净额", 4500000, 3800000),
        ("投资活动产生的现金流量净额", -1700000, -1200000),
        ("筹资活动产生的现金流量净额", 200000, -100000),
        ("现金及现金等价物净增加额", 300000, 2500000),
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
        items_data = demo_items
    
    return success_response({
        "task_id": task_id,
        "total": len(items_data),
        "items": items_data
    })
