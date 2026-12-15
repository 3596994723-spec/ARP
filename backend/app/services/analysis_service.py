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
import os
import re
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    UploadTask,
    UploadFile,
    Statement,
    FinancialItem,
    MetricsResult,
    AuditResult,
    ConflictItem,
    Report,
    RiskReport,
    RiskCategory,
    RiskItem,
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

# 报表类型中文名（用于同类型冲突提示）
STATEMENT_TYPE_LABELS = {
    "balance_sheet": "资产负债表",
    "income_statement": "利润表",
    "cash_flow_statement": "现金流量表",
}


# ============================================================================
# 财务分析服务
# ============================================================================

def _clean_paragraph_text(text: str) -> str:
    """
    清洗段落文本，移除 Markdown 标记、字数计数等格式噪声

    Args:
        text: 原始文本

    Returns:
        清洗后的文本
    """
    if not text or not text.strip():
        return text

    cleaned = text
    # 移除 Markdown 标题标记
    cleaned = re.sub(r'^#{1,6}\s+', '', cleaned, flags=re.MULTILINE)
    # 移除加粗/斜体标记
    cleaned = re.sub(r'\*\*([^*]+)\*\*', r'\1', cleaned)
    cleaned = re.sub(r'\*([^*]+)\*', r'\1', cleaned)
    # 移除字符计数标记
    cleaned = re.sub(r'[（(]~?\d{2,5}[-~]?\d{0,5}[字]?[）)]', '', cleaned)
    cleaned = re.sub(r'【~?\d{2,5}[-~]?\d{0,5}[字]?】', '', cleaned)
    # 移除占位符
    cleaned = re.sub(r'([Nn]；?\s*){3,}', '', cleaned)
    cleaned = cleaned.strip()
    return cleaned


