from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import UploadTask, MetricsResult, AuditResult, User
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/analyze", tags=["分析"])

DEMO_METRICS = {
    "task_id": 123,
    "total_metrics": 32,
    "healthy_count": 24,
    "warning_count": 6,
    "poor_count": 2,
    "composite_score": 78,
    "composite_grade": "good",
    "metric_categories": [
        {"category_key": "solvency", "category_name": "偿债能力", "count": 6},
        {"category_key": "profitability", "category_name": "盈利能力", "count": 7},
        {"category_key": "operation", "category_name": "营运效率", "count": 5},
        {"category_key": "growth", "category_name": "成长能力", "count": 5},
        {"category_key": "cashflow", "category_name": "现金流", "count": 4},
        {"category_key": "debt", "category_name": "债务结构", "count": 5},
    ],
    "category_scores": {
        "profitability": {"score": 85, "grade": "excellent", "label": "优秀"},
        "solvency": {"score": 75, "grade": "good", "label": "良好"},
        "operation": {"score": 68, "grade": "normal", "label": "一般"},
        "growth": {"score": 90, "grade": "excellent", "label": "优秀"},
        "cashflow": {"score": 82, "grade": "good", "label": "良好"},
        "debt": {"score": 72, "grade": "good", "label": "良好"},
    },
    "metrics": [
        {"metric_id": 101, "metric_code": "CR", "metric_name": "流动比率", "metric_category": "偿债能力", "metric_category_key": "solvency", "metric_value": 2.1, "metric_unit": "倍", "display_value": "2.10", "trend": 5.0, "trend_direction": "up", "health_status": "good", "health_score": 85},
        {"metric_id": 102, "metric_code": "QR", "metric_name": "速动比率", "metric_category": "偿债能力", "metric_category_key": "solvency", "metric_value": 1.45, "metric_unit": "倍", "display_value": "1.45", "trend": 3.6, "trend_direction": "up", "health_status": "good", "health_score": 80},
        {"metric_id": 103, "metric_code": "CASH_RATIO", "metric_name": "现金比率", "metric_category": "偿债能力", "metric_category_key": "solvency", "metric_value": 0.98, "metric_unit": "倍", "display_value": "0.98", "trend": 12.5, "trend_direction": "up", "health_status": "good", "health_score": 90},
        {"metric_id": 104, "metric_code": "ICR", "metric_name": "利息保障倍数", "metric_category": "偿债能力", "metric_category_key": "solvency", "metric_value": 4.5, "metric_unit": "倍", "display_value": "4.50", "trend": -2.2, "trend_direction": "down", "health_status": "normal", "health_score": 70},
        {"metric_id": 105, "metric_code": "DEBT_RATIO", "metric_name": "资产负债率", "metric_category": "偿债能力", "metric_category_key": "solvency", "metric_value": 55, "metric_unit": "%", "display_value": "55.00%", "trend": -3.0, "trend_direction": "down", "health_status": "good", "health_score": 78},
        {"metric_id": 106, "metric_code": "DEBT_EQUITY", "metric_name": "产权比率", "metric_category": "偿债能力", "metric_category_key": "solvency", "metric_value": 1.22, "metric_unit": "倍", "display_value": "1.22", "trend": -5.4, "trend_direction": "down", "health_status": "good", "health_score": 82},
        {"metric_id": 201, "metric_code": "ROE", "metric_name": "净资产收益率", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 18.5, "metric_unit": "%", "display_value": "18.50%", "trend": 3.3, "trend_direction": "up", "health_status": "good", "health_score": 92},
        {"metric_id": 202, "metric_code": "ROA", "metric_name": "总资产收益率", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 8.2, "metric_unit": "%", "display_value": "8.20%", "trend": 1.5, "trend_direction": "up", "health_status": "good", "health_score": 85},
        {"metric_id": 203, "metric_code": "NPM", "metric_name": "销售净利率", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 12.3, "metric_unit": "%", "display_value": "12.30%", "trend": 1.8, "trend_direction": "up", "health_status": "good", "health_score": 88},
        {"metric_id": 204, "metric_code": "GPM", "metric_name": "销售毛利率", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 35.2, "metric_unit": "%", "display_value": "35.20%", "trend": 2.4, "trend_direction": "up", "health_status": "good", "health_score": 80},
        {"metric_id": 205, "metric_code": "OPEX_RATIO", "metric_name": "期间费用率", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 12.6, "metric_unit": "%", "display_value": "12.60%", "trend": -0.8, "trend_direction": "down", "health_status": "good", "health_score": 85},
        {"metric_id": 206, "metric_code": "EBITDA_M", "metric_name": "EBITDA率", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 18.5, "metric_unit": "%", "display_value": "18.50%", "trend": 2.1, "trend_direction": "up", "health_status": "good", "health_score": 82},
        {"metric_id": 207, "metric_code": "EPS", "metric_name": "每股收益", "metric_category": "盈利能力", "metric_category_key": "profitability", "metric_value": 1.85, "metric_unit": "元/股", "display_value": "1.85", "trend": 15.6, "trend_direction": "up", "health_status": "good", "health_score": 90},
        {"metric_id": 301, "metric_code": "AR_TURNOVER", "metric_name": "应收账款周转率", "metric_category": "营运效率", "metric_category_key": "operation", "metric_value": 8.5, "metric_unit": "次", "display_value": "8.50", "trend": 0.5, "trend_direction": "up", "health_status": "good", "health_score": 78},
        {"metric_id": 302, "metric_code": "AR_DAYS", "metric_name": "应收账款周转天数", "metric_category": "营运效率", "metric_category_key": "operation", "metric_value": 42.4, "metric_unit": "天", "display_value": "42.4", "trend": -2.3, "trend_direction": "down", "health_status": "good", "health_score": 76},
        {"metric_id": 303, "metric_code": "INV_TURNOVER", "metric_name": "存货周转率", "metric_category": "营运效率", "metric_category_key": "operation", "metric_value": 5.2, "metric_unit": "次", "display_value": "5.20", "trend": -0.3, "trend_direction": "down", "health_status": "warning", "health_score": 55},
        {"metric_id": 304, "metric_code": "INV_DAYS", "metric_name": "存货周转天数", "metric_category": "营运效率", "metric_category_key": "operation", "metric_value": 69.2, "metric_unit": "天", "display_value": "69.2", "trend": 4.2, "trend_direction": "up", "health_status": "warning", "health_score": 52},
        {"metric_id": 305, "metric_code": "TAT", "metric_name": "总资产周转率", "metric_category": "营运效率", "metric_category_key": "operation", "metric_value": 0.68, "metric_unit": "次", "display_value": "0.68", "trend": 0.05, "trend_direction": "up", "health_status": "normal", "health_score": 68},
        {"metric_id": 401, "metric_code": "REV_GROWTH", "metric_name": "营业收入增长率", "metric_category": "成长能力", "metric_category_key": "growth", "metric_value": 25.0, "metric_unit": "%", "display_value": "25.00%", "trend": 5.0, "trend_direction": "up", "health_status": "good", "health_score": 95},
        {"metric_id": 402, "metric_code": "NP_GROWTH", "metric_name": "净利润增长率", "metric_category": "成长能力", "metric_category_key": "growth", "metric_value": 32.5, "metric_unit": "%", "display_value": "32.50%", "trend": 8.5, "trend_direction": "up", "health_status": "good", "health_score": 96},
        {"metric_id": 403, "metric_code": "TA_GROWTH", "metric_name": "总资产增长率", "metric_category": "成长能力", "metric_category_key": "growth", "metric_value": 12.0, "metric_unit": "%", "display_value": "12.00%", "trend": 2.0, "trend_direction": "up", "health_status": "good", "health_score": 82},
        {"metric_id": 404, "metric_code": "OP_GROWTH", "metric_name": "营业利润增长率", "metric_category": "成长能力", "metric_category_key": "growth", "metric_value": 28.0, "metric_unit": "%", "display_value": "28.00%", "trend": 6.5, "trend_direction": "up", "health_status": "good", "health_score": 90},
        {"metric_id": 405, "metric_code": "EPS_GROWTH", "metric_name": "每股收益增长率", "metric_category": "成长能力", "metric_category_key": "growth", "metric_value": 15.6, "metric_unit": "%", "display_value": "15.60%", "trend": 3.2, "trend_direction": "up", "health_status": "good", "health_score": 85},
        {"metric_id": 501, "metric_code": "OCF", "metric_name": "经营活动现金流净额", "metric_category": "现金流", "metric_category_key": "cashflow", "metric_value": 450, "metric_unit": "万元", "display_value": "450.00", "trend": 18.4, "trend_direction": "up", "health_status": "good", "health_score": 90},
        {"metric_id": 502, "metric_code": "OCF_NP", "metric_name": "经营现金流/净利润", "metric_category": "现金流", "metric_category_key": "cashflow", "metric_value": 1.22, "metric_unit": "倍", "display_value": "1.22", "trend": 0.05, "trend_direction": "up", "health_status": "good", "health_score": 88},
        {"metric_id": 503, "metric_code": "FCF", "metric_name": "自由现金流", "metric_category": "现金流", "metric_category_key": "cashflow", "metric_value": 280, "metric_unit": "万元", "display_value": "280.00", "trend": 22.0, "trend_direction": "up", "health_status": "good", "health_score": 85},
        {"metric_id": 504, "metric_code": "CASH_RATIO_OP", "metric_name": "现金流动负债比", "metric_category": "现金流", "metric_category_key": "cashflow", "metric_value": 29.6, "metric_unit": "%", "display_value": "29.60%", "trend": 4.2, "trend_direction": "up", "health_status": "good", "health_score": 78},
        {"metric_id": 601, "metric_code": "CURRENT_DEBT_RATIO", "metric_name": "流动负债占比", "metric_category": "债务结构", "metric_category_key": "debt", "metric_value": 55.3, "metric_unit": "%", "display_value": "55.30%", "trend": -2.1, "trend_direction": "down", "health_status": "normal", "health_score": 68},
        {"metric_id": 602, "metric_code": "LONG_DEBT_RATIO", "metric_name": "长期负债占比", "metric_category": "债务结构", "metric_category_key": "debt", "metric_value": 44.7, "metric_unit": "%", "display_value": "44.70%", "trend": 2.1, "trend_direction": "up", "health_status": "normal", "health_score": 70},
        {"metric_id": 603, "metric_code": "FINANCIAL_LEVERAGE", "metric_name": "财务杠杆系数", "metric_category": "债务结构", "metric_category_key": "debt", "metric_value": 1.82, "metric_unit": "倍", "display_value": "1.82", "trend": -0.08, "trend_direction": "down", "health_status": "normal", "health_score": 72},
        {"metric_id": 604, "metric_code": "EQUITY_MULTIPLIER", "metric_name": "权益乘数", "metric_category": "债务结构", "metric_category_key": "debt", "metric_value": 2.22, "metric_unit": "倍", "display_value": "2.22", "trend": -0.15, "trend_direction": "down", "health_status": "good", "health_score": 75},
        {"metric_id": 605, "metric_code": "INT_BURDEN", "metric_name": "利息负担率", "metric_category": "债务结构", "metric_category_key": "debt", "metric_value": 4.2, "metric_unit": "%", "display_value": "4.20%", "trend": 0.3, "trend_direction": "up", "health_status": "good", "health_score": 80},
    ]
}

