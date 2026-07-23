import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Citation, FinancialItem, MetricsResult, Statement, User
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/citations", tags=["溯源引用"])


def _build_source_chain(citation: Citation, db: Session) -> list:
    """构建来源链路数据"""
    chain = []
    
    # 1. 如果有来源科目（financial_item）
    if citation.source_item_id:
        item = db.query(FinancialItem).filter(
            FinancialItem.id == citation.source_item_id,
            FinancialItem.is_deleted == False
        ).first()
        if item:
            statement = db.query(Statement).filter(
                Statement.id == item.statement_id,
                Statement.is_deleted == False
            ).first()
            chain.append({
                "level": 1,
                "source_type": "financial_item",
                "description": f"报表科目：{item.subject_name_std or item.subject_name_raw}",
                "source_id": item.id,
                "source_value": item.normalized_value or item.original_value,
                "statement_name": statement.statement_name if statement else "",
                "sheet_name": statement.sheet_name if statement else "",
                "cell_address": item.cell_address,
                "line_no": item.line_no,
                "subject_name": item.subject_name_std or item.subject_name_raw,
            })
    
    # 2. 如果有来源指标（metrics_result）
    if citation.source_metric_id:
        metric = db.query(MetricsResult).filter(
            MetricsResult.id == citation.source_metric_id,
            MetricsResult.is_deleted == False
        ).first()
        if metric:
            chain.append({
                "level": 1,
                "source_type": "metric",
                "description": f"财务指标：{metric.metric_name}",
                "source_id": metric.id,
                "source_value": metric.metric_value,
                "calculation_formula": metric.formula_desc,
                "subject_name": metric.metric_name,
            })
    
    # 3. 如果有 source_chain JSON 数据
    if citation.source_chain:
        try:
            if isinstance(citation.source_chain, str):
                stored_chain = json.loads(citation.source_chain)
            else:
                stored_chain = citation.source_chain
            if isinstance(stored_chain, list):
                for idx, node in enumerate(stored_chain):
                    chain.append({
                        "level": idx + 2,
                        "source_type": node.get("type", "unknown"),
                        "description": node.get("description", ""),
                        "source_id": node.get("id"),
                        "source_value": node.get("value"),
                        "statement_name": node.get("statement_name", ""),
                        "sheet_name": node.get("sheet_name", ""),
                        "cell_address": node.get("cell_address", ""),
                        "subject_name": node.get("subject_name", ""),
                    })
        except (json.JSONDecodeError, TypeError):
            pass
    
    return chain


def _build_source_types(citation: Citation, db: Session) -> dict:
    """构建来源类型分组数据"""
    source_types = {}
    
    # 解析值来源（来自 financial_item）
    if citation.source_item_id:
        item = db.query(FinancialItem).filter(
            FinancialItem.id == citation.source_item_id,
            FinancialItem.is_deleted == False
        ).first()
        if item:
            statement = db.query(Statement).filter(
                Statement.id == item.statement_id,
                Statement.is_deleted == False
            ).first()
            raw_value = item.normalized_value if item.normalized_value is not None else item.original_value
            source_types["parsed_value"] = {
                "count": 1,
                "items": [{
                    "statement_name": statement.statement_name if statement else "财务报表",
                    "item_name": item.subject_name_std or item.subject_name_raw,
                    "raw_value": f"{raw_value:,.2f}" if raw_value is not None else "-",
                    "cell_address": item.cell_address or "",
                    "sheet_name": statement.sheet_name if statement else "",
                    "row_number": item.row_number,
                    "col_number": item.col_number,
                }]
            }
    
    # 计算值来源（来自 metrics_result）
    if citation.source_metric_id:
        metric = db.query(MetricsResult).filter(
            MetricsResult.id == citation.source_metric_id,
            MetricsResult.is_deleted == False
        ).first()
        if metric:
            calc_items = [{
                "formula": metric.formula_desc or f"{metric.metric_name}计算",
                "calc_process": metric.evaluation_text or "",
                "result": metric.metric_value or 0,
                "metric_name": metric.metric_name,
                "metric_code": metric.metric_code,
            }]
            source_types["calculated_value"] = {
                "count": 1,
                "items": calc_items,
            }
    
    # 如果都没有，用 context_text 作为 LLM 提取来源
    if not source_types and citation.context_text:
        source_types["llm_extracted"] = {
            "count": 1,
            "items": [{
                "source_text": citation.context_text,
                "extracted_value": f"{citation.target_value:,.2f}" if citation.target_value is not None else "-",
                "confidence": citation.confidence_score or 0.8,
            }]
        }
    
    return source_types


