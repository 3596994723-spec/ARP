import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import RiskReport, RiskCategory, RiskItem, Report as ReportModel, UploadTask, User
from app.utils.response import success_response
from app.routers.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/risk", tags=["风险报告"])

RISK_LEVEL_MAP = {
    "high": "high",
    "medium": "medium",
    "low": "normal"
}

def _parse_data_table(data_table_json: str) -> list:
    """
    将数据库中存储的 data_table JSON 转换为前端期望的 data_rows 格式。
    数据库中存储的是二维数组（第一行是中文表头），前端期望的是英文键名的对象数组。
    """
    if not data_table_json:
        return []
    try:
        table = json.loads(data_table_json)
    except:
        return []
    
    if not table or len(table) < 2:
        return []
    
    headers = table[0]
    rows = table[1:]
    
    # 中文表头到英文键名的映射
    header_key_map = {
        "指标": "label",
        "项目": "label",
        "数值": "value",
        "本期值": "value",
        "单位": "unit",
        "状态": "level",
        "本期": "value",
        "上期": "reference",
        "同比变化": "deviation",
        "期望值": "label",
        "实际值": "label",
        "差异": "label",
    }
    
    # 状态值映射（中文 -> 英文）
    status_level_map = {
        "优秀": "normal",
        "良好": "normal",
        "一般": "normal",
        "警示": "warning",
        "较差": "high",
    }
    
    result = []
    for row in rows:
        row_data = {}
        for i, h in enumerate(headers):
            if i >= len(row):
                continue
            key = header_key_map.get(h, h)
            val = row[i]
            
            # 特殊处理：状态列需要映射为英文
            if key == "level" and isinstance(val, str):
                val = status_level_map.get(val, val)
            
            row_data[key] = val
        
        # 勾稽类表格特殊处理：第一列是"期望值/实际值/差异"作为label，第二列是value
        # 检查是否有"数值"列且"项目"列是期望值/实际值/差异
        if "label" in row_data and "value" in row_data:
            if row_data["label"] in ("期望值", "实际值", "差异"):
                pass  # 已经是正确的格式
        
        result.append(row_data)
    
    return result

def resolve_risk_report(db: Session, report_id: int, user_id: int):
    report = db.query(RiskReport).filter(
        RiskReport.id == report_id,
        RiskReport.is_deleted == False,
        RiskReport.user_id == user_id
    ).first()
    if report:
        return report
    
    fin_report = db.query(ReportModel).filter(
        ReportModel.id == report_id,
        ReportModel.is_deleted == False
    ).first()
    if fin_report and fin_report.task_id:
        task = db.query(UploadTask).filter(
            UploadTask.id == fin_report.task_id,
            UploadTask.user_id == user_id
        ).first()
        if task:
            report = db.query(RiskReport).filter(
                RiskReport.task_id == fin_report.task_id,
                RiskReport.is_deleted == False
            ).first()
            if report:
                return report
    
    task = db.query(UploadTask).filter(
        UploadTask.id == report_id,
        UploadTask.is_deleted == False,
        UploadTask.user_id == user_id
    ).first()
    if task:
        report = db.query(RiskReport).filter(
            RiskReport.task_id == task.id,
            RiskReport.is_deleted == False
        ).first()
        if report:
            return report
    
    return None

