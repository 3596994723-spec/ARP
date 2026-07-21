"""
申报通 MCP Server - 财务报表分析工具集
"""

import argparse
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP


mcp = FastMCP("shenbaotong_mcp")


class ParseStatementParams(BaseModel):
    file_path: str = Field(..., description="财务报表文件路径")
    statement_type: str = Field(..., description="报表类型：balance_sheet/income_statement/cash_flow_statement")


class CalculateMetricsParams(BaseModel):
    task_id: int = Field(..., description="任务ID")
    metric_categories: Optional[List[str]] = Field(
        default=None,
        description="指标分类列表：solvency/profitability/operation/growth/cashflow/debt"
    )


class CheckArticulationParams(BaseModel):
    task_id: int = Field(..., description="任务ID")


class GenerateReportParams(BaseModel):
    task_id: int = Field(..., description="任务ID")
    report_type: str = Field(..., description="报告类型：standard/detailed/brief")


class GetTaskProgressParams(BaseModel):
    task_id: int = Field(..., description="任务ID")


def _success_response(data: Any = None, message: str = "success") -> Dict[str, Any]:
    return {
        "code": 0,
        "message": message,
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat()
    }


@mcp.tool(
    name="parse_statement",
    description="解析财务报表文件，识别报表结构并提取财务数据",
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True
    }
)
def parse_statement(params: ParseStatementParams) -> Dict[str, Any]:
    """
    解析财务报表文件

    支持资产负债表、利润表、现金流量表的解析，自动识别报表结构和科目映射。

    Args:
        params: 解析参数，包含文件路径和报表类型

    Returns:
        解析结果，包含识别的财务科目、置信度和文件信息
    """
    # TODO: 实现实际的财务报表解析逻辑
    # 1. 读取Excel/CSV文件
    # 2. 识别报表结构和表头
    # 3. 执行科目智能映射
    # 4. 提取财务数据并标准化

    demo_data = {
        "task_id": 123,
        "file_id": 456,
        "file_path": params.file_path,
        "statement_type": params.statement_type,
        "statement_type_name": {
            "balance_sheet": "资产负债表",
            "income_statement": "利润表",
            "cash_flow_statement": "现金流量表"
        }.get(params.statement_type, params.statement_type),
        "parse_status": "parsed",
        "parse_confidence": 95.5,
        "detected_statement_type": params.statement_type,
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
    description="计算财务指标，包括偿债能力、盈利能力、营运效率、成长能力、现金流、债务结构等",
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True
    }
)
def calculate_metrics(params: CalculateMetricsParams) -> Dict[str, Any]:
    """
    计算财务指标

    基于解析后的财务报表数据，计算六大类财务指标，并进行健康度评估。

    Args:
        params: 计算参数，包含任务ID和可选的指标分类

    Returns:
        指标计算结果，包含综合评分、分类评分和详细指标列表
    """
    # TODO: 实现实际的财务指标计算逻辑
    # 1. 从数据库获取解析后的财务数据
    # 2. 按分类计算各项财务指标
    # 3. 进行健康度评分和趋势分析
    # 4. 生成指标详情和计算过程

    demo_data = {
        "task_id": params.task_id,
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
        "calculated_at": datetime.now().isoformat()
    }

    if params.metric_categories:
        demo_data["metrics"] = [
            m for m in demo_data["metrics"]
            if m["metric_category_key"] in params.metric_categories
        ]
        demo_data["total_metrics"] = len(demo_data["metrics"])

    return _success_response(demo_data)


@mcp.tool(
    name="check_articulation",
    description="执行财务报表勾稽关系校验，检查G01-G08共8项核心勾稽关系",
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True
    }
)
def check_articulation(params: CheckArticulationParams) -> Dict[str, Any]:
    """
    勾稽校验

    执行G01-G08共8项核心勾稽关系校验，包括算术勾稽、恒等式校验、跨表勾稽等。

    Args:
        params: 校验参数，包含任务ID

    Returns:
        校验结果，包含G01-G08各项校验状态和冲突详情
    """
    # TODO: 实现实际的勾稽关系校验逻辑
    # 1. 执行G01: 资产负债表算术校验
    # 2. 执行G02: 会计恒等式校验 (资产=负债+所有者权益)
    # 3. 执行G03: 利润表算术校验
    # 4. 执行G04: 现金流量表算术校验
    # 5. 执行G05: 净利润跨表勾稽 (利润表 vs 资产负债表未分配利润)
    # 6. 执行G06: 货币资金跨表勾稽 (资产负债表 vs 现金流量表)
    # 7. 执行G07: 现金流量表补充资料校验
    # 8. 执行G08: 期初数一致性校验

    demo_data = {
        "task_id": params.task_id,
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
        "checked_at": datetime.now().isoformat()
    }

    return _success_response(demo_data)


@mcp.tool(
    name="generate_report",
    description="生成财务分析报告，支持标准报告、详细报告、简版报告三种类型",
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False
    }
)
def generate_report(params: GenerateReportParams) -> Dict[str, Any]:
    """
    生成报告

    基于财务指标计算和勾稽校验结果，生成完整的财务分析报告。

    Args:
        params: 报告生成参数，包含任务ID和报告类型

    Returns:
        报告生成结果，包含报告ID、报告内容和章节信息
    """
    # TODO: 实现实际的报告生成逻辑
    # 1. 整合财务指标和勾稽校验结果
    # 2. 使用LLM生成各章节分析内容
    # 3. 添加数据溯源引用
    # 4. 生成PDF/Word格式报告
    # 5. 优化报告文字表述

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
        "task_id": params.task_id,
        "report_title": "XX科技有限公司2025年度财务分析报告",
        "report_type": params.report_type,
        "report_type_name": report_type_names.get(params.report_type, "标准报告"),
        "version": 1,
        "report_status": "generated",
        "llm_polished": True,
        "chapter_count": chapter_counts.get(params.report_type, 9),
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
        "preview_url": f"/api/v1/report/4001/preview",
        "download_url": f"/api/v1/report/4001/download",
        "generated_at": datetime.now().isoformat()
    }

    return _success_response(demo_data)


@mcp.tool(
    name="get_task_progress",
    description="获取任务处理进度，包括解析、指标计算、勾稽校验、报告生成等阶段",
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True
    }
)
def get_task_progress(params: GetTaskProgressParams) -> Dict[str, Any]:
    """
    获取任务进度

    查询财务分析任务的当前处理阶段和进度百分比。

    Args:
        params: 查询参数，包含任务ID

    Returns:
        任务进度状态，包含当前阶段、进度百分比和阶段历史
    """
    # TODO: 实现实际的任务进度查询逻辑
    # 1. 从数据库查询任务状态
    # 2. 获取当前阶段和进度
    # 3. 返回阶段历史和事件日志

    demo_data = {
        "task_id": params.task_id,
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
        "updated_at": datetime.now().isoformat()
    }

    return _success_response(demo_data)


def main():
    parser = argparse.ArgumentParser(description="申报通 MCP Server")
    parser.add_argument(
        "--transport",
        type=str,
        default="stdio",
        choices=["stdio", "http"],
        help="传输协议：stdio（默认）或 http"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="HTTP服务监听地址（仅HTTP模式时有效）"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8001,
        help="HTTP服务端口（仅HTTP模式时有效）"
    )

    args = parser.parse_args()

    if args.transport == "http":
        mcp.run(transport="http", host=args.host, port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