DEMO_AUDITS = {
    "task_id": 123,
    "summary": {
        "total_rules": 8,
        "passed": 5,
        "warning": 2,
        "failed": 1,
        "skipped": 0,
        "blocking_issues": 0,
    },
    "results": [
        {"audit_id": 3001, "rule_code": "G01", "rule_name": "资产负债表平衡校验", "rule_category": "balance", "check_status": "passed", "severity_level": "info", "expected_value": 5000000, "actual_value": 5000000, "deviation_amount": 0, "deviation_rate": 0, "check_formula": "资产总计 = 负债合计 + 所有者权益合计", "analysis_conclusion": "资产总计 = 负债 + 所有者权益，报表完全平衡", "suggestion": None, "related_items": []},
        {"audit_id": 3002, "rule_code": "G02", "rule_name": "利润表内部平衡校验", "rule_category": "balance", "check_status": "passed", "severity_level": "info", "expected_value": 370000, "actual_value": 370000, "deviation_amount": 0, "deviation_rate": 0, "check_formula": "净利润 = 利润总额 - 所得税费用", "analysis_conclusion": "净利润 = 利润总额 - 所得税，计算准确", "suggestion": None, "related_items": []},
        {"audit_id": 3003, "rule_code": "G03", "rule_name": "未分配利润勾稽校验", "rule_category": "articulation", "check_status": "warning", "severity_level": "medium", "expected_value": 800000, "actual_value": 720000, "deviation_amount": 80000, "deviation_rate": 10.0, "check_formula": "期末未分配利润 = 期初 + 净利润 - 分红 - 提取公积", "analysis_conclusion": "未分配利润期末数与理论值偏差10%，可能存在分红或提取盈余公积未单独列示", "suggestion": "建议检查利润分配科目，确认是否存在利润分配方案；如已实施分红，属于正常情况", "related_items": [1030, 1031]},
        {"audit_id": 3004, "rule_code": "G04", "rule_name": "货币资金与现金流量表勾稽", "rule_category": "articulation", "check_status": "passed", "severity_level": "info", "expected_value": 300000, "actual_value": 300000, "deviation_amount": 0, "deviation_rate": 0, "check_formula": "现金及现金等价物净增加额 = 期末货币资金 - 期初货币资金", "analysis_conclusion": "货币资金变动与现金流量表一致，勾稽关系正确", "suggestion": None, "related_items": []},
        {"audit_id": 3005, "rule_code": "G05", "rule_name": "经营现金流与净利润关系校验", "rule_category": "articulation", "check_status": "passed", "severity_level": "info", "expected_value": None, "actual_value": None, "deviation_amount": 0, "deviation_rate": 0, "check_formula": "经营现金流 ≈ 净利润 + 折旧摊销 - 应收增加 + 存货减少 + 应付增加", "analysis_conclusion": "经营现金流/净利润 = 1.22，大于1，盈利质量优秀", "suggestion": None, "related_items": []},
        {"audit_id": 3006, "rule_code": "G06", "rule_name": "收入与税金匹配校验", "rule_category": "articulation", "check_status": "warning", "severity_level": "mild", "expected_value": None, "actual_value": None, "deviation_amount": 0, "deviation_rate": 3.5, "check_formula": "税金及附加 / 营业收入 比率分析", "analysis_conclusion": "税金及附加占收入比例为3.2%，略低于行业均值3.5%，可能存在合理的税务筹划", "suggestion": "可结合增值税申报表进一步核实，如无异常则属正常情况", "related_items": []},
        {"audit_id": 3007, "rule_code": "G07", "rule_name": "折旧与固定资产匹配校验", "rule_category": "articulation", "check_status": "passed", "severity_level": "info", "expected_value": None, "actual_value": None, "deviation_amount": 0, "deviation_rate": 0, "check_formula": "本年折旧 ≤ 固定资产原值 × 最高折旧率", "analysis_conclusion": "实际折旧率约为8%，处于5%-10%的正常区间内", "suggestion": None, "related_items": []},
        {"audit_id": 3008, "rule_code": "G08", "rule_name": "存货与营业成本匹配校验", "rule_category": "articulation", "check_status": "failed", "severity_level": "medium", "expected_value": None, "actual_value": None, "deviation_amount": 0, "deviation_rate": 13.3, "check_formula": "存货周转率与行业对比", "analysis_conclusion": "存货周转率5.2次，低于行业均值6次约13.3%，存货周转偏慢", "suggestion": "建议关注存货管理效率，分析是否存在滞销库存或备货过多的情况", "related_items": []},
    ]
}