def build_risk_categories(db: Session, report_id: int):
    categories = db.query(RiskCategory).filter(
        RiskCategory.report_id == report_id,
        RiskCategory.parent_id == None,
        RiskCategory.is_deleted == False
    ).order_by(RiskCategory.sort_order).all()
    
    result = []
    cat_no = 1
    for cat in categories:
        sub_categories = []
        
        children = db.query(RiskCategory).filter(
            RiskCategory.report_id == report_id,
            RiskCategory.parent_id == cat.id,
            RiskCategory.is_deleted == False
        ).order_by(RiskCategory.sort_order).all()
        
        if children:
            sub_no = 1
            for sub in children:
                items = db.query(RiskItem).filter(
                    RiskItem.report_id == report_id,
                    RiskItem.category_id == sub.id,
                    RiskItem.is_deleted == False
                ).order_by(RiskItem.sort_order).all()
                
                items_data = []
                for item in items:
                    data_rows = _parse_data_table(item.data_table)
                    
                    suggestions = []
                    if item.suggestion:
                        suggestions = [s.strip() for s in item.suggestion.replace("；", ";").split(";") if s.strip()]
                        if len(suggestions) == 1 and "。" in suggestions[0]:
                            suggestions = [s.strip() for s in suggestions[0].split("。") if s.strip()]
                    
                    items_data.append({
                        "item_id": item.id,
                        "item_code": item.item_code,
                        "item_name": item.item_title,
                        "sub_category_name": sub.category_name,
                        "risk_level": RISK_LEVEL_MAP.get(item.risk_level, "normal"),
                        "description": item.risk_description or "",
                        "analysis_text": item.analysis_text or "",
                        "data_rows": data_rows,
                        "risk_tips": item.risk_description or "",
                        "suggestions": suggestions if suggestions else [item.suggestion or ""]
                    })
                
                sub_high = sum(1 for i in items_data if i["risk_level"] == "high")
                sub_medium = sum(1 for i in items_data if i["risk_level"] == "medium")
                sub_overall = "high" if sub_high > 0 else ("medium" if sub_medium > 0 else "normal")
                
                sub_categories.append({
                    "sub_code": sub.category_code,
                    "sub_name": sub.category_name,
                    "risk_count": len(items_data),
                    "overall_level": sub_overall,
                    "items": items_data
                })
                sub_no += 1
            
            cat_items = []
        else:
            items = db.query(RiskItem).filter(
                RiskItem.report_id == report_id,
                RiskItem.category_id == cat.id,
                RiskItem.is_deleted == False
            ).order_by(RiskItem.sort_order).all()
            
            cat_items = []
            for item in items:
                data_rows = _parse_data_table(item.data_table)
                
                suggestions = []
                if item.suggestion:
                    suggestions = [s.strip() for s in item.suggestion.replace("；", ";").split(";") if s.strip()]
                    if len(suggestions) == 1 and "。" in suggestions[0]:
                        suggestions = [s.strip() for s in suggestions[0].split("。") if s.strip()]
                
                cat_items.append({
                    "item_id": item.id,
                    "item_code": item.item_code,
                    "item_name": item.item_title,
                    "sub_category_name": cat.category_name,
                    "risk_level": RISK_LEVEL_MAP.get(item.risk_level, "normal"),
                    "description": item.risk_description or "",
                    "analysis_text": item.analysis_text or "",
                    "data_rows": data_rows,
                    "risk_tips": item.risk_description or "",
                    "suggestions": suggestions if suggestions else [item.suggestion or ""]
                })
        
        cat_high = sum(1 for i in cat_items if i["risk_level"] == "high")
        for sc in sub_categories:
            cat_high += sum(1 for i in sc["items"] if i["risk_level"] == "high")
        cat_total = len(cat_items) + sum(len(sc["items"]) for sc in sub_categories)
        cat_overall = "high" if cat_high > 0 else ("medium" if cat.risk_level == "medium" else "normal")
        
        code_map = {
            "indicator": "indicator",
            "cross_table": "articulation",
            "trend": "data_quality"
        }
        
        result.append({
            "category_code": code_map.get(cat.category_code, cat.category_code),
            "category_no": f"{cat_no}",
            "category_name": cat.category_name,
            "description": cat.description or "",
            "overall_level": cat_overall,
            "total_count": cat_total,
            "sub_categories": sub_categories if sub_categories else [
                {
                    "sub_code": cat.category_code,
                    "sub_name": cat.category_name,
                    "risk_count": len(cat_items),
                    "overall_level": cat_overall,
                    "items": cat_items
                }
            ]
        })
        cat_no += 1
    
    return result


def get_risk_list_data(reports):
    items = []
    for r in reports:
        items.append({
            "report_id": r.id,
            "task_id": r.task_id,
            "report_title": r.report_title,
            "report_type": "risk",
            "report_type_name": "风险分析报告",
            "enterprise_name": r.company_name,
            "report_period": r.report_period,
            "report_status": "completed",
            "total_risk_count": r.total_risks or 0,
            "high_risk_count": r.high_risk_count or 0,
            "overall_level": RISK_LEVEL_MAP.get(r.overall_risk_level, "medium"),
            "category_count": 3,
            "summary": r.summary,
            "generated_at": r.generated_at.isoformat() if r.generated_at else ""
        })
    return items