def _create_generating_report(db: Session, task_id: int) -> None:
    """
    在分析开始时创建一个 "生成中" 状态的报告记录

    使报告列表可以实时显示正在分析的报告，用户无需等待分析完成
    即可在报告列表中看到 "生成中" 状态。
    """
    from app.models import Report, UploadTask, UploadFile

    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        return

    # 仅当不存在“当前有效”或“生成中”报告时才创建占位行；
    # 待确认/已失效的历史报告不阻塞新一轮生成。
    existing = db.query(Report).filter(
        Report.task_id == task_id,
        Report.is_deleted == False,
        Report.generation_status.in_(["completed", "generating"]),
        Report.validity_status == "valid",
    ).first()
    if existing:
        return

    # 生成报告标题
    report_title = f"{task.company_name}_{task.report_period}财务报表" if task.company_name else f"财务报表分析_{task.task_no}"
    source_file = db.query(UploadFile).filter(
        UploadFile.task_id == task_id,
        UploadFile.is_deleted == False
    ).order_by(UploadFile.created_at.asc()).first()
    if source_file and source_file.original_filename:
        base_name = source_file.original_filename.rsplit('.', 1)[0]
        report_title = f"{base_name} - 财务分析报告"

    max_version = db.query(func.max(Report.report_version)).filter(
        Report.task_id == task_id,
        Report.generation_status != "generating",
    ).scalar() or 0

    report = Report(
        task_id=task_id,
        report_no=task.task_no,
        report_title=report_title,
        report_type="standard",
        report_version=max_version + 1,
        generation_status="generating",
        validity_status="valid",
        report_content={"chapters": [], "citations": [], "metadata": {}},
        generated_at=datetime.now(),
    )
    db.add(report)
    db.commit()
    logger.info(f"[Analysis] 任务 {task_id} 创建了生成中的报告记录（v{max_version + 1}）")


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
        file_entries: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        启动全流程财务分析

        Args:
            task_id: 任务ID
            file_path: 财务报表文件路径（未传 file_entries 时的单文件兼容入口）
            report_type: 报告类型 standard/detailed/brief
            progress_callback: 进度回调函数
            file_entries: 多文件入口，元素形如
                {"file_id": int, "file_path": str, "file_name": str}；
                传入时按文件逐个解析，失败文件互相隔离。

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
        entries = self._normalize_file_entries(file_entries, file_path)

        import time
        t_total_start = time.time()
        stage_timings = {}

        try:
            # 更新任务状态为处理中
            self._update_task_status(db, task_id, "parsing", 5, "正在解析财务报表...")

            # ========== 阶段1：逐文件解析（单文件失败隔离） ==========
            t_parse_start = time.time()
            self._report_progress(progress_callback, "parsing", 5, "开始解析财务报表...")

            # 整任务重跑：本轮开始前按任务清理一次旧结果
            # （含历史遗留的 file_id 为 NULL 的旧语句，避免新旧重复混入报告）
            self._clear_task_results(db, task_id)

            parsed_statements, parsed_files, file_errors = self._parse_all_files(
                db, task_id, entries, progress_callback
            )

            t_parse_cost = time.time() - t_parse_start
            stage_timings["parsing"] = round(t_parse_cost, 3)
            result["stage_results"]["parsing"] = {
                "success": bool(parsed_statements),
                "statements_count": len(parsed_statements),
                "files_total": len(entries),
                "files_failed": len(file_errors),
                "errors": [e["error"] for e in file_errors],
            }
            logger.info(
                f"[Analysis] 任务 {task_id} 阶段1-报表解析完成，耗时 {t_parse_cost:.3f}s，"
                f"文件 {len(entries)} 个（失败 {len(file_errors)}），报表 {len(parsed_statements)} 张"
            )

            if not parsed_statements:
                message = "所有文件均解析失败"
                if file_errors:
                    message += "：" + "; ".join(
                        f"{e['file_name']}: {e['error']}" for e in file_errors[:3]
                    )
                self._update_task_status(db, task_id, "failed", 0, message)
                result["error_message"] = message
                return result

            self._report_progress(progress_callback, "parsing", 20, "报表解析完成")
            self._update_task_status(db, task_id, "parsing", 20, "报表解析完成")

            # ========== 汇总前拦截：同类型报表重复，无法判断主版本 ==========
            duplicate_conflicts = self._detect_duplicate_statement_types(
                db, task_id, parsed_files
            )
            if duplicate_conflicts:
                description = duplicate_conflicts[0]["description"]
                self._mark_task_awaiting_confirmation(db, task_id, description)
                self._report_progress(
                    progress_callback, "parsing", 30,
                    "检测到同类型报表，已暂缓指标汇总与报告生成，待人工确认"
                )
                logger.warning(
                    f"[Analysis] 任务 {task_id} 检测到同类型报表冲突，已拦截汇总：{description}"
                )
                result["success"] = True
                result["pending_confirmations"] = duplicate_conflicts
                result["stage_results"]["conflict"] = {
                    "success": True,
                    "conflicts_count": len(duplicate_conflicts),
                    "description": description,
                }
                result["summary"] = {"metrics_count": 0, "report_words": 0}
                return result

            # 合并各文件解析结果，供后续计算/校验/报告使用
            parse_result = ParseResult(
                statements=parsed_statements,
                success=True,
                file_path=entries[0]["file_path"] if entries else "",
            )
            stage_timings["save_parsing"] = 0
            logger.info(f"[Analysis] 任务 {task_id} 解析数据已按文件落库")
            self._report_progress(progress_callback, "parsing", 25, "解析数据已保存")

            # P2-7 从解析报表识别报告期并回填，避免沿用创建任务时的默认值(如"2025年度")
            task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
            detected_period = self._detect_report_period(parse_result.statements)
            if task and detected_period:
                task.report_period = detected_period
                db.commit()
                logger.info(f"[Analysis] 已识别报告期并回填 task={task_id}: {detected_period}")

            # ========== 阶段2+3：指标计算 + 勾稽校验 ==========
            self._report_progress(progress_callback, "calculating", 30, "开始计算财务指标...")
            self._update_task_status(db, task_id, "analyzing", 30, "正在计算财务指标...")

            from app.config import settings
            if settings.PERF_CALC_ARTIC_PARALLEL:
                # P2-1 优化：指标计算与勾稽校验并行执行
                from concurrent.futures import ThreadPoolExecutor

                t_calc_artic_start = time.time()
                self._report_progress(progress_callback, "calculating", 32, "指标计算与勾稽校验并行执行中...")

                with ThreadPoolExecutor(max_workers=2) as executor:
                    calc_future = executor.submit(self._calculator.calculate, parse_result.statements)
                    artic_future = executor.submit(self._checker.check, parse_result.statements)
                    calc_result = calc_future.result()
                    articulation_result = artic_future.result()

                t_calc_artic_cost = time.time() - t_calc_artic_start
                stage_timings["calculating"] = round(t_calc_artic_cost, 3)
                stage_timings["articulation"] = round(t_calc_artic_cost, 3)
                logger.info(
                    f"[Analysis] 任务 {task_id} 阶段2+3-并行计算校验完成，总耗时 {t_calc_artic_cost:.3f}s，"
                    f"指标 {calc_result.total_metrics} 项，校验 {articulation_result.total_checked} 项"
                )

                result["stage_results"]["calculating"] = {
                    "success": calc_result.success,
                    "metrics_count": calc_result.total_metrics,
                    "composite_score": calc_result.composite_score,
                    "error": calc_result.error_message,
                }
                result["stage_results"]["articulation"] = {
                    "success": articulation_result.success,
                    "total_checked": articulation_result.total_checked,
                    "passed_count": articulation_result.passed_count,
                    "failed_count": articulation_result.failed_count,
                    "pass_rate": articulation_result.pass_rate,
                    "error": articulation_result.error_message,
                }

                # 任一阶段失败都返回错误
                if not calc_result.success:
                    self._update_task_status(
                        db, task_id, "failed", 45,
                        f"指标计算失败: {calc_result.error_message}"
                    )
                    result["error_message"] = calc_result.error_message
                    return result

                if not articulation_result.success:
                    self._update_task_status(
                        db, task_id, "failed", 55,
                        f"勾稽校验失败: {articulation_result.error_message}"
                    )
                    result["error_message"] = articulation_result.error_message
                    return result

                self._report_progress(progress_callback, "calculating", 45, "指标计算完成")
                self._update_task_status(db, task_id, "analyzing", 45, "财务指标计算完成")

                # 保存指标结果
                t_save_metrics_start = time.time()
                self._save_metrics_result(db, task_id, calc_result, parse_result)
                t_save_metrics_cost = time.time() - t_save_metrics_start
                stage_timings["save_metrics"] = round(t_save_metrics_cost, 3)
                logger.info(f"[Analysis] 任务 {task_id} 指标数据保存完成，耗时 {t_save_metrics_cost:.3f}s，{len(calc_result.metrics)} 项指标")
                self._report_progress(progress_callback, "calculating", 50, "指标数据已保存")

                self._report_progress(progress_callback, "articulation", 70, "勾稽校验完成")
                self._update_task_status(db, task_id, "articulation", 70, "勾稽校验完成")

                # 保存校验结果
                t_save_artic_start = time.time()
                self._save_articulation_result(db, task_id, articulation_result, parse_result)
                t_save_artic_cost = time.time() - t_save_artic_start
                stage_timings["save_articulation"] = round(t_save_artic_cost, 3)
                logger.info(f"[Analysis] 任务 {task_id} 校验数据保存完成，耗时 {t_save_artic_cost:.3f}s")
                self._report_progress(progress_callback, "articulation", 75, "校验数据已保存")
            else:
                # 原始串行逻辑
                t_calc_start = time.time()
                calc_result = self._calculator.calculate(parse_result.statements)
                t_calc_cost = time.time() - t_calc_start
                stage_timings["calculating"] = round(t_calc_cost, 3)
                logger.info(f"[Analysis] 任务 {task_id} 阶段2-指标计算完成，耗时 {t_calc_cost:.3f}s，{calc_result.total_metrics} 项指标")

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
                t_save_metrics_start = time.time()
                self._save_metrics_result(db, task_id, calc_result, parse_result)
                t_save_metrics_cost = time.time() - t_save_metrics_start
                stage_timings["save_metrics"] = round(t_save_metrics_cost, 3)
                logger.info(f"[Analysis] 任务 {task_id} 指标数据保存完成，耗时 {t_save_metrics_cost:.3f}s，{len(calc_result.metrics)} 项指标")
                self._report_progress(progress_callback, "calculating", 50, "指标数据已保存")

                # ========== 阶段3：勾稽校验 ==========
                self._report_progress(progress_callback, "articulation", 55, "开始勾稽校验...")
                self._update_task_status(db, task_id, "articulation", 55, "正在执行勾稽校验...")

                t_artic_start = time.time()
                articulation_result = self._checker.check(parse_result.statements)
                t_artic_cost = time.time() - t_artic_start
                stage_timings["articulation"] = round(t_artic_cost, 3)
                logger.info(f"[Analysis] 任务 {task_id} 阶段3-勾稽校验完成，耗时 {t_artic_cost:.3f}s，{articulation_result.total_checked} 项")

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
                t_save_artic_start = time.time()
                self._save_articulation_result(db, task_id, articulation_result, parse_result)
                t_save_artic_cost = time.time() - t_save_artic_start
                stage_timings["save_articulation"] = round(t_save_artic_cost, 3)
                logger.info(f"[Analysis] 任务 {task_id} 校验数据保存完成，耗时 {t_save_artic_cost:.3f}s")
                self._report_progress(progress_callback, "articulation", 75, "校验数据已保存")

            # ========== 阶段4：生成报告 ==========
            # 通过同类型冲突拦截后才创建 "生成中" 报告记录，
            # 避免被拦截的任务在报告列表中出现静默生成的占位报告。
            _create_generating_report(db, task_id)
            self._report_progress(progress_callback, "report", 80, "生成财务分析报告...")
            self._update_task_status(db, task_id, "generating", 80, "正在生成财务分析报告...")

            # 获取公司名称和期间
            task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
            company_name = task.company_name if task else ""
            report_period = task.report_period if task else ""

            t_report_start = time.time()

            # P1-5: 报告生成内部细粒度进度回调
            # 将报告生成内部 0-100% 映射到整体进度的 80%-95%
            def _report_sub_progress(sub_stage: str, sub_progress: float, message: str):
                # 报告阶段权重占 15%（80% - 95%）
                overall_progress = 80 + int(15 * sub_progress / 100)
                overall_progress = min(max(overall_progress, 80), 95)
                self._report_progress(
                    progress_callback,
                    "report",
                    overall_progress,
                    message or "正在生成报告..."
                )

            report_result = self._reporter.generate(
                calc_result, articulation_result, parse_result.statements,
                report_type=report_type,
                company_name=company_name,
                report_period=report_period,
                progress_callback=_report_sub_progress,
            )
            t_report_cost = time.time() - t_report_start
            stage_timings["report"] = round(t_report_cost, 3)
            logger.info(
                f"[Analysis] 任务 {task_id} 阶段4-报告生成完成，耗时 {t_report_cost:.3f}s，"
                f"{report_result.total_words} 字，{len(report_result.chapters)} 章"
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
            t_save_report_start = time.time()
            self._save_report_result(db, task_id, report_result, report_type)
            t_save_report_cost = time.time() - t_save_report_start
            stage_timings["save_report"] = round(t_save_report_cost, 3)
            logger.info(f"[Analysis] 任务 {task_id} 报告保存完成，耗时 {t_save_report_cost:.3f}s")

            # 自动生成风险报告（基于分析结果）
            self._report_progress(progress_callback, "saving", 97, "正在生成风险分析报告...")
            try:
                risk_report_id = self._generate_risk_report(
                    db=db, task_id=task_id,
                    calc_result=calc_result,
                    articulation_result=articulation_result,
                    company_name=company_name, report_period=report_period,
                    industry_type=task.industry_type if task and task.industry_type else "",
                    user_id=task.user_id if task and task.user_id else None,
                )
                if risk_report_id is None:
                    logger.info(f"[Analysis] 任务 {task_id} 未检测到风险项，跳过风险报告生成")
            except Exception as e:
                logger.warning(f"[Analysis] 风险报告生成失败(非阻塞): {e}", exc_info=True)

            # ========== 完成 ==========
            self._report_progress(progress_callback, "saving", 100, "分析完成")
            self._update_task_status(
                db, task_id, "completed", 100,
                "财务分析完成", completed=True
            )

            t_total_cost = time.time() - t_total_start
            stage_timings["total"] = round(t_total_cost, 3)

            result["success"] = True
            result["completed_at"] = datetime.now().isoformat()
            result["summary"] = {
                "metrics_count": calc_result.total_metrics,
                "composite_score": calc_result.composite_score,
                "articulation_pass_rate": articulation_result.pass_rate,
                "report_words": report_result.total_words,
            }
            result["timings"] = stage_timings

            db.commit()

            # 输出总耗时汇总日志
            timing_parts = [f"{k}={v}s" for k, v in stage_timings.items()]
            logger.info(
                f"[Analysis] 任务 {task_id} 分析完成，总耗时 {t_total_cost:.3f}s\n"
                f"  各阶段耗时: {', '.join(timing_parts)}\n"
                f"  优化项: LLM并发={'开' if settings.PERF_LLM_PARALLEL else '关'}, "
                f"计算校验并行={'开' if settings.PERF_CALC_ARTIC_PARALLEL else '关'}, "
                f"批量插入={'开' if settings.PERF_BULK_INSERT else '关'}"
            )

        except Exception as e:
            logger.error(f"[Analysis] 分析任务 {task_id} 失败: {e}", exc_info=True)
            db.rollback()
            # 构建包含上下文的错误信息
            stage = result.get("stage_results", {})
            last_stage = "未知阶段"
            for s in ["parsing", "calculating", "articulation", "reporting"]:
                if s in stage:
                    last_stage = s
            stage_names = {
                "parsing": "报表解析",
                "calculating": "指标计算",
                "articulation": "勾稽校验",
                "reporting": "报告生成"
            }
            stage_name = stage_names.get(last_stage, last_stage)
            file_name = os.path.basename(file_path) if file_path else "未知文件"
            error_detail = f"[{stage_name}阶段] 处理文件 '{file_name}' 时出错: {str(e)}"
            self._update_task_status(
                db, task_id, "failed", 0, error_detail
            )
            result["error_message"] = error_detail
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

    def _detect_report_period(self, statements) -> str:
        """从解析出的报表期间(period_text)识别报告期年度，回填任务报告期"""
        from collections import Counter
        years = []
        for st in statements or []:
            pt = getattr(st, "period_text", "")
            if not pt and isinstance(st, dict):
                pt = st.get("period_text", "")
            m = re.search(r"(20\d{2})\s*年度?", str(pt))
            if m:
                years.append(m.group(1))
        if not years:
            return ""
        # 出现频次最高的年份作为报告期（本期）
        return "{}年度".format(Counter(years).most_common(1)[0][0])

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
    # 多文件解析 / 文件级状态 / 同类型冲突拦截
    # ------------------------------------------------------------------------

    @staticmethod
    def _normalize_file_entries(
        file_entries: Optional[List[Dict[str, Any]]],
        file_path: Optional[str],
    ) -> List[Dict[str, Any]]:
        """统一多文件入口；未传 file_entries 时退化为单文件（向后兼容）。"""
        if file_entries:
            entries = []
            for entry in file_entries:
                path = entry.get("file_path")
                if not path:
                    continue
                entries.append({
                    "file_id": entry.get("file_id"),
                    "file_path": path,
                    "file_name": entry.get("file_name") or os.path.basename(path),
                })
            if entries:
                return entries
        if file_path:
            return [{
                "file_id": None,
                "file_path": file_path,
                "file_name": os.path.basename(file_path),
            }]
        return []

    def _parse_all_files(
        self,
        db: Session,
        task_id: int,
        entries: List[Dict[str, Any]],
        progress_callback: Optional[ProgressCallback],
    ):
        """逐文件解析：单个文件失败只记录该文件状态，不阻断其他文件。"""
        parsed_statements: List[ParsedStatement] = []
        parsed_files: List[Any] = []
        file_errors: List[Dict[str, Any]] = []
        total = max(len(entries), 1)

        for idx, entry in enumerate(entries):
            self._report_progress(
                progress_callback,
                "parsing",
                5 + int(15 * (idx + 1) / total),
                f"正在解析文件 {idx + 1}/{total}：{entry['file_name']}",
            )

            try:
                parse_result = self._parser.parse_file(entry["file_path"])
            except Exception as e:  # 解析器异常同样按文件隔离
                logger.error(
                    f"[Analysis] 任务 {task_id} 文件解析异常: {entry['file_path']}, {e}",
                    exc_info=True,
                )
                parse_result = None
                error_message = f"解析异常: {e}"
            else:
                error_message = parse_result.error_message or "未识别到财务报表结构"

            if parse_result is not None and parse_result.success and parse_result.statements:
                self._save_parse_result(
                    db, task_id, parse_result, file_id=entry["file_id"]
                )
                self._update_file_parse_state(
                    db, entry["file_id"], "parsed", parse_result=parse_result
                )
                parsed_statements.extend(parse_result.statements)
                parsed_files.append((entry, parse_result))
            else:
                self._update_file_parse_state(
                    db, entry["file_id"], "failed", error=error_message
                )
                file_errors.append({
                    "file_id": entry["file_id"],
                    "file_name": entry["file_name"],
                    "error": error_message,
                })
                logger.warning(
                    f"[Analysis] 任务 {task_id} 文件解析失败（已隔离）: "
                    f"{entry['file_name']}: {error_message}"
                )

        return parsed_statements, parsed_files, file_errors

    def _update_file_parse_state(
        self,
        db: Session,
        file_id: Optional[int],
        status: str,
        parse_result: Optional[ParseResult] = None,
        error: Optional[str] = None,
    ) -> None:
        """回写单个上传文件的解析状态 / 置信度 / sheet 数 / 错误信息。"""
        if file_id is None:
            return
        file_obj = db.query(UploadFile).filter(UploadFile.id == file_id).first()
        if not file_obj:
            logger.warning(f"[Analysis] 未找到上传文件记录: file_id={file_id}")
            return
        try:
            file_obj.parse_status = status
            if parse_result is not None:
                confidence = parse_result.parse_confidence or 0.0
                file_obj.parse_confidence = (
                    round(confidence * 100, 2) if 0 < confidence <= 1 else confidence
                )
                file_obj.sheet_count = len(
                    {s.sheet_name for s in parse_result.statements if s.sheet_name}
                ) or None
                file_obj.parse_error = None
            if error:
                file_obj.parse_error = str(error)[:2000]
            db.commit()
        except Exception as e:
            db.rollback()
            logger.warning(f"[Analysis] 回写文件解析状态失败 file_id={file_id}: {e}")

    def _clear_task_results(self, db: Session, task_id: int) -> None:
        """整任务重跑：本轮开始前按任务清理一次旧结果（不触碰 Report 历史）。"""
        db.query(ConflictItem).filter(ConflictItem.task_id == task_id).delete(
            synchronize_session=False
        )
        db.query(FinancialItem).filter(FinancialItem.task_id == task_id).delete(
            synchronize_session=False
        )
        db.query(Statement).filter(Statement.task_id == task_id).delete(
            synchronize_session=False
        )
        db.query(MetricsResult).filter(MetricsResult.task_id == task_id).delete(
            synchronize_session=False
        )
        db.query(AuditResult).filter(AuditResult.task_id == task_id).delete(
            synchronize_session=False
        )
        db.commit()

    def _detect_duplicate_statement_types(
        self,
        db: Session,
        task_id: int,
        parsed_files: List[Any],
    ) -> List[Dict[str, Any]]:
        """汇总前拦截：同类型报表来自多个文件时，不猜主版本，落 ConflictItem 待确认。"""
        per_type: Dict[str, List[Any]] = {}
        for entry, parse_result in parsed_files:
            for stmt in parse_result.statements:
                per_type.setdefault(stmt.statement_type, []).append((entry, stmt))

        conflicts: List[Dict[str, Any]] = []
        for statement_type, items in per_type.items():
            file_ids = {
                entry.get("file_id")
                for entry, _ in items
                if entry.get("file_id") is not None
            }
            # 同一文件内的多张同类型报表（续表等）不视为重复文件
            if len(file_ids) < 2:
                continue

            label = STATEMENT_TYPE_LABELS.get(statement_type, statement_type)
            sources: List[Dict[str, Any]] = []
            seen_files = set()
            for entry, stmt in items:
                fid = entry.get("file_id")
                if fid in seen_files:
                    continue
                seen_files.add(fid)
                sources.append({
                    "file_id": fid,
                    "file_name": entry.get("file_name"),
                    "statement_type": statement_type,
                    "sheet_name": stmt.sheet_name,
                })

            description = (
                f"检测到 {len(sources)} 份同类型报表（{label}），无法自动判断主版本，"
                f"已暂缓指标汇总与报告生成，待确认文件 id："
                + "、".join(str(s["file_id"]) for s in sources)
            )
            db.add(ConflictItem(
                task_id=task_id,
                conflict_type="duplicate_statement_type",
                severity_level="high",
                subject_name=label,
                description=description,
                is_resolved=False,
                source_statements=sources,
                data_source_info={
                    "statement_type": statement_type,
                    "file_ids": [s["file_id"] for s in sources],
                },
                detection_method="同类型报表重复检测（汇总前拦截）",
                data_quality_level="warning",
                verification_status="needs_review",
            ))
            conflicts.append({
                "conflict_type": "duplicate_statement_type",
                "statement_type": statement_type,
                "statement_name": label,
                "description": description,
                "source_statements": sources,
            })

        if conflicts:
            db.commit()
        return conflicts

    def _mark_task_awaiting_confirmation(
        self, db: Session, task_id: int, description: str
    ) -> None:
        """任务流程结束但被冲突拦截：completed + awaiting_confirmation，等待人工确认。

        同时把该任务最新一轮“当前有效”报告标为 pending_confirmation，
        保证任务状态、列表、详情口径一致；历史多版本不批量改写。
        """
        try:
            task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
            if task:
                task.task_status = "completed"
                task.current_stage = "awaiting_confirmation"
                task.progress_percent = 30
                task.completed_at = datetime.now()
                task.error_message = description

                candidates = db.query(Report).filter(
                    Report.task_id == task_id,
                    Report.is_deleted == False,
                    Report.generation_status == "completed",
                    Report.validity_status == "valid",
                ).all()
                if candidates:
                    latest_version = max(r.report_version for r in candidates)
                    for report in candidates:
                        if report.report_version != latest_version:
                            continue
                        report.validity_status = "pending_confirmation"
                        report.invalid_reason = description
                        report.invalidated_at = datetime.now()
                db.commit()
        except Exception as e:
            logger.warning(f"[Analysis] 更新任务待确认状态失败: {e}")

    # ------------------------------------------------------------------------
    # 数据保存
    # ------------------------------------------------------------------------

    def _save_parse_result(
        self,
        db: Session,
        task_id: int,
        parse_result: ParseResult,
        file_id: Optional[int] = None,
    ) -> None:
        """
        保存解析结果到数据库

        Args:
            db: 数据库会话
            task_id: 任务ID
            parse_result: 解析结果
            file_id: 来源文件ID，回填到 Statement.file_id 以便结论溯源
        """
        # 只清理该文件相关的旧解析数据；整任务级清理由 _clear_task_results 在流程开始完成
        if file_id is None:
            stmt_ids = [
                row[0] for row in db.query(Statement.id).filter(
                    Statement.task_id == task_id,
                    Statement.file_id.is_(None),
                ).all()
            ]
        else:
            stmt_ids = [
                row[0] for row in db.query(Statement.id).filter(
                    Statement.task_id == task_id,
                    Statement.file_id == file_id,
                ).all()
            ]
        if stmt_ids:
            db.query(FinancialItem).filter(
                FinancialItem.statement_id.in_(stmt_ids)
            ).delete(synchronize_session=False)
            db.query(Statement).filter(
                Statement.id.in_(stmt_ids)
            ).delete(synchronize_session=False)
        db.commit()

        for parsed_stmt in parse_result.statements:
            # 创建Statement记录
            stmt = Statement(
                task_id=task_id,
                file_id=file_id,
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

    def _build_metric_source_info(
        self, metric: 'CalculatedMetric',
        subject_index: Optional[Dict[str, Any]] = None,
        task_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        构建指标的数据来源追溯信息（优化版：使用预构建的科目索引）

        Args:
            metric: 计算后的指标
            subject_index: 预构建的科目索引 {subject_name: {stmt_info, item}}
            task_id: 任务ID（用于生成 trace_id）

        Returns:
            包含数据来源信息的字典
        """
        from datetime import datetime as dt

        source_items_detail = []
        source_statements = []

        if subject_index and hasattr(metric, 'source_items') and metric.source_items:
            stmt_type_name_map = {
                "balance_sheet": "资产负债表",
                "income_statement": "利润表",
                "cash_flow_statement": "现金流量表",
            }
            seen_stmts = set()

            for subject_name in metric.source_items:
                entry = subject_index.get(subject_name)
                if not entry:
                    continue
                stmt_info = entry["stmt_info"]
                item = entry["item"]

                if stmt_info["statement_type"] not in seen_stmts:
                    source_statements.append({
                        "statement_type": stmt_info["statement_type"],
                        "statement_name": stmt_info["statement_name"],
                        "sheet_name": stmt_info["sheet_name"],
                    })
                    seen_stmts.add(stmt_info["statement_type"])

                source_items_detail.append({
                    "subject_code": item.subject_code,
                    "subject_name": item.subject_name,
                    "subject_name_raw": item.subject_name_raw,
                    "statement_type": stmt_info["statement_type"],
                    "statement_name": stmt_info["statement_name"],
                    "sheet_name": stmt_info["sheet_name"],
                    "current_value": item.value,
                    "previous_value": item.previous_value,
                    "cell_address": item.cell_address,
                    "row_number": item.row,
                    "col_number": item.col,
                    "confidence": item.confidence,
                })

        data_source_info = {
            "data_source_type": "parsed_from_excel",
            "source_file": "上传的财务报表文件",
            "parsing_engine": "审报通财务报表解析引擎",
            "calculation_engine": "审报通财务指标计算引擎",
            "trace_id": f"METRIC-{task_id}-{metric.metric_code}-{dt.now().strftime('%Y%m%d%H%M%S')}",
        }

        return {
            "data_source_info": data_source_info,
            "source_statements": source_statements,
            "source_items_detail": source_items_detail,
            "calculation_method": f"基于财务比率分析法，从{len(source_statements)}张报表中提取{len(source_items_detail)}个科目数据计算得出",
            "collected_at": dt.now().isoformat(),
            "responsible_person": "系统自动计算",
            "data_quality_level": "verified" if metric.metric_value is not None else "unverified",
            "verification_status": "auto_verified",
            "verification_note": "数据来源可追溯至原始财务报表单元格，计算公式可验证",
            "data_trace_id": f"METRIC-{task_id}-{metric.metric_code}-{dt.now().strftime('%Y%m%d%H%M%S')}",
        }

    def _save_metrics_result(
        self, db: Session, task_id: int, calc_result: CalculationResult,
        parse_result: Optional[ParseResult] = None,
    ) -> None:
        """
        保存指标计算结果（优化版：预构建科目索引 + 批量插入）

        Args:
            db: 数据库会话
            task_id: 任务ID
            calc_result: 计算结果
            parse_result: 解析结果（用于数据来源追溯）
        """
        from datetime import datetime as dt
        from app.config import settings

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

        # P1-1 优化：预构建科目索引 {subject_name: {stmt_info, item}}
        import time
        t_index_start = time.time()
        subject_index = None
        total_items = 0
        if parse_result:
            subject_index = {}
            for stmt in parse_result.statements:
                stmt_info = {
                    "statement_type": stmt.statement_type,
                    "statement_name": stmt.statement_name,
                    "sheet_name": stmt.sheet_name,
                }
                for item in stmt.items:
                    subject_index[item.subject_name] = {
                        "stmt_info": stmt_info,
                        "item": item,
                    }
                    total_items += 1
        t_index_cost = time.time() - t_index_start
        logger.debug(
            f"[Analysis] 任务 {task_id} 科目索引构建耗时 {t_index_cost*1000:.2f}ms，"
            f"科目数 {total_items}，指标数 {len(calc_result.metrics)}"
        )

        # P1-2 优化：使用 bulk_insert_mappings 批量插入
        if settings.PERF_BULK_INSERT:
            mappings = []
            now_iso = dt.now().isoformat()
            for metric in calc_result.metrics:
                # 格式化显示值
                display_value = self._format_metric_display(metric)

                # 计算排序号
                cat_order = category_order.get(metric.metric_category, 99)
                calc_order = cat_order * 100 + metric.calculation_order

                # 评价文本
                eval_text = self._get_evaluation_text(metric)

                # 构建数据来源追溯信息（使用预构建的索引）
                source_info = self._build_metric_source_info(
                    metric, subject_index=subject_index, task_id=task_id
                )

                mappings.append({
                    "task_id": task_id,
                    "metric_code": metric.metric_code,
                    "metric_name": metric.metric_name,
                    "metric_category": metric.metric_category,
                    "metric_value": metric.metric_value,
                    "metric_unit": metric.metric_unit,
                    "display_value": display_value,
                    "previous_value": metric.previous_value,
                    "yoy_change": metric.yoy_change,
                    "evaluation_level": metric.health_status,
                    "health_score": metric.health_score,
                    "evaluation_text": eval_text,
                    "formula_desc": metric.calculation_formula,
                    "calculation_status": "success" if metric.metric_value is not None else "failed",
                    "calc_error_msg": metric.error_message or None,
                    "calculation_order": calc_order,
                    "is_key_metric": metric.is_key_metric,
                    "data_source_info": source_info["data_source_info"],
                    "source_statements": source_info["source_statements"],
                    "source_items_detail": source_info["source_items_detail"],
                    "calculation_method": source_info["calculation_method"],
                    "collected_at": source_info["collected_at"],
                    "responsible_person": source_info["responsible_person"],
                    "data_quality_level": source_info["data_quality_level"],
                    "verification_status": source_info["verification_status"],
                    "verification_note": source_info["verification_note"],
                    "verified_at": now_iso,
                    "verified_by": "system_auto_verification",
                    "data_trace_id": source_info["data_trace_id"],
                })

            db.bulk_insert_mappings(MetricsResult, mappings)
            db.commit()
        else:
            # 兼容旧逻辑（逐条插入）
            for metric in calc_result.metrics:
                display_value = self._format_metric_display(metric)
                cat_order = category_order.get(metric.metric_category, 99)
                calc_order = cat_order * 100 + metric.calculation_order
                eval_text = self._get_evaluation_text(metric)
                source_info = self._build_metric_source_info(
                    metric, subject_index=subject_index, task_id=task_id
                )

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
                    health_score=metric.health_score,
                    evaluation_text=eval_text,
                    formula_desc=metric.calculation_formula,
                    calculation_status="success" if metric.metric_value is not None else "failed",
                    calc_error_msg=metric.error_message or None,
                    calculation_order=calc_order,
                    is_key_metric=metric.is_key_metric,
                    data_source_info=source_info["data_source_info"],
                    source_statements=source_info["source_statements"],
                    source_items_detail=source_info["source_items_detail"],
                    calculation_method=source_info["calculation_method"],
                    collected_at=source_info["collected_at"],
                    responsible_person=source_info["responsible_person"],
                    data_quality_level=source_info["data_quality_level"],
                    verification_status=source_info["verification_status"],
                    verification_note=source_info["verification_note"],
                    verified_at=dt.now().isoformat(),
                    verified_by="system_auto_verification",
                    data_trace_id=source_info["data_trace_id"],
                )
                db.add(mr)
            db.commit()

        logger.info(
            f"[Analysis] 指标数据已保存: task_id={task_id}, "
            f"count={len(calc_result.metrics)}, "
            f"categories={list(set(m.metric_category for m in calc_result.metrics))}"
        )

    def _build_audit_source_info(
        self, db: Session, task_id: int, check: 'ArticulationCheckResult',
        parse_result: Optional[ParseResult] = None,
    ) -> Dict[str, Any]:
        """
        构建勾稽校验的数据来源追溯信息

        Args:
            db: 数据库会话
            task_id: 任务ID
            check: 校验结果
            parse_result: 解析结果（可选）

        Returns:
            包含数据来源信息的字典
        """
        from datetime import datetime as dt

        source_items_detail = []
        source_statements = []
        all_source_items = check.source_items_a + check.source_items_b

        if parse_result and all_source_items:
            stmt_type_name_map = {
                "balance_sheet": "资产负债表",
                "income_statement": "利润表",
                "cash_flow_statement": "现金流量表",
            }
            seen_stmts = set()

            for stmt in parse_result.statements:
                for item in stmt.items:
                    if item.subject_name in all_source_items:
                        if stmt.statement_type not in seen_stmts:
                            source_statements.append({
                                "statement_type": stmt.statement_type,
                                "statement_name": stmt.statement_name,
                                "sheet_name": stmt.sheet_name,
                            })
                            seen_stmts.add(stmt.statement_type)

                        source_items_detail.append({
                            "subject_code": item.subject_code,
                            "subject_name": item.subject_name,
                            "subject_name_raw": item.subject_name_raw,
                            "statement_type": stmt.statement_type,
                            "statement_name": stmt.statement_name,
                            "sheet_name": stmt.sheet_name,
                            "current_value": item.value,
                            "previous_value": item.previous_value,
                            "cell_address": item.cell_address,
                            "row_number": item.row,
                            "col_number": item.col,
                            "confidence": item.confidence,
                            "side": "a" if item.subject_name in check.source_items_a else "b",
                        })

        data_source_info = {
            "data_source_type": "parsed_from_excel",
            "source_file": "上传的财务报表文件",
            "parsing_engine": "审报通财务报表解析引擎",
            "check_engine": "审报通勾稽关系校验引擎",
            "trace_id": f"AUDIT-{task_id}-{check.check_code}-{dt.now().strftime('%Y%m%d%H%M%S')}",
        }

        check_method_map = {
            "arithmetic": "算术勾稽校验法：验证表内项目加减关系是否成立",
            "identity": "会计恒等式校验法：验证资产=负债+所有者权益",
            "cross_table": "跨表勾稽校验法：验证不同报表间相关项目的一致性",
            "cross_statement": "跨表勾稽校验法：验证不同报表间相关项目的一致性",
            "supplementary": "补充资料校验法：验证现金流量表补充资料的一致性",
            "opening": "期初数一致性校验法：验证本期期初与上期期末的一致性",
            "consistency": "一致性校验法：验证数据口径和逻辑的一致性",
            "balance": "平衡校验法：验证报表平衡关系",
        }

        return {
            "data_source_info": data_source_info,
            "source_statements": source_statements,
            "source_items_detail": source_items_detail,
            "check_method": check_method_map.get(check.check_category, f"勾稽关系校验：{check.check_name}"),
            "collected_at": dt.now().isoformat(),
            "responsible_person": "系统自动校验",
            "data_quality_level": "verified" if check.status == "passed" else "warning",
            "verification_status": "auto_verified" if check.status == "passed" else "needs_review",
            "verification_note": f"校验规则: {check.check_name}({check.check_code})，校验公式: {check.check_formula}，阈值: {check.threshold_value}",
            "data_trace_id": f"AUDIT-{task_id}-{check.check_code}-{dt.now().strftime('%Y%m%d%H%M%S')}",
        }

    def _save_articulation_result(
        self, db: Session, task_id: int, articulation_result: ArticulationResult,
        parse_result: Optional[ParseResult] = None,
    ) -> None:
        """
        保存勾稽校验结果

        Args:
            db: 数据库会话
            task_id: 任务ID
            articulation_result: 校验结果
            parse_result: 解析结果（用于数据来源追溯）
        """
        from datetime import datetime as dt

        # 清除旧数据
        db.query(AuditResult).filter(AuditResult.task_id == task_id).delete()
        db.query(ConflictItem).filter(ConflictItem.task_id == task_id).delete()
        db.commit()

        # 保存校验结果
        for check in articulation_result.checks:
            # 构建数据来源追溯信息
            source_info = self._build_audit_source_info(db, task_id, check, parse_result)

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
                data_source_info=source_info["data_source_info"],
                source_statements=source_info["source_statements"],
                source_items_detail=source_info["source_items_detail"],
                check_method=source_info["check_method"],
                collected_at=source_info["collected_at"],
                responsible_person=source_info["responsible_person"],
                data_quality_level=source_info["data_quality_level"],
                verification_status=source_info["verification_status"],
                verification_note=source_info["verification_note"],
                verified_at=dt.now().isoformat(),
                verified_by="system_auto_verification",
                data_trace_id=source_info["data_trace_id"],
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
                detection_method="勾稽关系校验引擎自动检测",
                collected_at=dt.now().isoformat(),
                responsible_person="系统自动检测",
                data_quality_level="warning",
                verification_status="needs_review",
                verification_note="冲突检测结果需人工复核确认",
                data_trace_id=f"CONFLICT-{task_id}-{conflict.get('conflict_type', 'cross_table')}-{dt.now().strftime('%Y%m%d%H%M%S')}",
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
        # 不再删除历史报告：只复用本轮 generating 占位行或新建一行
        now = datetime.now()

        # 计数快照：生成时刻的指标数与未解决冲突数，供后续失效报告只读展示
        metric_count = db.query(MetricsResult).filter(
            MetricsResult.task_id == task_id
        ).count()
        conflict_count = db.query(ConflictItem).filter(
            ConflictItem.task_id == task_id,
            ConflictItem.is_resolved == False,
        ).count()
        metadata = dict(report_result.extra or {})
        metadata.update({
            "metric_count": metric_count,
            "conflict_count": conflict_count,
            "counts_captured_at": now.isoformat(),
        })

        # 构建 report_content，将 chapters 序列化为前端期望的格式
        chapters_data = []
        for ch in report_result.chapters:
            sections_data = []
            for sec in ch.sections:
                # 将 content 字符串按换行拆分为 paragraphs，并清洗每个段落
                paragraphs = []
                if sec.content:
                    for line in sec.content.split('\n'):
                        line = _clean_paragraph_text(line)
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
            "metadata": metadata,
        }

        # 获取源文件名，用于生成更有意义的报告标题
        source_file = db.query(UploadFile).filter(
            UploadFile.task_id == task_id,
            UploadFile.is_deleted == False
        ).order_by(UploadFile.created_at.asc()).first()
        
        if source_file and source_file.original_filename:
            base_name = source_file.original_filename.rsplit('.', 1)[0]
            report_title = f"{base_name} - 财务分析报告"
        else:
            report_title = report_result.report_title

        # 版本递增：排除 generating 占位行，避免重复 +2
        max_version = db.query(func.max(Report.report_version)).filter(
            Report.task_id == task_id,
            Report.generation_status != "generating",
        ).scalar() or 0
        next_version = max_version + 1

        report = db.query(Report).filter(
            Report.task_id == task_id,
            Report.is_deleted == False,
            Report.generation_status == "generating",
        ).order_by(Report.id.desc()).first()
        if report is None:
            report = Report(task_id=task_id)
            db.add(report)

        report.report_no = report_result.report_no
        report.report_title = report_title
        report.report_type = report_type
        report.report_version = next_version
        report.total_words = report_result.total_words
        report.total_citations = report_result.total_citations
        report.generation_status = "completed"
        report.validity_status = "valid"
        report.invalid_reason = None
        report.invalidated_at = None
        report.superseded_by_report_id = None
        report.is_llm_polished = report_result.is_llm_polished
        report.llm_model_used = report_result.extra.get("llm_model_used", "") if report_result.extra else ""
        report.quality_score = report_result.quality_score
        report.report_summary = report_result.summary
        report.report_content = report_content
        report.generated_at = now
        report.file_format = "json"
        db.flush()

        # 上一版（最新一轮 completed 且仍 valid/pending_confirmation）转 superseded，
        # 历史多版本不批量改写，只处理最新版本号那一批。
        previous_version = db.query(func.max(Report.report_version)).filter(
            Report.task_id == task_id,
            Report.is_deleted == False,
            Report.generation_status == "completed",
            Report.validity_status.in_(["valid", "pending_confirmation"]),
            Report.id != report.id,
        ).scalar()
        if previous_version is not None:
            previous_reports = db.query(Report).filter(
                Report.task_id == task_id,
                Report.is_deleted == False,
                Report.generation_status == "completed",
                Report.validity_status.in_(["valid", "pending_confirmation"]),
                Report.report_version == previous_version,
                Report.id != report.id,
            ).all()
            for old_report in previous_reports:
                old_report.validity_status = "superseded"
                old_report.invalid_reason = f"已被新版本报告替代（report_id={report.id}）"
                old_report.invalidated_at = now
                old_report.superseded_by_report_id = report.id

        db.commit()

    # ------------------------------------------------------------------------
    # 风险报告生成
    # ------------------------------------------------------------------------

    def _generate_risk_report(
        self,
        db: Session,
        task_id: int,
        calc_result: CalculationResult,
        articulation_result: ArticulationResult,
        company_name: str,
        report_period: str,
        industry_type: str = "",
        user_id: Optional[int] = None,
    ) -> Optional[int]:
        """
        基于分析结果自动生成风险报告

        从指标计算结果和勾稽校验结果中提取风险项，
        创建与demo数据格式一致的风险报告。

        Returns:
            风险报告ID，如果无风险项则返回None
        """
        import json
        from datetime import datetime as dt

        # 统计风险等级
        high_count = 0
        medium_count = 0
        low_count = 0

        # 1. 从指标中提取风险项
        indicator_risk_items = []
        sub_category_items = {}  # code -> list of items

        for metric in calc_result.metrics:
            status = metric.health_status
            if status in ("unknown", "excellent", "good"):
                continue

            # 映射风险等级
            if status == "poor":
                risk_level = "high"
                high_count += 1
            elif status == "warning":
                risk_level = "medium"
                medium_count += 1
            else:  # normal
                risk_level = "low"
                low_count += 1

            # 映射分类（使用英文分类键，与sub_cat_name_map的key保持一致）
            cat_code = metric.category_key or "other"
            if cat_code not in sub_category_items:
                sub_category_items[cat_code] = []

            # 生成建议
            suggestion = self._generate_risk_suggestion(metric)

            # 生成数据表格
            data_table = json.dumps([
                ["指标", "数值", "单位", "状态"],
                [
                    metric.metric_name,
                    self._format_metric_display(metric),
                    metric.metric_unit,
                    {"excellent": "优秀", "good": "良好", "normal": "一般", "warning": "警示", "poor": "较差"}.get(status, "未知"),
                ]
            ], ensure_ascii=False)

            indicator_risk_items.append({
                "cat_code": cat_code,
                "item_code": f"ind_{metric.metric_code}",
                "item_title": f"{metric.metric_name}风险",
                "risk_level": risk_level,
                "description": f"{metric.metric_name}为{self._format_metric_display(metric)}",
                "analysis_text": self._get_evaluation_text(metric),
                "data_table": data_table,
                "suggestion": suggestion,
                "sort_order": metric.calculation_order,
            })

        # 2. 从勾稽校验中提取风险项
        cross_risk_items = []
        for check in articulation_result.checks:
            if check.status == "passed":
                continue

            if check.status == "failed":
                risk_level = "high" if check.is_blocking else "medium"
                if risk_level == "high":
                    high_count += 1
                else:
                    medium_count += 1
            else:  # warning
                risk_level = "medium"
                medium_count += 1

            # 生成数据表格
            data_table = json.dumps([
                ["项目", "数值"],
                ["期望值", self._format_value(check.expected_value)],
                ["实际值", self._format_value(check.actual_value)],
                ["差异", self._format_value(check.difference)],
            ], ensure_ascii=False)

            cross_risk_items.append({
                "item_code": f"cross_{check.check_code}",
                "item_title": check.check_name,
                "risk_level": risk_level,
                "description": check.message or f"勾稽校验未通过: {check.check_name}",
                "analysis_text": check.message or "",
                "data_table": data_table,
                "suggestion": check.suggestion or "建议核查相关数据，确保报表勾稽关系正确。",
                "sort_order": len(cross_risk_items) + 1,
            })

        # 3. 从指标趋势中提取风险项（同比变化异常的指标）
        trend_risk_items = []
        for metric in calc_result.metrics:
            if metric.yoy_change is not None and abs(metric.yoy_change) > 20:
                risk_level = "medium" if abs(metric.yoy_change) > 50 else "low"
                if risk_level == "medium":
                    medium_count += 1
                else:
                    low_count += 1

                direction = "增长" if metric.yoy_change > 0 else "下降"
                trend_risk_items.append({
                    "item_code": f"trend_{metric.metric_code}",
                    "item_title": f"{metric.metric_name}同比{direction}异常",
                    "risk_level": risk_level,
                    "description": f"{metric.metric_name}同比{direction}{abs(metric.yoy_change):.1f}%",
                    "analysis_text": f"{metric.metric_name}同比{direction}{abs(metric.yoy_change):.1f}%，需关注变化趋势及其对经营的影响。",
                    "data_table": json.dumps([
                        ["指标", "本期", "上期", "同比变化"],
                        [metric.metric_name, self._format_metric_display(metric),
                         f"{metric.previous_value or '-'}", f"{metric.yoy_change:.1f}%"],
                    ], ensure_ascii=False),
                    "suggestion": f"建议分析{metric.metric_name}变化原因，评估对经营的影响。",
                    "sort_order": len(trend_risk_items) + 1,
                })

        # 如果没有风险项，不创建风险报告
        total_risks = len(indicator_risk_items) + len(cross_risk_items) + len(trend_risk_items)
        if total_risks == 0:
            logger.info(f"[Analysis] 任务 {task_id} 未检测到风险项，跳过风险报告生成")
            return None

        # 确定整体风险等级
        if high_count > 0:
            overall_level = "high"
        elif medium_count > 0:
            overall_level = "medium"
        else:
            overall_level = "low"

        # 生成风险摘要
        summary_parts = []
        if high_count > 0:
            summary_parts.append(f"发现{high_count}个高风险项")
        if medium_count > 0:
            summary_parts.append(f"{medium_count}个中风险项")
        if low_count > 0:
            summary_parts.append(f"{low_count}个低风险项")
        level_text = "高风险" if overall_level == "high" else ("中等" if overall_level == "medium" else "低风险")
        summary = f"经综合分析，{company_name or '企业'}{report_period or ''}财务风险等级为{level_text}。{'；'.join(summary_parts)}。建议重点关注高风险项并及时整改。"

        # 获取财务分析报告标题，保持命名规则一致
        from app.models import Report
        fin_report = db.query(Report).filter(
            Report.task_id == task_id,
            Report.is_deleted == False
        ).first()
        
        if fin_report and fin_report.report_title:
            # 使用财务分析报告的标题，将"财务分析报告"替换为"风险分析报告"
            report_title = fin_report.report_title.replace("财务分析报告", "风险分析报告")
            # 如果替换后没有变化（标题格式不同），则使用原规则
            if report_title == fin_report.report_title:
                report_title = f"{company_name or '企业'}{report_period or ''}财务风险分析报告"
        else:
            report_title = f"{company_name or '企业'}{report_period or ''}财务风险分析报告"

        # 创建风险报告
        risk_report = RiskReport(
            task_id=task_id,
            user_id=user_id,
            report_no=f"RISK{dt.now().strftime('%Y%m%d%H%M%S')}",
            report_title=report_title,
            company_name=company_name or "",
            report_period=report_period or "",
            industry_type=industry_type or "",
            overall_risk_level=overall_level,
            total_risks=total_risks,
            high_risk_count=high_count,
            medium_risk_count=medium_count,
            low_risk_count=low_count,
            summary=summary,
            generated_at=dt.now(),
        )
        db.add(risk_report)
        db.flush()

        # 创建分类和风险项
        sort_order = 1

        # 分类1：财务指标风险
        if indicator_risk_items:
            cat_indicator = RiskCategory(
                report_id=risk_report.id,
                category_code="indicator",
                category_name="财务指标风险",
                risk_level="medium",
                risk_count=len(indicator_risk_items),
                description="基于财务比率计算的风险点，涵盖偿债、盈利、营运、成长、现金流、债务结构六大维度。",
                sort_order=sort_order,
            )
            db.add(cat_indicator)
            db.flush()
            sort_order += 1

            # 为每个子分类创建子分类
            sub_cat_order = 1
            sub_cat_name_map = {
                "profitability": "盈利能力风险",
                "solvency": "偿债能力风险",
                "operation": "营运效率风险",
                "growth": "成长能力风险",
                "cashflow": "现金流风险",
                "debt": "债务结构风险",
                "other": "其他风险",
            }

            for cat_code, cat_name in sub_cat_name_map.items():
                cat_items = [it for it in indicator_risk_items if it.get("cat_code") == cat_code]
                if not cat_items:
                    continue

                sub_high = sum(1 for it in cat_items if it["risk_level"] == "high")
                sub_level = "high" if sub_high > 0 else "medium" if any(it["risk_level"] == "medium" for it in cat_items) else "low"

                sub = RiskCategory(
                    report_id=risk_report.id,
                    parent_id=cat_indicator.id,
                    category_code=cat_code,
                    category_name=cat_name,
                    risk_level=sub_level,
                    risk_count=len(cat_items),
                    sort_order=sub_cat_order,
                )
                db.add(sub)
                db.flush()
                sub_cat_order += 1

                for it in cat_items:
                    item = RiskItem(
                        report_id=risk_report.id,
                        category_id=sub.id,
                        item_code=it["item_code"],
                        item_title=it["item_title"],
                        risk_level=it["risk_level"],
                        risk_description=it["description"],
                        data_table=it.get("data_table"),
                        analysis_text=it["analysis_text"],
                        suggestion=it["suggestion"],
                        sort_order=it["sort_order"],
                    )
                    db.add(item)

        # 分类2：跨表勾稽风险
        if cross_risk_items:
            cat_cross = RiskCategory(
                report_id=risk_report.id,
                category_code="cross_table",
                category_name="跨表勾稽风险",
                risk_level="high" if any(it["risk_level"] == "high" for it in cross_risk_items) else "medium",
                risk_count=len(cross_risk_items),
                description="财务报表之间存在勾稽关系不一致的问题，可能影响数据准确性。",
                sort_order=sort_order,
            )
            db.add(cat_cross)
            db.flush()
            sort_order += 1

            for it in cross_risk_items:
                item = RiskItem(
                    report_id=risk_report.id,
                    category_id=cat_cross.id,
                    item_code=it["item_code"],
                    item_title=it["item_title"],
                    risk_level=it["risk_level"],
                    risk_description=it["description"],
                    data_table=it.get("data_table"),
                    analysis_text=it["analysis_text"],
                    suggestion=it["suggestion"],
                    sort_order=it["sort_order"],
                )
                db.add(item)

        # 分类3：趋势异常风险
        if trend_risk_items:
            cat_trend = RiskCategory(
                report_id=risk_report.id,
                category_code="trend",
                category_name="趋势异常风险",
                risk_level="medium" if any(it["risk_level"] == "medium" for it in trend_risk_items) else "low",
                risk_count=len(trend_risk_items),
                description="财务指标趋势出现异常波动，需要关注。",
                sort_order=sort_order,
            )
            db.add(cat_trend)
            db.flush()

            for it in trend_risk_items:
                item = RiskItem(
                    report_id=risk_report.id,
                    category_id=cat_trend.id,
                    item_code=it["item_code"],
                    item_title=it["item_title"],
                    risk_level=it["risk_level"],
                    risk_description=it["description"],
                    data_table=it.get("data_table"),
                    analysis_text=it["analysis_text"],
                    suggestion=it["suggestion"],
                    sort_order=it["sort_order"],
                )
                db.add(item)

        db.commit()
        logger.info(f"[Analysis] 任务 {task_id} 风险报告已生成: risk_report_id={risk_report.id}, "
                    f"total_risks={total_risks}, high={high_count}, medium={medium_count}, low={low_count}")
        return risk_report.id

    def _generate_risk_suggestion(self, metric: CalculatedMetric) -> str:
        """根据指标状态生成风险建议"""
        name = metric.metric_name
        status = metric.health_status

        suggestions = {
            "poor": f"建议重点关注{name}，分析具体原因并制定改善方案，必要时咨询专业财务顾问。",
            "warning": f"建议关注{name}的变化趋势，建立预警机制，定期评估指标变化对经营的影响。",
            "normal": f"建议持续监控{name}，确保指标维持在合理水平。",
        }
        return suggestions.get(status, f"建议关注{name}的变化情况。")

    def _format_value(self, value: Optional[float]) -> str:
        """格式化数值显示"""
        if value is None:
            return "-"
        return f"{value:,.2f}"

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
    Convenience wrapper for start_financial_analysis

    Args:
        task_id: Task ID
        file_path: Financial report file path
        report_type: Report type
        db: Database session
        progress_callback: Progress callback

    Returns:
        Analysis result dictionary
    """
    service = AnalysisService(db=db)
    return service.start_analysis(
        task_id=task_id,
        file_path=file_path,
        report_type=report_type,
        progress_callback=progress_callback,
    )


def get_analysis_progress(task_id: int, db: Optional[Session] = None) -> Dict[str, Any]:
    # Get analysis task progress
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
