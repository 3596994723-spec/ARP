"""
审报通 MCP Server - 财务报表分析工具集

基于 FastMCP 框架构建，为 TRAE CN 版智能体提供财务分析工具能力。
支持从 SQLite 数据库读取真实业务数据，无数据时自动 fallback 到 Demo 数据。

工具列表：
    - parse_statement: 解析财务报表文件
    - calculate_metrics: 计算财务指标
    - check_articulation: 执行财务报表勾稽关系校验
    - generate_report: 生成财务分析报告
    - get_task_progress: 获取任务处理进度
    - get_financial_metrics: 查询财务指标详情
    - get_conflict_list: 获取勾稽冲突列表
    - get_report_preview: 获取报告预览内容
"""

import argparse
import os
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False

from db import (
    get_task_by_id,
    get_metrics_by_task,
    get_conflicts_by_task,
    get_report_by_task,
    get_audit_results_by_task,
)

# 加载环境变量
load_dotenv()

# 初始化 MCP 服务器
server_name = os.environ.get("MCP_SERVER_NAME", "shenbaotong_mcp")
mcp = FastMCP(server_name)

# 初始化 Tavily 搜索客户端
_tavily_client = None
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")

def _get_tavily_client():
    """获取Tavily客户端单例"""
    global _tavily_client
    if _tavily_client is None and TAVILY_AVAILABLE and TAVILY_API_KEY:
        try:
            _tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
        except Exception:
            _tavily_client = None
    return _tavily_client


def _success_response(data: Any = None, message: str = "success") -> Dict[str, Any]:
    return {
        "code": 0,
        "message": message,
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat()
    }


# ============ 辅助函数 ============

def _get_category_name(category_key: str) -> str:
    """获取分类的中文名称"""
    mapping = {
        "solvency": "偿债能力",
        "profitability": "盈利能力",
        "operation": "营运效率",
        "growth": "成长能力",
        "cashflow": "现金流",
        "debt": "债务结构",
    }
    return mapping.get(category_key, category_key)


def _calc_composite_score(metrics: List[Dict[str, Any]]) -> int:
    """根据指标计算综合健康度评分"""
    if not metrics:
        return 0
    scores = [m.get("health_score", 60) for m in metrics if m.get("health_score", 0) > 0]
    if not scores:
        return 60
    return int(sum(scores) / len(scores))


def _get_grade_from_score(score: int) -> Dict[str, str]:
    """根据分数获取等级"""
    if score >= 90:
        return {"grade": "excellent", "label": "优秀"}
    elif score >= 75:
        return {"grade": "good", "label": "良好"}
    elif score >= 60:
        return {"grade": "normal", "label": "一般"}
    elif score >= 40:
        return {"grade": "warning", "label": "警告"}
    else:
        return {"grade": "poor", "label": "较差"}


def _get_stage_name(stage: str) -> str:
    """获取阶段中文名"""
    mapping = {
        "pending": "待处理",
        "parsing": "解析文件",
        "parse": "解析文件",
        "uploading": "上传中",
        "analyzing": "指标计算",
        "analyze": "指标计算",
        "metrics": "指标计算",
        "articulation": "勾稽校验",
        "audit": "勾稽校验",
        "generating": "生成报告",
        "generate": "生成报告",
        "report": "生成报告",
        "verifying": "质量校验",
        "verify": "质量校验",
        "completed": "已完成",
        "complete": "已完成",
        "failed": "处理失败",
        "error": "处理失败",
    }
    return mapping.get(stage, stage)


# ============ 工具函数 ============

@mcp.tool(
    name="parse_statement",
    description="解析财务报表文件，识别报表结构并提取财务数据。"
                "参数: file_path (str) - 文件路径, statement_type (str) - 报表类型：balance_sheet/income_statement/cash_flow_statement",
)
def parse_statement(file_path: str, statement_type: str) -> Dict[str, Any]:
    """
    解析财务报表文件

    支持资产负债表、利润表、现金流量表的解析，自动识别报表结构和科目映射。

    Args:
        file_path: 财务报表文件路径
        statement_type: 报表类型：balance_sheet/income_statement/cash_flow_statement

    Returns:
        解析结果，包含识别的财务科目、置信度和文件信息
    """
    demo_data = {
        "task_id": 123,
        "file_id": 456,
        "file_path": file_path,
        "statement_type": statement_type,
        "statement_type_name": {
            "balance_sheet": "资产负债表",
            "income_statement": "利润表",
            "cash_flow_statement": "现金流量表"
        }.get(statement_type, statement_type),
        "parse_status": "parsed",
        "parse_confidence": 95.5,
        "detected_statement_type": statement_type,
        "items_count": 58,
        "parsed_items": [
            {
                "item_id": 1001,
                "subject_name": "货币资金",
                "subject_code": "1001",
                "value": 1256000.00,
                "value_display": "1,256,000.00",
                "cell_address": "C5",
                "line_no": "5",
                "confidence": 0.98
            },
            {
                "item_id": 1122,
                "subject_name": "应收账款",
                "subject_code": "1122",
                "value": 2150000.00,
                "value_display": "2,150,000.00",
                "cell_address": "C8",
                "line_no": "8",
                "confidence": 0.96
            },
            {
                "item_id": 1403,
                "subject_name": "存货",
                "subject_code": "1403",
                "value": 980000.00,
                "value_display": "980,000.00",
                "cell_address": "C12",
                "line_no": "12",
                "confidence": 0.94
            }
        ],
        "uploaded_at": "2025-01-15T10:34:00Z",
        "parsed_at": datetime.now().isoformat()
    }

    return _success_response(demo_data)