@router.get("")
async def list_risk_reports(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(RiskReport).filter(
        RiskReport.is_deleted == False,
        RiskReport.user_id == current_user.id
    )
    total = query.count()
    reports = query.order_by(RiskReport.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    
    if not reports:
        return success_response({
            "items": [],
            "total": 0,
            "page": page,
            "page_size": page_size,
            "total_pages": 0,
            "message": "暂无风险报告"
        })
    
    items = get_risk_list_data(reports)
    
    return success_response({
        "items": items,
        "total": total or len(items),
        "page": page,
        "page_size": page_size,
        "total_pages": ((total or len(items)) + page_size - 1) // page_size
    })


@router.get("/{report_id}/overview")
async def get_risk_overview(report_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = resolve_risk_report(db, report_id, current_user.id)
    
    if not report:
        raise HTTPException(status_code=404, detail="风险报告不存在")
    
    categories = build_risk_categories(db, report.id)
    risk_summary = []
    high_total = 0
    medium_total = 0
    normal_total = 0
    for cat in categories:
        cat_high = sum(1 for sc in cat["sub_categories"] for i in sc["items"] if i["risk_level"] == "high")
        cat_medium = sum(1 for sc in cat["sub_categories"] for i in sc["items"] if i["risk_level"] == "medium")
        cat_normal = sum(1 for sc in cat["sub_categories"] for i in sc["items"] if i["risk_level"] == "normal")
        high_total += cat_high
        medium_total += cat_medium
        normal_total += cat_normal
        risk_summary.append({
            "category_code": cat["category_code"],
            "category_name": cat["category_name"],
            "total_count": cat["total_count"],
            "high_count": cat_high,
            "medium_count": cat_medium,
            "warning_count": 0,
            "normal_count": cat_normal,
            "overall_level": cat["overall_level"]
        })
    
    total_count = sum(sc["risk_count"] for cat in categories for sc in cat["sub_categories"])
    
    return success_response({
        "report_id": report.id,
        "enterprise_info": {
            "enterprise_name": report.company_name,
            "enterprise_type": "有限责任公司",
            "industry": report.industry_type or "",
            "registered_capital": "",
            "report_period": report.report_period,
            "currency_unit": "人民币元",
            "report_date": report.generated_at.strftime("%Y-%m-%d") if report.generated_at else ""
        },
        "report_title": report.report_title,
        "generated_at": report.generated_at.isoformat() if report.generated_at else "",
        "total_risk_count": report.total_risks or total_count,
        "high_risk_count": report.high_risk_count or high_total,
        "medium_risk_count": report.medium_risk_count or medium_total,
        "normal_count": normal_total,
        "warning_risk_count": 0,
        "overall_level": RISK_LEVEL_MAP.get(report.overall_risk_level, "medium"),
        "risk_summary": risk_summary,
        "overall_analysis": report.summary or "",
        "key_risks": [
            "资产负债表不平衡：资产总计与负债+权益总计相差2万元",
            "存货周转率低于行业均值13.3%，存货周转天数持续上升",
            "净利润与未分配利润存在勾稽差异",
            "应收账款增速高于收入增速"
        ]
    })


@router.get("/{report_id}")
async def get_risk_report(report_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = resolve_risk_report(db, report_id, current_user.id)
    
    if not report:
        raise HTTPException(status_code=404, detail="风险报告不存在")
    
    categories = build_risk_categories(db, report.id)
    
    company_name = report.company_name
    
    improvement_suggestions = [
        "加强存货管理：优化采购计划，清理滞销库存，提高存货周转效率",
        "核实财务数据：核查资产负债表平衡问题，确保报表数据准确无误",
        "优化应收账款管理：加强账龄分析和催收力度，防范坏账风险",
        "保持稳健增长：注重资产质量和现金流健康，实现可持续发展"
    ]
    
    return success_response({
        "report_id": report.id,
        "enterprise_info": {
            "enterprise_name": company_name,
            "enterprise_type": "有限责任公司",
            "industry": report.industry_type or "信息技术服务业",
            "registered_capital": "",
            "report_period": report.report_period,
            "currency_unit": "人民币元",
            "report_date": report.generated_at.strftime("%Y-%m-%d") if report.generated_at else ""
        },
        "report_title": report.report_title,
        "generated_at": report.generated_at.isoformat() if report.generated_at else "",
        "overall_level": RISK_LEVEL_MAP.get(report.overall_risk_level, "medium"),
        "total_risk_count": report.total_risks or sum(len(sc["items"]) for c in categories for sc in c["sub_categories"]),
        "categories": categories,
        "overall_conclusion": report.summary or "经综合分析，企业财务风险等级为中等。",
        "improvement_suggestions": improvement_suggestions
    })


@router.delete("/{report_id}")
async def delete_risk_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    软删除风险分析报告（设置 is_deleted=True）
    """
    report = db.query(RiskReport).filter(
        RiskReport.id == report_id,
        RiskReport.is_deleted == False
    ).first()

    if not report:
        raise HTTPException(status_code=404, detail="风险报告不存在")

    # 验证权限：报告属于当前用户
    if report.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权限删除该报告")

    report.is_deleted = True
    db.commit()

    logger.info(f"[Risk] 用户 {current_user.id} 删除风险报告 {report_id}")

    return success_response({
        "report_id": report_id,
        "deleted": True,
        "message": "风险报告删除成功"
    })