CATEGORY_KEY_MAP = {
    "偿债能力": "solvency",
    "盈利能力": "profitability",
    "营运效率": "operation",
    "成长能力": "growth",
    "现金流": "cashflow",
    "债务结构": "debt",
}

# 评估级别到健康状态的映射（前端统一使用 good/normal/warning/poor）
EVAL_TO_HEALTH_MAP = {
    "excellent": "good",
    "good": "good",
    "normal": "normal",
    "warning": "warning",
    "poor": "poor",
}

# 评估级别到健康分数的映射
EVAL_TO_SCORE_MAP = {
    "excellent": 90,
    "good": 80,
    "normal": 65,
    "warning": 55,
    "poor": 40,
}


def get_health_status(evaluation_level: str = None, health_score: float = None) -> str:
    """根据评估级别或健康分数获取统一的健康状态"""
    if health_score is not None and health_score > 0:
        if health_score >= 80:
            return "good"
        elif health_score >= 60:
            return "normal"
        elif health_score >= 40:
            return "warning"
        else:
            return "poor"
    if evaluation_level:
        return EVAL_TO_HEALTH_MAP.get(evaluation_level, "normal")
    return "normal"


def get_health_score(evaluation_level: str = None, health_score: float = None) -> int:
    """获取统一的健康分数（0-100）"""
    if health_score is not None and health_score > 0:
        return round(min(100, max(0, health_score)))
    if evaluation_level:
        return EVAL_TO_SCORE_MAP.get(evaluation_level, 70)
    return 70


