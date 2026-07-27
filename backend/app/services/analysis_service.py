"""
审报通 - 财务分析统一调度服务

统一调度解析→计算→校验→报告生成全流程，
并将结果存入数据库，供MCP Server和前端读取。

流程：
1. 解析报表（finance_parser）
2. 计算指标（finance_calculator）
3. 勾稽校验（articulation_checker）
4. 生成报告（report_generator）
5. 写入数据库（metrics_results, audit_results, conflict_items, reports, statements, financial_items）
"""

import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    UploadTask,
    Statement,
    FinancialItem,
    MetricsResult,
    AuditResult,
    ConflictItem,
    Report,
)
from app.services.finance_parser import (
    FinanceParser,
    ParseResult,
    ParsedStatement,
    ParsedItem,
)
from app.services.finance_calculator import (
    FinanceCalculator,
    CalculationResult,
    CalculatedMetric,
)
from app.services.articulation_checker import (
    ArticulationChecker,
    ArticulationResult,
    ArticulationCheckResult,
)
from app.services.report_generator import (
    ReportGenerator,
    GeneratedReport,
)

logger = logging.getLogger(__name__)


# ============================================================================
# 进度回调类型
# ============================================================================

ProgressCallback = Callable[[str, float, str], None]
# 参数说明: (stage, progress_percent, message)


# ============================================================================
# 阶段定义
# ============================================================================

STAGES = [
    {"key": "parsing", "name": "解析报表", "weight": 20},
    {"key": "calculating", "name": "指标计算", "weight": 25},
    {"key": "articulation", "name": "勾稽校验", "weight": 20},
    {"key": "report", "name": "生成报告", "weight": 25},
    {"key": "saving", "name": "保存数据", "weight": 10},
]


# ============================================================================
# 财务分析服务
# ============================================================================