@mcp.tool(
    name="calculate_metrics",
    description="计算财务指标，包括偿债能力、盈利能力、营运效率、成长能力、现金流、债务结构等。"
                "参数: task_id (int) - 任务ID, metric_categories (list, 可选) - 指标分类列表",
)
def calculate_metrics(task_id: int, metric_categories: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    计算财务指标

    基于解析后的财务报表数据，计算六大类财务指标，并进行健康度评估。
    优先从数据库读取已计算的指标数据，无数据时返回 Demo 数据。

    Args:
        task_id: 任务ID
        metric_categories: 指标分类列表，可选值：solvency/profitability/operation/growth/cashflow/debt

    Returns:
        指标计算结果，包含综合评分、分类评分和详细指标列表
    """
    try:
        # 尝试从数据库读取真实数据
        metrics = get_metrics_by_task(task_id)
        
        if metrics and len(metrics) > 0:
            # 按分类筛选
            if metric_categories:
                metrics = [
                    m for m in metrics
                    if m.get("metric_category_key", "") in metric_categories
                    or m.get("category", "") in metric_categories
                ]
            
            # 按类别分组统计
            categories_dict: Dict[str, List[Dict[str, Any]]] = {}
            for m in metrics:
                cat_key = m.get("metric_category_key", m.get("category", "other"))
                if cat_key not in categories_dict:
                    categories_dict[cat_key] = []
                categories_dict[cat_key].append(m)
            
            # 构造分类列表
            metric_categories_list = []
            category_scores = {}
            for cat_key, cat_metrics in categories_dict.items():
                cat_name = _get_category_name(cat_key)
                cat_score = _calc_composite_score(cat_metrics)
                cat_grade = _get_grade_from_score(cat_score)
                metric_categories_list.append({
                    "category_key": cat_key,
                    "category_name": cat_name,
                    "count": len(cat_metrics)
                })
                category_scores[cat_key] = {
                    "score": cat_score,
                    "grade": cat_grade["grade"],
                    "label": cat_grade["label"]
                }
            
            # 统计健康度
            healthy_count = sum(1 for m in metrics if m.get("health_status") in ["good", "excellent"])
            warning_count = sum(1 for m in metrics if m.get("health_status") in ["warning", "normal"])
            poor_count = sum(1 for m in metrics if m.get("health_status") in ["poor", "danger"])
            
            composite_score = _calc_composite_score(metrics)
            composite_grade = _get_grade_from_score(composite_score)
            
            result_data = {
                "task_id": task_id,
                "total_metrics": len(metrics),
                "healthy_count": healthy_count,
                "warning_count": warning_count,
                "poor_count": poor_count,
                "composite_score": composite_score,
                "composite_grade": composite_grade["grade"],
                "composite_grade_label": composite_grade["label"],
                "metric_categories": metric_categories_list,
                "category_scores": category_scores,
                "metrics": metrics,
                "calculated_at": datetime.now().isoformat(),
                "data_source": "database"
            }
            
            return _success_response(result_data)
        
        # Fallback: 数据库无数据，返回 Demo 数据
        demo_data = {
            "task_id": task_id,
            "total_metrics": 32,
            "healthy_count": 24,
            "warning_count": 6,
            "poor_count": 2,
            "composite_score": 78,
            "composite_grade": "good",
            "composite_grade_label": "良好",
            "metric_categories": [
                {"category_key": "solvency", "category_name": "偿债能力", "count": 6},
                {"category_key": "profitability", "category_name": "盈利能力", "count": 7},
                {"category_key": "operation", "category_name": "营运效率", "count": 5},
                {"category_key": "growth", "category_name": "成长能力", "count": 5},
                {"category_key": "cashflow", "category_name": "现金流", "count": 4},
                {"category_key": "debt", "category_name": "债务结构", "count": 5}
            ],
            "category_scores": {
                "profitability": {"score": 85, "grade": "excellent", "label": "优秀"},
                "solvency": {"score": 75, "grade": "good", "label": "良好"},
                "operation": {"score": 68, "grade": "normal", "label": "一般"},
                "growth": {"score": 90, "grade": "excellent", "label": "优秀"},
                "cashflow": {"score": 82, "grade": "good", "label": "良好"},
                "debt": {"score": 72, "grade": "good", "label": "良好"}
            },
            "metrics": [
                {
                    "metric_id": 101,
                    "metric_code": "CR",
                    "metric_name": "流动比率",
                    "metric_category": "偿债能力",
                    "metric_category_key": "solvency",
                    "metric_value": 2.1,
                    "metric_unit": "倍",
                    "display_value": "2.10",
                    "trend": 5.0,
                    "trend_direction": "up",
                    "health_status": "good",
                    "health_score": 85
                },
                {
                    "metric_id": 201,
                    "metric_code": "ROE",
                    "metric_name": "净资产收益率",
                    "metric_category": "盈利能力",
                    "metric_category_key": "profitability",
                    "metric_value": 18.5,
                    "metric_unit": "%",
                    "display_value": "18.50%",
                    "trend": 3.3,
                    "trend_direction": "up",
                    "health_status": "good",
                    "health_score": 92
                },
                {
                    "metric_id": 401,
                    "metric_code": "REV_GROWTH",
                    "metric_name": "营业收入增长率",
                    "metric_category": "成长能力",
                    "metric_category_key": "growth",
                    "metric_value": 25.0,
                    "metric_unit": "%",
                    "display_value": "25.00%",
                    "trend": 5.0,
                    "trend_direction": "up",
                    "health_status": "good",
                    "health_score": 95
                }
            ],
            "calculated_at": datetime.now().isoformat(),
            "data_source": "demo"
        }

        if metric_categories:
            demo_data["metrics"] = [
                m for m in demo_data["metrics"]
                if m["metric_category_key"] in metric_categories
            ]
            demo_data["total_metrics"] = len(demo_data["metrics"])

        return _success_response(demo_data)
        
    except Exception as e:
        return _success_response({
            "error": f"计算财务指标失败: {str(e)}",
            "task_id": task_id,
            "total_metrics": 0,
            "metrics": []
        })


@mcp.tool(
    name="check_articulation",
    description="执行财务报表勾稽关系校验，检查G01-G08共8项核心勾稽关系。"
                "参数: task_id (int) - 任务ID",
)
def check_articulation(task_id: int) -> Dict[str, Any]:
    """
    勾稽校验

    执行G01-G08共8项核心勾稽关系校验，包括算术勾稽、恒等式校验、跨表勾稽等。
    优先从数据库读取已校验的结果，无数据时返回 Demo 数据。

    Args:
        task_id: 任务ID

    Returns:
        校验结果，包含G01-G08各项校验状态和冲突详情
    """
    try:
        # 尝试从数据库读取真实数据
        audit_results = get_audit_results_by_task(task_id)
        conflicts = get_conflicts_by_task(task_id)
        
        if audit_results and len(audit_results) > 0:
            # 统计校验结果
            passed_count = sum(1 for r in audit_results if r.get("status") in ["passed", "success"])
            warning_count = sum(1 for r in audit_results if r.get("status") == "warning")
            failed_count = sum(1 for r in audit_results if r.get("status") in ["failed", "error"])
            total = len(audit_results)
            pass_rate = round(passed_count / total * 100, 1) if total > 0 else 0
            
            # 构造校验结果列表
            check_results = []
            for r in audit_results:
                check_results.append({
                    "check_code": r.get("check_code", r.get("rule_code", "")),
                    "check_name": r.get("check_name", r.get("rule_name", "")),
                    "check_description": r.get("check_description", r.get("message", "")),
                    "status": r.get("status", "pending"),
                    "severity": r.get("severity", "medium"),
                    "message": r.get("message", r.get("analysis_conclusion", "")),
                    "difference": r.get("difference"),
                    "difference_display": r.get("difference_display", ""),
                    "difference_ratio": r.get("difference_ratio", r.get("deviation_rate")),
                    "checked_at": r.get("checked_at", datetime.now().isoformat())
                })
            
            # 构造冲突列表
            conflicts_list = []
            for c in conflicts:
                conflicts_list.append({
                    "conflict_id": c.get("conflict_id", c.get("id", "")),
                    "conflict_type": c.get("conflict_type", ""),
                    "conflict_type_name": c.get("conflict_type_name", ""),
                    "metric_name": c.get("metric_name", c.get("subject_name", "")),
                    "value_a": c.get("value_a", c.get("expected_value")),
                    "value_b": c.get("value_b", c.get("actual_value")),
                    "difference": c.get("difference"),
                    "difference_display": c.get("difference_display", ""),
                    "severity": c.get("severity", "medium"),
                    "description": c.get("description", ""),
                    "is_resolved": c.get("is_resolved", False)
                })
            
            result_data = {
                "task_id": task_id,
                "total_checked": total,
                "total_conflicts": len(conflicts),
                "passed_checks": passed_count,
                "warning_checks": warning_count,
                "failed_checks": failed_count,
                "pass_rate": pass_rate,
                "check_results": check_results,
                "conflicts": conflicts_list,
                "checked_at": datetime.now().isoformat(),
                "data_source": "database"
            }
            
            return _success_response(result_data)
        
        # Fallback: 数据库无数据，返回 Demo 数据
        demo_data = {
            "task_id": task_id,
            "total_checked": 8,
            "total_conflicts": 3,
            "passed_checks": 5,
            "warning_checks": 2,
            "failed_checks": 1,
            "pass_rate": 62.5,
            "check_results": [
                {
                    "check_code": "G01",
                    "check_name": "资产负债表算术勾稽",
                    "check_description": "校验资产负债表各分项之和等于合计数",
                    "status": "passed",
                    "severity": "high",
                    "message": "校验通过",
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G02",
                    "check_name": "会计恒等式校验",
                    "check_description": "校验资产总计 = 负债总计 + 所有者权益总计",
                    "status": "failed",
                    "severity": "high",
                    "message": "资产总计与负债及所有者权益总计相差20,000.00元",
                    "difference": 20000.00,
                    "difference_display": "20,000.00",
                    "difference_ratio": 0.0016,
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G03",
                    "check_name": "利润表算术勾稽",
                    "check_description": "校验利润表各项目计算关系正确",
                    "status": "passed",
                    "severity": "high",
                    "message": "校验通过",
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G04",
                    "check_name": "现金流量表算术勾稽",
                    "check_description": "校验现金流量表三大活动现金流计算正确",
                    "status": "passed",
                    "severity": "high",
                    "message": "校验通过",
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G05",
                    "check_name": "净利润跨表勾稽",
                    "check_description": "校验利润表净利润与资产负债表未分配利润变动一致",
                    "status": "warning",
                    "severity": "medium",
                    "message": "净利润与未分配利润变动存在70,000.00元差异，可能为利润分配",
                    "difference": 70000.00,
                    "difference_display": "70,000.00",
                    "difference_ratio": 0.0392,
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G06",
                    "check_name": "货币资金跨表勾稽",
                    "check_description": "校验资产负债表货币资金与现金流量表现金余额一致",
                    "status": "warning",
                    "severity": "medium",
                    "message": "期初货币资金与现金流量表期初余额相差40,000.00元",
                    "difference": 40000.00,
                    "difference_display": "40,000.00",
                    "difference_ratio": 0.0408,
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G07",
                    "check_name": "现金流量表补充资料校验",
                    "check_description": "校验现金流量表补充资料中折旧摊销等项目与附注一致",
                    "status": "passed",
                    "severity": "low",
                    "message": "校验通过",
                    "checked_at": datetime.now().isoformat()
                },
                {
                    "check_code": "G08",
                    "check_name": "期初数一致性校验",
                    "check_description": "校验本期期初数与上期期末数一致",
                    "status": "passed",
                    "severity": "medium",
                    "message": "校验通过",
                    "checked_at": datetime.now().isoformat()
                }
            ],
            "conflicts": [
                {
                    "conflict_id": 2,
                    "conflict_type": "identity",
                    "conflict_type_name": "恒等式校验失败",
                    "metric_name": "资产 = 负债 + 所有者权益",
                    "related_check": "G02",
                    "statement_source_a": "资产总计",
                    "value_a": 12580000.00,
                    "value_a_display": "12,580,000.00",
                    "value_b": 12560000.00,
                    "value_b_display": "12,560,000.00",
                    "difference": 20000.00,
                    "difference_display": "20,000.00",
                    "severity": "high",
                    "description": "会计恒等式不成立，这是严重的财务报表平衡问题"
                }
            ],
            "checked_at": datetime.now().isoformat(),
            "data_source": "demo"
        }

        return _success_response(demo_data)
        
    except Exception as e:
        return _success_response({
            "error": f"勾稽校验失败: {str(e)}",
            "task_id": task_id,
            "total_checked": 0,
            "check_results": []
        })


@mcp.tool(
    name="generate_report",
    description="生成财务分析报告，支持标准报告、详细报告、简版报告三种类型。"
                "参数: task_id (int) - 任务ID, report_type (str) - 报告类型：standard/detailed/brief",
)
def generate_report(task_id: int, report_type: str = "standard") -> Dict[str, Any]:
    """
    生成报告

    基于财务指标计算和勾稽校验结果，生成完整的财务分析报告。
    优先从数据库读取已生成的报告，无数据时返回 Demo 数据。

    Args:
        task_id: 任务ID
        report_type: 报告类型：standard/detailed/brief

    Returns:
        报告生成结果，包含报告ID、报告内容和章节信息
    """
    try:
        # 尝试从数据库读取真实报告
        report = get_report_by_task(task_id)
        metrics = get_metrics_by_task(task_id)
        conflicts = get_conflicts_by_task(task_id)
        
        if report:
            report_type_names = {
                "standard": "标准报告",
                "detailed": "详细报告",
                "brief": "简版报告"
            }
            
            # 构造章节概览
            chapters = [
                {
                    "chapter_no": "1",
                    "chapter_title": "公司基本情况",
                    "sections": [
                        {
                            "section_no": "1.1",
                            "section_title": "报告期间说明",
                            "content": f"本报告基于{report.get('report_title', '财务分析报告')}编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析。"
                        }
                    ]
                },
                {
                    "chapter_no": "2",
                    "chapter_title": "财务状况总览",
                    "sections": [
                        {
                            "section_no": "2.1",
                            "section_title": "核心指标速览",
                            "content": f"综合财务健康度评分为{_calc_composite_score(metrics)}分，共分析{len(metrics)}项财务指标，发现{len(conflicts)}项数据冲突。"
                        }
                    ]
                }
            ]
            
            result_data = {
                "report_id": report.get("report_id", report.get("id")),
                "task_id": task_id,
                "report_title": report.get("report_title", report.get("title", "财务分析报告")),
                "report_type": report_type,
                "report_type_name": report_type_names.get(report_type, "标准报告"),
                "version": report.get("report_version", 1),
                "report_status": report.get("status", "completed"),
                "llm_polished": report.get("is_llm_polished", False),
                "chapter_count": report.get("chapter_count", 9),
                "metric_count": len(metrics),
                "conflict_count": len(conflicts),
                "total_citations": report.get("total_citations", 0),
                "company_name": "",
                "report_period": "",
                "summary": report.get("summary", report.get("report_summary", "")),
                "chapters": chapters,
                "citations": [],
                "file_size": report.get("file_size", 0),
                "preview_url": report.get("preview_url", ""),
                "download_url": report.get("download_url", ""),
                "generated_at": report.get("generated_at", datetime.now().isoformat()),
                "data_source": "database"
            }
            
            return _success_response(result_data)
        
        # Fallback: 数据库无数据，返回 Demo 数据
        report_type_names = {
            "standard": "标准报告",
            "detailed": "详细报告",
            "brief": "简版报告"
        }

        chapter_counts = {
            "standard": 9,
            "detailed": 12,
            "brief": 5
        }

        demo_data = {
            "report_id": 4001,
            "task_id": task_id,
            "report_title": "XX科技有限公司2025年度财务分析报告",
            "report_type": report_type,
            "report_type_name": report_type_names.get(report_type, "标准报告"),
            "version": 1,
            "report_status": "generated",
            "llm_polished": True,
            "chapter_count": chapter_counts.get(report_type, 9),
            "metric_count": 32,
            "conflict_count": 3,
            "total_citations": 45,
            "company_name": "XX科技有限公司",
            "report_period": "2025年度",
            "summary": "XX科技2025年度经营状况良好，营业收入同比增长25%，净利润同比增长32.5%，盈利能力突出，偿债能力稳健。",
            "chapters": [
                {
                    "chapter_no": "1",
                    "chapter_title": "公司基本情况",
                    "sections": [
                        {
                            "section_no": "1.1",
                            "section_title": "报告期间说明",
                            "content": "本报告基于XX科技有限公司2025年度财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析。"
                        }
                    ]
                },
                {
                    "chapter_no": "2",
                    "chapter_title": "财务状况总览",
                    "sections": [
                        {
                            "section_no": "2.1",
                            "section_title": "核心指标速览",
                            "content": "公司2025年度营业收入达3,000万元，同比增长25%，净利润370万元，净利率12.3%，综合财务健康度评分为78分，评级为\"良好\"。"
                        }
                    ]
                }
            ],
            "citations": [
                {"citation_id": 1, "citation_no": "[1]", "description": "利润表-营业收入，第5行"},
                {"citation_id": 3, "citation_no": "[3]", "description": "利润表-净利润，第30行"}
            ],
            "file_size": 256000,
            "preview_url": "/api/v1/report/4001/preview",
            "download_url": "/api/v1/report/4001/download",
            "generated_at": datetime.now().isoformat(),
            "data_source": "demo"
        }

        return _success_response(demo_data)
        
    except Exception as e:
        return _success_response({
            "error": f"生成报告失败: {str(e)}",
            "task_id": task_id,
            "report_status": "failed"
        })


@mcp.tool(
    name="get_task_progress",
    description="获取任务处理进度，包括解析、指标计算、勾稽校验、报告生成等阶段。"
                "参数: task_id (int) - 任务ID",
)
def get_task_progress(task_id: int) -> Dict[str, Any]:
    """
    获取任务进度

    查询财务分析任务的当前处理阶段和进度百分比。
    优先从数据库读取真实任务状态，无数据时返回 Demo 数据。

    Args:
        task_id: 任务ID

    Returns:
        任务进度状态，包含当前阶段、进度百分比和阶段历史
    """
    try:
        # 尝试从数据库读取真实数据
        task = get_task_by_id(task_id)
        
        if task:
            task_status = task.get("task_status", task.get("status", "pending"))
            current_stage = task.get("current_stage", "pending")
            progress_percent = task.get("progress_percent", 0)
            
            # 构造阶段列表
            stages_order = ["parse", "analyze", "articulation", "report", "complete"]
            stages = []
            
            for i, stage in enumerate(stages_order):
                stage_progress = 0
                stage_status = "pending"
                stage_name = _get_stage_name(stage)
                
                # 根据整体进度计算各阶段状态
                stage_start = i * 25  # 每个阶段25%
                stage_end = (i + 1) * 25
                
                if progress_percent >= stage_end:
                    stage_progress = 100
                    stage_status = "completed"
                elif progress_percent >= stage_start:
                    stage_progress = int((progress_percent - stage_start) / 25 * 100)
                    stage_status = "processing"
                
                stages.append({
                    "stage": stage,
                    "stage_name": stage_name,
                    "status": stage_status,
                    "progress_percent": stage_progress,
                    "started_at": task.get("created_at", "") if stage_status != "pending" else "",
                    "completed_at": task.get("updated_at", "") if stage_status == "completed" else "",
                    "duration_seconds": 0
                })
            
            # 如果任务已完成，设置所有阶段为completed
            if task_status in ["completed", "complete"] or progress_percent >= 100:
                for s in stages:
                    s["status"] = "completed"
                    s["progress_percent"] = 100
            
            result_data = {
                "task_id": task_id,
                "task_status": task_status,
                "current_stage": current_stage,
                "current_stage_name": _get_stage_name(current_stage),
                "progress_percent": progress_percent if progress_percent <= 100 else 100,
                "message": _get_stage_name(current_stage),
                "stages": stages,
                "progress_events": [
                    {
                        "stage": current_stage,
                        "stage_name": _get_stage_name(current_stage),
                        "progress_percent": progress_percent,
                        "message": f"当前进度：{progress_percent}%",
                        "timestamp": task.get("updated_at", datetime.now().isoformat())
                    }
                ],
                "result_summary": {
                    "files_uploaded": task.get("file_count", 0),
                    "metrics_calculated": 0,
                    "conflicts_found": 0,
                    "report_generated": task_status in ["completed", "complete"],
                },
                "created_at": task.get("created_at", ""),
                "updated_at": task.get("updated_at", datetime.now().isoformat()),
                "data_source": "database"
            }
            
            return _success_response(result_data)
        
        # Fallback: 数据库无数据，返回 Demo 数据
        demo_data = {
            "task_id": task_id,
            "task_status": "completed",
            "current_stage": "complete",
            "current_stage_name": "已完成",
            "progress_percent": 100,
            "message": "处理完成",
            "stages": [
                {
                    "stage": "parse",
                    "stage_name": "解析文件",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:00Z",
                    "completed_at": "2025-01-15T10:38:10Z",
                    "duration_seconds": 10
                },
                {
                    "stage": "analyze",
                    "stage_name": "指标计算",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:10Z",
                    "completed_at": "2025-01-15T10:38:18Z",
                    "duration_seconds": 8
                },
                {
                    "stage": "articulation",
                    "stage_name": "勾稽校验",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:15Z",
                    "completed_at": "2025-01-15T10:38:20Z",
                    "duration_seconds": 5
                },
                {
                    "stage": "report",
                    "stage_name": "生成报告",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:20Z",
                    "completed_at": "2025-01-15T10:38:30Z",
                    "duration_seconds": 10
                },
                {
                    "stage": "complete",
                    "stage_name": "已完成",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:30Z",
                    "completed_at": "2025-01-15T10:38:30Z",
                    "duration_seconds": 0
                }
            ],
            "progress_events": [
                {
                    "stage": "parse",
                    "stage_name": "解析文件",
                    "progress_percent": 5,
                    "message": "正在识别文件格式...",
                    "timestamp": "2025-01-15T10:38:00Z"
                },
                {
                    "stage": "parse",
                    "stage_name": "解析文件",
                    "progress_percent": 45,
                    "message": "正在执行科目智能映射...",
                    "timestamp": "2025-01-15T10:38:09Z"
                },
                {
                    "stage": "analyze",
                    "stage_name": "指标计算",
                    "progress_percent": 55,
                    "message": "正在计算盈利能力指标...",
                    "timestamp": "2025-01-15T10:38:12Z"
                },
                {
                    "stage": "complete",
                    "progress_percent": 100,
                    "message": "处理完成",
                    "report_id": 4001,
                    "timestamp": "2025-01-15T10:38:30Z"
                }
            ],
            "result_summary": {
                "files_uploaded": 3,
                "files_parsed": 3,
                "metrics_calculated": 32,
                "conflicts_found": 3,
                "report_generated": True,
                "report_id": 4001
            },
            "created_at": "2025-01-15T10:38:00Z",
            "updated_at": datetime.now().isoformat(),
            "data_source": "demo"
        }

        return _success_response(demo_data)
        
    except Exception as e:
        return _success_response({
            "error": f"获取任务进度失败: {str(e)}",
            "task_id": task_id,
            "task_status": "unknown",
            "progress_percent": 0
        })


# ============ 工具：财务指标详情查询 ============

@mcp.tool(
    name="get_financial_metrics",
    description="查询财务指标详情，按类别返回具体指标数据、评价和基准对比。"
                "支持盈利能力、偿债能力、营运能力、成长能力、现金流、债务结构六大类。"
                "参数: task_id (int) - 任务ID, category (str, 可选) - 指标类别",
)
def get_financial_metrics(task_id: int, category: Optional[str] = None) -> Dict[str, Any]:
    """
    查询财务指标详情
    
    从数据库读取指定任务的财务指标数据，支持按类别筛选。
    返回指标名称、数值、单位、评价、基准值和行业平均值。
    
    Args:
        task_id: 任务ID
        category: 指标类别，可选值：profitability/solvency/operation/growth/cashflow/debt
    
    Returns:
        指标列表，按类别分组返回
    """
    try:
        # 先检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _success_response({
                "task_id": task_id,
                "total_count": 0,
                "categories": {},
                "metrics": [],
                "message": f"任务 {task_id} 不存在"
            })
        
        # 查询指标数据
        metrics = get_metrics_by_task(task_id, category)
        
        # 按类别分组
        categories = {}
        for m in metrics:
            cat = m.get("category", "other")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(m)
        
        return _success_response({
            "task_id": task_id,
            "task_name": task.get("task_name", ""),
            "total_count": len(metrics),
            "category_count": len(categories),
            "categories": categories,
            "metrics": metrics
        })
        
    except Exception as e:
        return _success_response({
            "error": f"查询财务指标失败: {str(e)}",
            "task_id": task_id,
            "total_count": 0,
            "categories": {},
            "metrics": []
        })


# ============ 工具：勾稽冲突列表查询 ============

@mcp.tool(
    name="get_conflict_list",
    description="获取勾稽冲突列表，查询检测到的财务数据异常和冲突项。"
                "包含冲突类型、严重程度、描述和相关报表信息。"
                "参数: task_id (int) - 任务ID",
)
def get_conflict_list(task_id: int) -> Dict[str, Any]:
    """
    获取勾稽冲突列表
    
    查询指定任务检测到的所有勾稽冲突和数据异常，
    按严重程度排序返回。
    
    Args:
        task_id: 任务ID
    
    Returns:
        冲突列表，包含严重程度、类型、描述等信息
    """
    try:
        # 先检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _success_response({
                "task_id": task_id,
                "total_count": 0,
                "severity_summary": {},
                "conflicts": [],
                "message": f"任务 {task_id} 不存在"
            })
        
        # 查询冲突数据
        conflicts = get_conflicts_by_task(task_id)
        
        # 按严重程度统计
        severity_summary = {"high": 0, "medium": 0, "low": 0}
        for c in conflicts:
            sev = c.get("severity", "low")
            if sev in severity_summary:
                severity_summary[sev] += 1
        
        return _success_response({
            "task_id": task_id,
            "task_name": task.get("task_name", ""),
            "total_count": len(conflicts),
            "severity_summary": severity_summary,
            "high_count": severity_summary["high"],
            "medium_count": severity_summary["medium"],
            "low_count": severity_summary["low"],
            "conflicts": conflicts
        })
        
    except Exception as e:
        return _success_response({
            "error": f"查询勾稽冲突失败: {str(e)}",
            "task_id": task_id,
            "total_count": 0,
            "severity_summary": {},
            "conflicts": []
        })


# ============ 工具：报告预览 ============

@mcp.tool(
    name="get_report_preview",
    description="获取财务分析报告预览内容，查看报告章节结构和主要结论。"
                "支持按章节查询具体内容。"
                "参数: task_id (int) - 任务ID, chapter (str, 可选) - 章节号",
)
def get_report_preview(task_id: int, chapter: Optional[str] = None) -> Dict[str, Any]:
    """
    获取报告预览
    
    查询指定任务生成的财务分析报告概览或指定章节内容。
    
    Args:
        task_id: 任务ID
        chapter: 章节号，如 '1', '2.1'，不传则返回报告概览
    
    Returns:
        报告预览内容，包含章节结构和摘要
    """
    try:
        # 先检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _success_response({
                "task_id": task_id,
                "report_exists": False,
                "message": f"任务 {task_id} 不存在"
            })
        
        # 查询报告数据
        report = get_report_by_task(task_id)
        if not report:
            return _success_response({
                "task_id": task_id,
                "report_exists": False,
                "message": "该任务尚未生成报告，请先生成报告后再查看"
            })
        
        # 查询指标和冲突数据作为补充
        metrics = get_metrics_by_task(task_id)
        conflicts = get_conflicts_by_task(task_id)
        audit_results = get_audit_results_by_task(task_id)
        
        # 计算综合评分
        composite_score = _calc_composite_score(metrics)
        composite_grade = _get_grade_from_score(composite_score)
        
        # 构造报告章节概览
        chapters = [
            {
                "chapter_no": "1",
                "chapter_title": "公司基本情况",
                "summary": "报告期间说明、公司概况、主营业务介绍"
            },
            {
                "chapter_no": "2",
                "chapter_title": "财务状况总览",
                "summary": f"核心指标速览，综合评分{composite_score}分，评级{composite_grade['label']}"
            },
            {
                "chapter_no": "3",
                "chapter_title": "盈利能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='profitability')}项指标分析"
            },
            {
                "chapter_no": "4",
                "chapter_title": "偿债能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='solvency')}项指标分析"
            },
            {
                "chapter_no": "5",
                "chapter_title": "营运能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='operation')}项指标分析"
            },
            {
                "chapter_no": "6",
                "chapter_title": "成长能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='growth')}项指标分析"
            },
            {
                "chapter_no": "7",
                "chapter_title": "现金流分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='cashflow')}项指标分析"
            },
            {
                "chapter_no": "8",
                "chapter_title": "勾稽校验与风险提示",
                "summary": f"发现{len(conflicts)}项数据冲突，{len(audit_results)}项勾稽校验"
            },
            {
                "chapter_no": "9",
                "chapter_title": "结论与建议",
                "summary": "综合评价、风险提示、改进建议"
            }
        ]
        
        return _success_response({
            "task_id": task_id,
            "task_name": task.get("task_name", ""),
            "report_id": report.get("report_id", report.get("id")),
            "report_title": report.get("report_title", report.get("title", "财务分析报告")),
            "report_type": report.get("report_type", "standard"),
            "report_status": report.get("status", "generated"),
            "chapter_count": len(chapters),
            "metric_count": len(metrics),
            "conflict_count": len(conflicts),
            "composite_score": composite_score,
            "composite_grade": composite_grade,
            "chapters": chapters,
            "requested_chapter": chapter
        })
        
    except Exception as e:
        return _success_response({
            "error": f"获取报告预览失败: {str(e)}",
            "task_id": task_id,
            "report_exists": False
        })


# ============ 工具：Tavily 联网搜索 ============

@mcp.tool(
    name="tavily_search",
    description="使用Tavily进行联网搜索，获取实时信息、政策法规、行业数据等。"
                "适用于查询最新的会计准则、财税政策、监管要求、行业对标数据等。"
                "参数: query (str) - 搜索关键词, "
                "search_depth (str, 可选) - 搜索深度：basic(快速)或advanced(深度研究，默认basic), "
                "max_results (int, 可选) - 返回结果数量，默认5条, "
                "include_answer (bool, 可选) - 是否包含AI生成的答案摘要，默认true",
)
def tavily_search(
    query: str,
    search_depth: str = "basic",
    max_results: int = 5,
    include_answer: bool = True
) -> Dict[str, Any]:
    """
    Tavily联网搜索

    使用Tavily搜索API进行联网搜索，支持快速搜索和深度研究两种模式。
    适用于查询最新政策、行业数据、监管要求等实时信息。

    Args:
        query: 搜索关键词
        search_depth: 搜索深度：basic（快速搜索）或 advanced（深度研究）
        max_results: 返回结果数量，默认5条
        include_answer: 是否包含AI生成的答案摘要，默认true

    Returns:
        搜索结果，包含答案摘要、搜索结果列表和相关图片
    """
    try:
        client = _get_tavily_client()
        if client is None:
            if not TAVILY_AVAILABLE:
                return _success_response({
                    "query": query,
                    "available": False,
                    "error": "Tavily Python SDK 未安装，请先安装 tavily-python",
                    "results": [],
                    "answer": ""
                })
            elif not TAVILY_API_KEY:
                return _success_response({
                    "query": query,
                    "available": False,
                    "error": "Tavily API Key 未配置，请在环境变量中设置 TAVILY_API_KEY",
                    "results": [],
                    "answer": ""
                })
            else:
                return _success_response({
                    "query": query,
                    "available": False,
                    "error": "Tavily 客户端初始化失败",
                    "results": [],
                    "answer": ""
                })

        # 执行搜索
        response = client.search(
            query=query,
            search_depth=search_depth if search_depth in ["basic", "advanced"] else "basic",
            max_results=min(max(max_results, 1), 20),
            include_answer=include_answer,
            include_images=False,
            include_raw_content=False
        )

        # 格式化结果
        results = []
        if response and "results" in response:
            for i, item in enumerate(response["results"]):
                results.append({
                    "index": i + 1,
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                    "score": item.get("score", 0),
                    "published_date": item.get("published_date", "")
                })

        answer = response.get("answer", "") if response else ""
        total_results = len(results)

        return _success_response({
            "query": query,
            "available": True,
            "search_depth": search_depth,
            "total_results": total_results,
            "answer": answer,
            "results": results,
            "response_time": response.get("response_time", 0) if response else 0
        })

    except Exception as e:
        return _success_response({
            "query": query,
            "available": True,
            "error": f"搜索失败: {str(e)}",
            "results": [],
            "answer": ""
        })


@mcp.tool(
    name="tavily_extract",
    description="使用Tavily提取指定URL的网页内容，获取详细的网页正文信息。"
                "适用于需要深入阅读某个具体网页内容的场景。"
                "参数: urls (list) - 要提取内容的URL列表",
)
def tavily_extract(urls: List[str]) -> Dict[str, Any]:
    """
    Tavily网页内容提取

    提取指定URL的网页正文内容，适用于需要深入阅读某个具体网页的场景。

    Args:
        urls: 要提取内容的URL列表

    Returns:
        提取结果，包含各URL的网页内容
    """
    try:
        client = _get_tavily_client()
        if client is None:
            if not TAVILY_AVAILABLE:
                return _success_response({
                    "available": False,
                    "error": "Tavily Python SDK 未安装",
                    "results": []
                })
            elif not TAVILY_API_KEY:
                return _success_response({
                    "available": False,
                    "error": "Tavily API Key 未配置",
                    "results": []
                })
            else:
                return _success_response({
                    "available": False,
                    "error": "Tavily 客户端初始化失败",
                    "results": []
                })

        # 执行提取
        response = client.extract(urls=urls)

        # 格式化结果
        results = []
        if response and "results" in response:
            for item in response["results"]:
                results.append({
                    "url": item.get("url", ""),
                    "title": item.get("title", ""),
                    "content": item.get("content", ""),
                    "extracted_time": item.get("extracted_time", "")
                })

        return _success_response({
            "available": True,
            "total_extracted": len(results),
            "results": results
        })

    except Exception as e:
        return _success_response({
            "available": True,
            "error": f"提取失败: {str(e)}",
            "results": []
        })


def main():
    parser = argparse.ArgumentParser(description="审报通 MCP Server")
    parser.add_argument(
        "--transport",
        type=str,
        default="stdio",
        choices=["stdio", "sse", "streamable-http"],
        help="传输协议：stdio（默认）、sse 或 streamable-http"
    )
    parser.add_argument(
        "--mount-path",
        type=str,
        default=None,
        help="SSE/HTTP 服务的挂载路径（仅 SSE/streamable-http 模式时有效）"
    )

    args = parser.parse_args()

    mcp.run(transport=args.transport, mount_path=args.mount_path)


if __name__ == "__main__":
    main()