def get_trend_info(yoy_change: float = None) -> tuple:
    """获取趋势方向和变化值"""
    if yoy_change is None or yoy_change == 0:
        return 0, "flat"
    trend = round(float(yoy_change), 2)
    direction = "up" if trend > 0 else "down"
    return trend, direction

@router.get("/tasks/{task_id}/metrics")
async def get_metrics(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    
    metrics = db.query(MetricsResult).filter(
        MetricsResult.task_id == task_id,
        MetricsResult.is_deleted == False
    ).all()
    
    if not metrics:
        if settings.ENABLE_DEMO_DATA:
            data = DEMO_METRICS.copy()
            data["task_id"] = task_id
        else:
            # 根据任务状态给出更具体的提示
            task_status = task.task_status if task else "unknown"
            task_error = task.error_message if task else None
            if task_status == "processing":
                message = f"分析正在进行中（当前阶段：{task.current_stage or '处理中'}），请稍候..."
            elif task_status == "failed":
                message = f"分析失败：{task_error or '未知错误'}，请重新上传文件并启动分析"
            elif task_status == "pending":
                message = "分析尚未开始，请先上传文件并启动分析"
            elif task_status == "completed":
                message = "分析已完成，但未生成指标数据，请联系管理员"
            else:
                message = "暂无指标数据，请先完成文件上传和解析"
            return success_response({
                "task_id": task_id,
                "total_metrics": 0,
                "healthy_count": 0,
                "warning_count": 0,
                "poor_count": 0,
                "composite_score": 0,
                "composite_grade": "none",
                "metric_categories": [],
                "category_scores": {},
                "metrics": [],
                "message": message
            })
    else:
        # 按类别分组
        cat_map = {}
        for m in metrics:
            cat = m.metric_category or "其他"
            if cat not in cat_map:
                cat_map[cat] = []
            cat_map[cat].append(m)
        
        metric_categories = []
        category_scores = {}
        total_healthy = 0
        total_warning = 0
        total_poor = 0
        all_scores = []
        processed_metrics = []
        
        for cat_name, cat_metrics in cat_map.items():
            cat_key = CATEGORY_KEY_MAP.get(cat_name, cat_name)
            cat_scores = []
            
            for m in cat_metrics:
                # 统一计算健康分数
                score = get_health_score(m.evaluation_level, m.health_score)
                cat_scores.append(score)
                all_scores.append(score)
                
                # 统一计算健康状态
                health_status = get_health_status(m.evaluation_level, score)
                
                # 统计健康分布
                if health_status == "good":
                    total_healthy += 1
                elif health_status == "warning":
                    total_warning += 1
                elif health_status == "poor":
                    total_poor += 1
                
                # 统一计算趋势
                trend_val, trend_dir = get_trend_info(m.yoy_change)
                
                # 构建指标数据
                processed_metrics.append({
                    "metric_id": m.id,
                    "metric_code": m.metric_code or "",
                    "metric_name": m.metric_name or m.metric_code or "未命名指标",
                    "metric_category": cat_name,
                    "metric_category_key": cat_key,
                    "metric_value": float(m.metric_value) if m.metric_value is not None else 0,
                    "metric_unit": m.metric_unit or "",
                    "display_value": m.display_value or str(m.metric_value) if m.metric_value is not None else "--",
                    "trend": trend_val,
                    "trend_direction": trend_dir,
                    "health_status": health_status,
                    "health_score": score,
                    "previous_value": float(m.previous_value) if m.previous_value is not None else None,
                    "yoy_change": float(m.yoy_change) if m.yoy_change is not None else None,
                    "is_key_metric": bool(m.is_key_metric) if hasattr(m, 'is_key_metric') else False,
                })
            
            # 计算类别平均分数
            avg_score = sum(cat_scores) / len(cat_scores) if cat_scores else 70
            
            if avg_score >= 85:
                grade, label = "excellent", "优秀"
            elif avg_score >= 70:
                grade, label = "good", "良好"
            elif avg_score >= 60:
                grade, label = "normal", "一般"
            else:
                grade, label = "poor", "较差"
            
            metric_categories.append({
                "category_key": cat_key,
                "category_name": cat_name,
                "count": len(cat_metrics)
            })
            category_scores[cat_key] = {
                "score": round(avg_score),
                "grade": grade,
                "label": label
            }
        
        # 计算综合评分
        composite_score = round(sum(all_scores) / len(all_scores)) if all_scores else 78
        if composite_score >= 85:
            composite_grade = "excellent"
        elif composite_score >= 70:
            composite_grade = "good"
        elif composite_score >= 60:
            composite_grade = "normal"
        else:
            composite_grade = "poor"
        
        data = {
            "task_id": task_id,
            "total_metrics": len(metrics),
            "healthy_count": total_healthy,
            "warning_count": total_warning,
            "poor_count": total_poor,
            "composite_score": composite_score,
            "composite_grade": composite_grade,
            "metric_categories": metric_categories,
            "category_scores": category_scores,
            "metrics": processed_metrics
        }
    
    return success_response(data)

@router.get("/tasks/{task_id}/metrics/{metric_code}")
async def get_metric_detail(task_id: int, metric_code: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 验证任务归属
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    metric = db.query(MetricsResult).filter(
        MetricsResult.task_id == task_id,
        MetricsResult.metric_code == metric_code,
        MetricsResult.is_deleted == False
    ).first()
    
    if metric:
        return success_response({
            "metric_id": metric.id,
            "metric_code": metric.metric_code,
            "metric_name": metric.metric_name,
            "metric_category": metric.metric_category,
            "metric_value": metric.metric_value,
            "metric_unit": metric.metric_unit,
            "display_value": metric.display_value,
            "previous_value": metric.previous_value,
            "yoy_change": metric.yoy_change,
            "health_status": metric.evaluation_level,
            "health_score": metric.health_score,
            "evaluation_text": metric.evaluation_text,
            "formula_desc": metric.formula_desc,
            "calculation_status": metric.calculation_status,
            "is_key_metric": metric.is_key_metric,
            "data_source_info": metric.data_source_info,
            "source_statements": metric.source_statements,
            "source_items_detail": metric.source_items_detail,
            "calculation_method": metric.calculation_method,
            "collected_at": metric.collected_at,
            "responsible_person": metric.responsible_person,
            "data_quality_level": metric.data_quality_level,
            "verification_status": metric.verification_status,
            "verification_note": metric.verification_note,
            "verified_at": metric.verified_at,
            "verified_by": metric.verified_by,
            "data_trace_id": metric.data_trace_id,
        })
    
    if settings.ENABLE_DEMO_DATA:
        for m in DEMO_METRICS["metrics"]:
            if m["metric_code"] == metric_code:
                detail = {
                    **m,
                    "formula": m.get("formula_desc", f"{m['metric_name']}计算公式"),
                    "description": f"{m['metric_name']}是衡量企业{m['metric_category']}的重要指标。",
                    "trend_data": [
                        {"period": "2021", "value": m["metric_value"] * 0.75},
                        {"period": "2022", "value": m["metric_value"] * 0.85},
                        {"period": "2023", "value": m["metric_value"] * 0.92},
                        {"period": "2024", "value": m["metric_value"] * 0.95},
                        {"period": "2025", "value": m["metric_value"]},
                    ],
                    "formula_desc": m.get("formula_desc", f"{m['metric_name']} = ..."),
                    "calculation_process": {
                        "formula": f"{m['metric_name']}计算公式",
                        "input_values": {},
                        "calculation_steps": []
                    },
                    "trend_comparison": {
                        "current": m["metric_value"],
                        "previous": m["metric_value"] * 0.95,
                        "yoy_change": m.get("trend", 0),
                        "industry_avg": m["metric_value"] * 0.8,
                        "evaluation": "表现良好"
                    },
                    "source_citations": [
                        {"citation_id": 1, "citation_no": "[1]", "description": "来源1"},
                        {"citation_id": 2, "citation_no": "[2]", "description": "来源2"},
                    ]
                }
                if metric_code == "ROE":
                    detail["description"] = "净资产收益率（Return on Equity，简称ROE）是净利润与平均股东权益的百分比，是公司税后利润除以净资产得到的百分比率，该指标反映股东权益的收益水平，用以衡量公司运用自有资本的效率。"
                    detail["formula"] = "ROE = 净利润 / 平均净资产 × 100%"
                    detail["formula_desc"] = "ROE = 净利润 / 平均净资产 × 100%"
                return success_response(detail)
    
    raise HTTPException(status_code=404, detail="指标不存在")

@router.get("/tasks/{task_id}/audits")
@router.get("/tasks/{task_id}/audit")
async def get_audits(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 验证任务归属
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    audits = db.query(AuditResult).filter(
        AuditResult.task_id == task_id,
        AuditResult.is_deleted == False
    ).all()
    
    if not audits:
        if settings.ENABLE_DEMO_DATA:
            data = DEMO_AUDITS.copy()
            data["task_id"] = task_id
        else:
            # 根据任务状态给出更具体的提示
            task_status = task.task_status if task else "unknown"
            task_error = task.error_message if task else None
            if task_status == "processing":
                message = f"分析正在进行中（当前阶段：{task.current_stage or '处理中'}），请稍候..."
            elif task_status == "failed":
                message = f"分析失败：{task_error or '未知错误'}，请重新上传文件并启动分析"
            elif task_status == "pending":
                message = "分析尚未开始，请先上传文件并启动分析"
            elif task_status == "completed":
                message = "分析已完成，但未生成审核数据，请联系管理员"
            else:
                message = "暂无审核数据，请先完成文件上传和解析"
            return success_response({
                "task_id": task_id,
                "summary": {
                    "total_rules": 0,
                    "passed": 0,
                    "warning": 0,
                    "failed": 0,
                    "skipped": 0,
                    "blocking_issues": 0,
                },
                "results": [],
                "message": message
            })
    else:
        data = {
            "task_id": task_id,
            "summary": {
                "total_rules": len(audits),
                "passed": sum(1 for a in audits if a.check_status == "passed"),
                "warning": sum(1 for a in audits if a.check_status == "warning"),
                "failed": sum(1 for a in audits if a.check_status == "failed"),
                "skipped": sum(1 for a in audits if a.check_status == "skipped"),
            },
            "results": [{
                "audit_id": a.id,
                "rule_code": a.rule_code,
                "rule_name": a.rule_name,
                "rule_category": a.rule_category,
                "check_status": a.check_status,
                "severity_level": a.severity_level,
                "expected_value": a.expected_value,
                "actual_value": a.actual_value,
                "deviation_amount": a.deviation_amount,
                "deviation_rate": a.deviation_rate,
                "check_formula": a.check_formula,
                "analysis_conclusion": a.analysis_conclusion,
                "suggestion": a.suggestion,
                "related_items": a.related_items
            } for a in audits]
        }
    
    return success_response(data)
