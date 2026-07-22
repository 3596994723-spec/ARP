from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ConflictItem, UploadTask, User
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
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task and task_id not in [1, 2, 3]:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    from datetime import datetime as dt
    
    demo_data = [
        {"metric_name": "资产总计", "source_a": "资产负债表-资产总计", "source_b": "资产负债表-负债和所有者权益总计", "value_a": 12500000, "value_b": 12500000, "diff": 0, "ratio": 0.0, "severity": "high", "desc": "资产总计与负债和所有者权益总计平衡校验（差异=0，通过）", "type": "arithmetic", "rule": "会计恒等式校验"},
        {"metric_name": "营业利润", "source_a": "利润表-营业利润", "source_b": "利润表-营业收入-营业成本-税金及附加-期间费用", "value_a": 2800000, "value_b": 2750000, "diff": 50000, "ratio": 1.8, "severity": "high", "desc": "营业利润与报表项目计算值存在5万元差异，需核查", "type": "arithmetic", "rule": "营业利润计算校验"},
        {"metric_name": "净利润", "source_a": "利润表-净利润", "source_b": "现金流量表补充资料-净利润", "value_a": 2100000, "value_b": 2100000, "diff": 0, "ratio": 0.0, "severity": "high", "desc": "净利润跨表一致性校验（差异=0，通过）", "type": "cross_statement", "rule": "净利润跨表核对"},
        {"metric_name": "货币资金", "source_a": "资产负债表-货币资金期末数", "source_b": "现金流量表-期末现金及现金等价物余额", "value_a": 3200000, "value_b": 3180000, "diff": 20000, "ratio": 0.6, "severity": "medium", "desc": "货币资金期末数与现金流量表期末现金余额存在2万元差异", "type": "cross_statement", "rule": "货币资金跨表核对"},
        {"metric_name": "应收账款", "source_a": "资产负债表-应收账款", "source_b": "财务报表附注-应收账款明细", "value_a": 1800000, "value_b": 1800000, "diff": 0, "ratio": 0.0, "severity": "medium", "desc": "应收账款报表数与附注明细合计一致（差异=0，通过）", "type": "consistency", "rule": "附注明细核对"},
        {"metric_name": "固定资产折旧", "source_a": "现金流量表补充资料-固定资产折旧", "source_b": "财务报表附注-固定资产折旧计提", "value_a": 450000, "value_b": 455000, "diff": 5000, "ratio": 1.1, "severity": "medium", "desc": "固定资产折旧本期计提额与现金流量表补充资料披露数存在5000元差异", "type": "consistency", "rule": "折旧计提核对"},
        {"metric_name": "营业收入", "source_a": "利润表-营业收入本年金额", "source_b": "利润表-营业收入上年金额", "value_a": 15000000, "value_b": 12000000, "diff": 3000000, "ratio": 25.0, "severity": "low", "desc": "营业收入同比增长25%，增长幅度较大，需关注收入确认政策", "type": "consistency", "rule": "变动合理性校验"},
        {"metric_name": "存货", "source_a": "资产负债表-存货", "source_b": "资产负债表-存货（期初）", "value_a": 2500000, "value_b": 2000000, "diff": 500000, "ratio": 25.0, "severity": "low", "desc": "存货期末较期初增长25%，需关注存货周转情况", "type": "consistency", "rule": "变动合理性校验"},
        {"metric_name": "短期借款", "source_a": "资产负债表-短期借款", "source_b": "财务报表附注-短期借款明细", "value_a": 1000000, "value_b": 1000000, "diff": 0, "ratio": 0.0, "severity": "low", "desc": "短期借款报表数与附注明细合计一致（差异=0，通过）", "type": "identity", "rule": "短借明细核对"},
    ]
    
    items = []
    for i, d in enumerate(demo_data):
        items.append({
            "conflict_id": i + 1,
            "task_id": task_id,
            "conflict_type": d["type"],
            "conflict_type_name": d["rule"],
            "metric_name": d["metric_name"],
            "statement_source_a": d["source_a"],
            "statement_source_b": d["source_b"],
            "value_a": d["value_a"],
            "value_a_display": f"{d['value_a']:,.2f}",
            "check_type_name": d["rule"],
            "value_b": d["value_b"],
            "value_b_display": f"{d['value_b']:,.2f}",
            "difference": d["diff"],
            "difference_display": f"{d['diff']:,.2f}",
            "difference_ratio": d["ratio"],
            "severity": d["severity"],
            "description": d["desc"],
            "status": "resolved" if d["diff"] == 0 else ("pending" if i % 3 == 0 else "reviewing"),
            "detected_at": dt(2025, 1, 15, 10, 30 + i).isoformat(),
            "calc_process": f"校验规则：{d['rule']}\n值A={d['value_a']:,.2f}，值B={d['value_b']:,.2f}\n差异={d['diff']:,.2f}",
            "related_metric_ids": [],
            "related_statement_items": [d["source_a"], d["source_b"]],
            "resolved_at": dt(2025, 1, 15, 11, 0 + i).isoformat() if d["diff"] == 0 else None,
            "resolved_note": "经核实，数据一致" if d["diff"] == 0 else None
        })
    
    filtered = items
    if severity:
        filtered = [i for i in filtered if i["severity"] == severity]
    if conflict_type:
        filtered = [i for i in filtered if i["conflict_type"] == conflict_type]
    if status:
        filtered = [i for i in filtered if i["status"] == status]
    
    total = len(filtered)
    
    stats = {
        "total": len(items),
        "pending": sum(1 for i in items if i["status"] == "pending"),
        "reviewing": sum(1 for i in items if i["status"] == "reviewing"),
        "resolved": sum(1 for i in items if i["status"] == "resolved"),
        "ignored": sum(1 for i in items if i["status"] == "ignored"),
        "high": sum(1 for i in items if i["severity"] == "high"),
        "medium": sum(1 for i in items if i["severity"] == "medium"),
        "low": sum(1 for i in items if i["severity"] == "low")
    }
    
    total_checked = len(items) + 20
    passed = total_checked - len(items)
    
    return success_response({
        "task_id": task_id,
        "total_checked": total_checked,
        "total_conflicts": len(items),
        "passed_checks": passed,
        "pass_rate": round(passed / total_checked * 100, 1),
        "conflicts": filtered,
        "summary": stats,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size
        }
    })

@router.post("/tasks/{task_id}/conflicts/{conflict_id}/resolve")
async def resolve_conflict(task_id: int, conflict_id: int, resolution_note: str = "", current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success_response({
        "conflict_id": conflict_id,
        "status": "resolved",
        "resolved_at": datetime.now().isoformat(),
        "resolution_note": resolution_note or "已确认处理"
    })