class AnalysisService:
    """
    财务分析统一调度服务

    统一调度解析、计算、校验、报告生成全流程，
    并将结果写入数据库。

    典型用法:
        service = AnalysisService()
        result = service.start_analysis(task_id, file_path)
    """

    def __init__(self, db: Optional[Session] = None):
        """
        初始化分析服务

        Args:
            db: 数据库会话，如果为None则自动创建
        """
        self._db = db
        self._parser = FinanceParser()
        self._calculator = FinanceCalculator()
        self._checker = ArticulationChecker()
        self._reporter = ReportGenerator()

    def _get_db(self) -> Session:
        """获取数据库会话"""
        if self._db is None:
            return SessionLocal()
        return self._db

    def start_analysis(
        self,
        task_id: int,
        file_path: str,
        report_type: str = "standard",
        progress_callback: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        """
        启动全流程财务分析

        Args:
            task_id: 任务ID
        file_path: 财务报表文件路径
            report_type: 报告类型 standard/detailed/brief
            progress_callback: 进度回调函数

        Returns:
            分析结果字典，包含各阶段状态
        """
        result = {
            "task_id": task_id,
            "success": False,
            "stage_results": {},
            "error_message": "",
            "started_at": datetime.now().isoformat(),
        }

        db = self._get_db()
        own_db = self._db is None

        try:
            # 更新任务状态为处理中
            self._update_task_status(db, task_id, "parsing", 5, "正在解析财务报表...")

            # ========== 阶段1：解析报表 ==========
            self._report_progress(progress_callback, "parsing", 5, "开始解析财务报表...")
            parse_result = self._parser.parse_file(file_path)
            result["stage_results"]["parsing"] = {
                "success": parse_result.success,
                "statements_count": len(parse_result.statements),
                "error": parse_result.error_message,
            }

            if not parse_result.success:
                self._update_task_status(
                    db, task_id, "failed", 0,
                    f"报表解析失败: {parse_result.error_message}"
                )
                result["error_message"] = parse_result.error_message
                return result

            self._report_progress(progress_callback, "parsing", 20, "报表解析完成")
            self._update_task_status(db, task_id, "parsing", 20, "报表解析完成")

            # 保存解析结果到数据库
            self._save_parse_result(db, task_id, parse_result)
            self._report_progress(progress_callback, "parsing", 25, "解析数据已保存")

            # ========== 阶段2：计算指标 ==========
            self._report_progress(progress_callback, "calculating", 30, "开始计算财务指标...")
            self._update_task_status(db, task_id, "analyzing", 30, "正在计算财务指标...")

            calc_result = self._calculator.calculate(parse_result.statements)
            result["stage_results"]["calculating"] = {
                "success": calc_result.success,
                "metrics_count": calc_result.total_metrics,
                "composite_score": calc_result.composite_score,
                "error": calc_result.error_message,
            }

            if not calc_result.success:
                self._update_task_status(
                    db, task_id, "failed", 30,
                    f"指标计算失败: {calc_result.error_message}"
                )
                result["error_message"] = calc_result.error_message
                return result

            self._report_progress(progress_callback, "calculating", 45, "指标计算完成")
            self._update_task_status(db, task_id, "analyzing", 45, "财务指标计算完成")

            # 保存指标结果
            self._save_metrics_result(db, task_id, calc_result)
            self._report_progress(progress_callback, "calculating", 50, "指标数据已保存")

            # ========== 阶段3：勾稽校验 ==========
            self._report_progress(progress_callback, "articulation", 55, "开始勾稽校验...")
            self._update_task_status(db, task_id, "articulation", 55, "正在执行勾稽校验...")

            articulation_result = self._checker.check(parse_result.statements)
            result["stage_results"]["articulation"] = {
                "success": articulation_result.success,
                "total_checked": articulation_result.total_checked,
                "passed_count": articulation_result.passed_count,
                "failed_count": articulation_result.failed_count,
                "pass_rate": articulation_result.pass_rate,
                "error": articulation_result.error_message,
            }

            if not articulation_result.success:
                self._update_task_status(
                    db, task_id, "failed", 55,
                    f"勾稽校验失败: {articulation_result.error_message}"
                )
                result["error_message"] = articulation_result.error_message
                return result

            self._report_progress(progress_callback, "articulation", 70, "勾稽校验完成")
            self._update_task_status(db, task_id, "articulation", 70, "勾稽校验完成")

            # 保存校验结果
            self._save_articulation_result(db, task_id, articulation_result)
            self._report_progress(progress_callback, "articulation", 75, "校验数据已保存")

            # ========== 阶段4：生成报告 ==========
            self._report_progress(progress_callback, "report", 80, "生成财务分析报告...")
            self._update_task_status(db, task_id, "generating", 80, "正在生成财务分析报告...")

            # 获取公司名称和期间
            task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
            company_name = task.company_name if task else ""
            report_period = task.report_period if task else ""

            report_result = self._reporter.generate(
                calc_result, articulation_result, parse_result.statements,
                report_type=report_type,
                company_name=company_name,
                report_period=report_period,
            )
            result["stage_results"]["report"] = {
                "success": report_result.success,
                "report_no": report_result.report_no,
                "total_words": report_result.total_words,
                "error": report_result.error_message,
            }

            if not report_result.success:
                self._update_task_status(
                    db, task_id, "failed", 80,
                    f"报告生成失败: {report_result.error_message}"
                )
                result["error_message"] = report_result.error_message
                return result

            self._report_progress(progress_callback, "report", 95, "报告生成完成")
            self._update_task_status(db, task_id, "generating", 95, "报告生成完成")

            # 保存报告
            self._save_report_result(db, task_id, report_result, report_type)

            # ========== 完成 ==========
            self._report_progress(progress_callback, "saving", 100, "分析完成")
            self._update_task_status(
                db, task_id, "completed", 100,
                "财务分析完成", completed=True
            )

            result["success"] = True
            result["completed_at"] = datetime.now().isoformat()
            result["summary"] = {
                "metrics_count": calc_result.total_metrics,
                "composite_score": calc_result.composite_score,
                "articulation_pass_rate": articulation_result.pass_rate,
                "report_words": report_result.total_words,
            }

            db.commit()

        except Exception as e:
            logger.error(f"[Analysis] 分析任务 {task_id} 失败: {e}", exc_info=True)
            db.rollback()
            self._update_task_status(
                db, task_id, "failed", 0, f"分析失败: {str(e)}"
            )
            result["error_message"] = str(e)
            result["success"] = False

        finally:
            if own_db:
                db.close()

        return result

    # ------------------------------------------------------------------------
    # 进度更新
    # ------------------------------------------------------------------------

    def _report_progress(
        self,
        callback: Optional[ProgressCallback],
        stage: str,
        percent: float,
        message: str,
    ) -> None:
        """报告进度"""
        if callback:
            try:
                callback(stage, percent, message)
            except Exception as e:
                logger.warning(f"[Analysis] 进度回调失败: {e}")

    def _update_task_status(
        self,
        db: Session,
        task_id: int,
        stage: str,
        progress: float,
        message: str = "",
        completed: bool = False,
    ) -> None:
        """
        更新任务状态

        Args:
            db: 数据库会话
            task_id: 任务ID
            stage: 当前阶段
            progress: 进度百分比
            message: 状态消息
            completed: 是否完成
        """
        try:
            task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
            if task:
                task.current_stage = stage
                task.progress_percent = progress
                if completed:
                    task.task_status = "completed"
                    task.completed_at = datetime.now()
                elif stage == "failed":
                    task.task_status = "failed"
                    task.error_message = message
                else:
                    task.task_status = "processing"
                db.commit()
        except Exception as e:
            logger.warning(f"[Analysis] 更新任务状态失败: {e}")

    # ------------------------------------------------------------------------
    # 数据保存
    # ------------------------------------------------------------------------

    def _save_parse_result(
        self, db: Session, task_id: int, parse_result: ParseResult
    ) -> None:
        """
        保存解析结果到数据库

        Args:
            db: 数据库会话
            task_id: 任务ID
            parse_result: 解析结果
        """
        # 先清除该任务旧的解析数据
        db.query(FinancialItem).filter(FinancialItem.task_id == task_id).delete()
        db.query(Statement).filter(Statement.task_id == task_id).delete()
        db.commit()

        for parsed_stmt in parse_result.statements:
            # 创建Statement记录
            stmt = Statement(
                task_id=task_id,
                statement_type=parsed_stmt.statement_type,
                statement_name=parsed_stmt.statement_name,
                sheet_name=parsed_stmt.sheet_name,
                currency_unit=parsed_stmt.currency_unit,
                data_start_row=parsed_stmt.data_start_row,
                data_end_row=parsed_stmt.data_end_row,
                total_items=parsed_stmt.total_items,
                parse_remark=f"解析置信度: {parsed_stmt.parse_confidence}",
            )
            db.add(stmt)
            db.flush()

            # 创建FinancialItem记录
            for item in parsed_stmt.items:
                fi = FinancialItem(
                    statement_id=stmt.id,
                    task_id=task_id,
                    subject_code=item.subject_code,
                    subject_name_raw=item.subject_name_raw,
                    subject_name_std=item.subject_name,
                    original_value=item.value,
                    normalized_value=item.value,
                    period_value="current",
                    row_number=item.row,
                    col_number=item.col,
                    cell_address=item.cell_address,
                    mapping_confidence=item.confidence,
                )
                db.add(fi)

                # 如果有上期值，创建第二条记录
                if item.previous_value is not None:
                    fi_prev = FinancialItem(
                        statement_id=stmt.id,
                        task_id=task_id,
                        subject_code=item.subject_code,
                        subject_name_raw=item.subject_name_raw,
                        subject_name_std=item.subject_name,
                        original_value=item.previous_value,
                        normalized_value=item.previous_value,
                        period_value="previous",
                        row_number=item.row,
                        col_number=item.col - 1 if item.col > 1 else item.col,
                        cell_address=item.cell_address,
                        mapping_confidence=item.confidence,
                    )
                    db.add(fi_prev)

        db.commit()

    def _save_metrics_result(
        self, db: Session, task_id: int, calc_result: CalculationResult
    ) -> None:
        """
        保存指标计算结果

        Args:
            db: 数据库会话
            task_id: 任务ID
            calc_result: 计算结果
        """
        # 清除旧数据
        db.query(MetricsResult).filter(MetricsResult.task_id == task_id).delete()
        db.commit()

        # 分类排序：按 category 分组排序
        category_order = {
            "偿债能力": 1,
            "盈利能力": 2,
            "营运效率": 3,
            "成长能力": 4,
            "现金流": 5,
            "债务结构": 6,
        }

        for metric in calc_result.metrics:
            # 格式化显示值
            display_value = self._format_metric_display(metric)

            # 计算排序号
            cat_order = category_order.get(metric.metric_category, 99)
            calc_order = cat_order * 100 + metric.calculation_order

            # 评价文本
            eval_text = self._get_evaluation_text(metric)

            mr = MetricsResult(
                task_id=task_id,
                metric_code=metric.metric_code,
                metric_name=metric.metric_name,
                metric_category=metric.metric_category,
                metric_value=metric.metric_value,
                metric_unit=metric.metric_unit,
                display_value=display_value,
                previous_value=metric.previous_value,
                yoy_change=metric.yoy_change,
                evaluation_level=metric.health_status,
                evaluation_text=eval_text,
                formula_desc=metric.calculation_formula,
                calculation_status="success" if metric.metric_value is not None else "failed",
                calc_error_msg=metric.error_message or None,
                calculation_order=calc_order,
                is_key_metric=metric.is_key_metric,
            )
            db.add(mr)

        db.commit()
        logger.info(
            f"[Analysis] 指标数据已保存: task_id={task_id}, "
            f"count={len(calc_result.metrics)}, "
            f"categories={list(set(m.metric_category for m in calc_result.metrics))}"
        )

    def _save_articulation_result(
        self, db: Session, task_id: int, articulation_result: ArticulationResult
    ) -> None:
        """
        保存勾稽校验结果

        Args:
            db: 数据库会话
            task_id: 任务ID
            articulation_result: 校验结果
        """
        # 清除旧数据
        db.query(AuditResult).filter(AuditResult.task_id == task_id).delete()
        db.query(ConflictItem).filter(ConflictItem.task_id == task_id).delete()
        db.commit()

        # 保存校验结果
        for check in articulation_result.checks:
            ar = AuditResult(
                task_id=task_id,
                rule_code=check.check_code,
                rule_name=check.check_name,
                rule_category=check.check_category,
                check_status=check.status,
                severity_level=check.severity,
                expected_value=check.expected_value,
                actual_value=check.actual_value,
                deviation_amount=check.difference,
                deviation_rate=check.difference_ratio,
                threshold_value=check.threshold_value,
                check_formula=check.check_formula,
                is_blocking=check.is_blocking,
                analysis_conclusion=check.message,
                suggestion=check.suggestion,
                related_items=check.source_items_a + check.source_items_b,
                checked_at=datetime.now(),
            )
            db.add(ar)

        # 保存冲突项
        for conflict in articulation_result.conflicts:
            ci = ConflictItem(
                task_id=task_id,
                conflict_type=conflict.get("conflict_type", "cross_table"),
                severity_level=conflict.get("severity_level", "medium"),
                subject_name=conflict.get("subject_name", ""),
                expected_value=conflict.get("expected_value"),
                actual_value=conflict.get("actual_value"),
                deviation_rate=conflict.get("deviation_rate"),
                description=conflict.get("description", ""),
                is_resolved=False,
            )
            db.add(ci)

        db.commit()

    def _save_report_result(
        self,
        db: Session,
        task_id: int,
        report_result: GeneratedReport,
        report_type: str,
    ) -> None:
        """
        保存报告结果

        Args:
            db: 数据库会话
            task_id: 任务ID
            report_result: 报告结果
            report_type: 报告类型
        """
        # 清除旧报告
        db.query(Report).filter(Report.task_id == task_id).delete()
        db.commit()

        # 构建 report_content，将 chapters 序列化为前端期望的格式
        chapters_data = []
        for ch in report_result.chapters:
            sections_data = []
            for sec in ch.sections:
                # 将 content 字符串按换行拆分为 paragraphs
                paragraphs = []
                if sec.content:
                    for line in sec.content.split('\n'):
                        line = line.strip()
                        if line:
                            paragraphs.append({"content": line})
                
                sections_data.append({
                    "section_no": sec.section_no,
                    "section_title": sec.section_title,
                    "paragraphs": paragraphs,
                    "citations": sec.citations,
                })
            
            chapters_data.append({
                "chapter_no": ch.chapter_no,
                "chapter_title": ch.chapter_title,
                "sections": sections_data,
            })
        
        report_content = {
            "chapters": chapters_data,
            "citations": [],  # 引用数据单独存储在 citations 表
            "metadata": report_result.extra or {},
        }

        report = Report(
            task_id=task_id,
            report_no=report_result.report_no,
            report_title=report_result.report_title,
            report_type=report_type,
            total_words=report_result.total_words,
            total_citations=report_result.total_citations,
            generation_status="completed",
            is_llm_polished=report_result.is_llm_polished,
            llm_model_used=report_result.extra.get("llm_model_used", "") if report_result.extra else "",
            quality_score=report_result.quality_score,
            report_summary=report_result.summary,
            report_content=report_content,
            generated_at=datetime.now(),
            file_format="json",
        )
        db.add(report)
        db.commit()

    # ------------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------------

    def _format_metric_display(self, metric: CalculatedMetric) -> str:
        """格式化指标显示值"""
        if metric.metric_value is None:
            return "-"
        val = metric.metric_value
        unit = metric.metric_unit
        if unit == "%":
            return f"{val:.2f}%"
        if unit == "倍":
            return f"{val:.2f}"
        if unit == "次":
            return f"{val:.2f}"
        if unit == "天":
            return f"{val:.1f}"
        if unit == "元":
            return f"{val:,.2f}"
        return f"{val:,.2f}"

    def _get_evaluation_text(self, metric: CalculatedMetric) -> str:
        """获取评价文本"""
        status_texts = {
            "excellent": "表现优秀，处于行业领先水平",
            "good": "表现良好，处于合理范围",
            "normal": "表现一般，处于行业平均水平",
            "warning": "存在警示，需关注变化趋势",
            "poor": "表现较差，存在较大风险",
            "unknown": "数据不足，无法评价",
        }
        return status_texts.get(metric.health_status, "")


# ============================================================================
# 便捷函数
# ============================================================================

def start_financial_analysis(
    task_id: int,
    file_path: str,
    report_type: str = "standard",
    db: Optional[Session] = None,
    progress_callback: Optional[ProgressCallback] = None,
) -> Dict[str, Any]:
    """
    便捷函数：启动财务分析

    Args:
        task_id: 任务ID
        file_path: 财务报表文件路径
        report_type: 报告类型
        db: 数据库会话
        progress_callback: 进度回调

    Returns:
        分析结果字典
    """
    service = AnalysisService(db=db)
    return service.start_analysis(
        task_id=task_id,
        file_path=file_path,
        report_type=report_type,
        progress_callback=progress_callback,
    )


def get_analysis_progress(task_id: int, db: Optional[Session] = None) -> Dict[str, Any]:
    """
    获取分析任务进度

    Args:
        task_id: 任务ID
        db: 数据库会话

    Returns:
        进度信息字典
    """
    own_db = db is None
    if own_db:
        db = SessionLocal()

    try:
        task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
        if not task:
            return {"task_id": task_id, "exists": False}

        return {
            "task_id": task_id,
            "exists": True,
            "task_status": task.task_status,
            "current_stage": task.current_stage or "pending",
            "progress_percent": task.progress_percent or 0,
            "error_message": task.error_message or "",
            "created_at": task.created_at.isoformat() if task.created_at else "",
            "completed_at": task.completed_at.isoformat() if task.completed_at else "",
        }
    finally:
        if own_db:
            db.close()
