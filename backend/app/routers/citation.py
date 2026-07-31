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


from pydantic import BaseModel
from typing import Optional


class ReverseTraceRequest(BaseModel):
    task_id: Optional[int] = None
    metric_code: Optional[str] = None
    metric_name: Optional[str] = None
    item_name: Optional[str] = None
    item_id: Optional[int] = None


@router.post("/reverse-trace")
async def reverse_trace(
    request: ReverseTraceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """反向溯源：从数据点查询其在报告中的引用位置"""
    results = []
    
    if request.task_id:
        query = db.query(Citation).filter(
            Citation.task_id == request.task_id,
            Citation.is_deleted == False
        )
        
        # 按指标查找
        if request.metric_code or request.metric_name:
            metric = None
            if request.metric_code:
                metric = db.query(MetricsResult).filter(
                    MetricsResult.task_id == request.task_id,
                    MetricsResult.metric_code == request.metric_code,
                    MetricsResult.is_deleted == False
                ).first()
            elif request.metric_name:
                metric = db.query(MetricsResult).filter(
                    MetricsResult.task_id == request.task_id,
                    MetricsResult.metric_name.ilike(f"%{request.metric_name}%"),
                    MetricsResult.is_deleted == False
                ).first()
            
            if metric:
                query = query.filter(Citation.source_metric_id == metric.id)
        
        # 按科目查找
        if request.item_id:
            query = query.filter(Citation.source_item_id == request.item_id)
        elif request.item_name:
            items = db.query(FinancialItem).filter(
                FinancialItem.task_id == request.task_id,
                (FinancialItem.subject_name_std.ilike(f"%{request.item_name}%")) | 
                (FinancialItem.subject_name_raw.ilike(f"%{request.item_name}%")),
                FinancialItem.is_deleted == False
            ).all()
            if items:
                item_ids = [i.id for i in items]
                query = query.filter(Citation.source_item_id.in_(item_ids))
        
        citations = query.all()
        
        for c in citations:
            report = db.query(Report).filter(
                Report.id == c.report_id,
                Report.is_deleted == False
            ).first() if c.report_id else None
            
            results.append({
                "citation_id": c.id,
                "citation_no": c.citation_no,
                "report_id": c.report_id,
                "report_title": report.report_title if report else "",
                "chapter_no": c.chapter_no or "",
                "context_text": c.context_text or "",
                "target_type": c.target_type,
                "target_value": c.target_value,
                "position_in_report": {
                    "chapter": c.chapter_no or "",
                    "citation_no": c.citation_no
                }
            })
    
    return success_response({
        "total": len(results),
        "results": results
    })


@router.get("/metrics/{metric_id}/citations")
async def get_metric_citations(
    metric_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """查询某个指标在报告中的所有引用"""
    metric = db.query(MetricsResult).filter(
        MetricsResult.id == metric_id,
        MetricsResult.is_deleted == False
    ).first()
    
    if not metric:
        raise HTTPException(status_code=404, detail="指标不存在")
    
    citations = db.query(Citation).filter(
        Citation.source_metric_id == metric_id,
        Citation.is_deleted == False
    ).all()
    
    results = []
    for c in citations:
        report = db.query(Report).filter(
            Report.id == c.report_id,
            Report.is_deleted == False
        ).first() if c.report_id else None
        
        results.append({
            "citation_id": c.id,
            "citation_no": c.citation_no,
            "report_id": c.report_id,
            "report_title": report.report_title if report else "",
            "chapter_no": c.chapter_no or "",
            "context_text": c.context_text or "",
            "target_value": c.target_value,
        })
    
    return success_response({
        "metric_id": metric_id,
        "metric_name": metric.metric_name,
        "metric_code": metric.metric_code,
        "total_citations": len(results),
        "citations": results
    })


@router.get("/items/{item_id}/citations")
async def get_item_citations(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """查询某个报表科目在报告中的所有引用"""
    item = db.query(FinancialItem).filter(
        FinancialItem.id == item_id,
        FinancialItem.is_deleted == False
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="科目不存在")
    
    citations = db.query(Citation).filter(
        Citation.source_item_id == item_id,
        Citation.is_deleted == False
    ).all()
    
    results = []
    for c in citations:
        report = db.query(Report).filter(
            Report.id == c.report_id,
            Report.is_deleted == False
        ).first() if c.report_id else None
        
        results.append({
            "citation_id": c.id,
            "citation_no": c.citation_no,
            "report_id": c.report_id,
            "report_title": report.report_title if report else "",
            "chapter_no": c.chapter_no or "",
            "context_text": c.context_text or "",
            "target_value": c.target_value,
        })
    
    return success_response({
        "item_id": item_id,
        "subject_name": item.subject_name_std or item.subject_name_raw,
        "total_citations": len(results),
        "citations": results
    })