@router.get("/{citation_id}")
async def get_citation_detail(
    citation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取单条引用的溯源详情"""
    citation = db.query(Citation).filter(
        Citation.id == citation_id,
        Citation.is_deleted == False
    ).first()
    
    if not citation:
        raise HTTPException(status_code=404, detail="引用不存在")
    
    # 构建来源链路
    source_chain = _build_source_chain(citation, db)
    
    # 构建来源类型分组
    source_types = _build_source_types(citation, db)
    
    # 确定目标展示名称
    target_display = citation.context_text or "引用数据"
    if citation.target_type == "metric" and citation.source_metric_id:
        metric = db.query(MetricsResult).filter(
            MetricsResult.id == citation.source_metric_id,
            MetricsResult.is_deleted == False
        ).first()
        if metric:
            target_display = f"{metric.metric_name}：{metric.display_value or metric.metric_value}"
    
    if citation.target_type == "financial_item" and citation.source_item_id:
        item = db.query(FinancialItem).filter(
            FinancialItem.id == citation.source_item_id,
            FinancialItem.is_deleted == False
        ).first()
        if item:
            val = item.normalized_value or item.original_value
            target_display = f"{item.subject_name_std or item.subject_name_raw}：{val:,.2f}" if val is not None else item.subject_name_std or item.subject_name_raw
    
    # 判断是否可以跳转到源数据
    can_jump = False
    jump_info = None
    if citation.source_item_id:
        item = db.query(FinancialItem).filter(
            FinancialItem.id == citation.source_item_id,
            FinancialItem.is_deleted == False
        ).first()
        if item and item.cell_address:
            statement = db.query(Statement).filter(
                Statement.id == item.statement_id,
                Statement.is_deleted == False
            ).first()
            if statement:
                can_jump = True
                jump_info = {
                    "statement_id": statement.id,
                    "sheet_name": statement.sheet_name or statement.statement_name,
                    "cell": item.cell_address,
                    "file_id": statement.file_id,
                }
    
    result = {
        "citation_id": citation.id,
        "citation_no": citation.citation_no,
        "target_type": citation.target_type,
        "target_id": citation.target_id,
        "chapter_no": citation.chapter_no or "",
        "context_text": citation.context_text or "",
        "target_value": citation.target_value or 0,
        "target_display": target_display,
        "source_chain": source_chain,
        "verification_status": "verified" if source_chain else "unverified",
        "can_jump_to_source": can_jump,
        "jump_info": jump_info,
        "confidence_score": citation.confidence_score or 0.9,
        "source_types": source_types,
    }
    
    return success_response(result)


@router.get("")
async def list_citations(
    report_id: int | None = Query(None, description="报告ID"),
    task_id: int | None = Query(None, description="任务ID"),
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取引用列表"""
    query = db.query(Citation).filter(Citation.is_deleted == False)
    
    if report_id:
        query = query.filter(Citation.report_id == report_id)
    if task_id:
        query = query.filter(Citation.task_id == task_id)
    
    total = query.count()
    citations = query.order_by(Citation.citation_no.asc()).offset((page-1)*page_size).limit(page_size).all()
    
    items = []
    for c in citations:
        items.append({
            "citation_id": c.id,
            "citation_no": c.citation_no,
            "target_type": c.target_type,
            "context_text": c.context_text,
            "target_value": c.target_value,
            "confidence_score": c.confidence_score,
        })
    
    return success_response({
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })
