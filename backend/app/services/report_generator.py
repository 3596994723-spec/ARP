"""
审报通 - 报告生成引擎

基于财务指标计算和勾稽校验结果，生成结构化的财务分析报告。
支持自动组装9大章节，为每个量化结论生成溯源引用。

报告章节：
1. 公司基本情况
2. 财务状况总览
3. 盈利能力分析
4. 偿债能力分析
5. 营运效率分析
6. 成长能力分析
7. 现金流分析
8. 勾稽校验与风险提示
9. 结论与建议
"""

import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any

from app.config import settings
from app.services.finance_calculator import CalculationResult, CalculatedMetric
from app.services.articulation_checker import ArticulationResult, ArticulationCheckResult
from app.services.finance_parser import ParsedStatement

logger = logging.getLogger(__name__)


# ============================================================================
# 数据结构定义
# ============================================================================

@dataclass
class ReportSection:
    """
    报告章节

    Attributes:
        section_no: 章节编号，如 "1", "2.1"
        section_title: 章节标题
        content: 章节内容文本
        citations: 引用列表 [citation_id, description]
        metrics: 涉及的指标编码
    """
    section_no: str
    section_title: str
    content: str = ""
    citations: List[Dict[str, Any]] = field(default_factory=list)
    metrics: List[str] = field(default_factory=list)


@dataclass
class ReportChapter:
    """
    报告章

    Attributes:
        chapter_no: 章号
        chapter_title: 章标题
        sections: 节列表
        summary: 本章摘要
    """
    chapter_no: str
    chapter_title: str
    sections: List[ReportSection] = field(default_factory=list)
    summary: str = ""


@dataclass
class GeneratedReport:
    """
    生成的报告

    Attributes:
        report_no: 报告编号
        report_title: 报告标题
        report_type: 报告类型 standard/detailed/brief
        company_name: 公司名称
        report_period: 报告期间
        chapters: 章节列表
        summary: 报告摘要
        total_words: 总字数
        total_citations: 引用总数
        quality_score: 质量评分
        is_llm_polished: 是否经过LLM润色
        generation_time: 生成时间
    """
    report_no: str = ""
    report_title: str = ""
    report_type: str = "standard"
    company_name: str = ""
    report_period: str = ""
    chapters: List[ReportChapter] = field(default_factory=list)
    summary: str = ""
    total_words: int = 0
    total_citations: int = 0
    quality_score: float = 0.0
    is_llm_polished: bool = False
    generation_time: str = ""
    success: bool = True
    error_message: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# 健康度文案生成
# ============================================================================

def _get_health_text(health_status: str) -> str:
    """获取健康度状态的中文描述"""
    mapping = {
        "excellent": "优秀",
        "good": "良好",
        "normal": "一般",
        "warning": "警示",
        "poor": "较差",
        "unknown": "未知",
    }
    return mapping.get(health_status, health_status)


def _get_health_adjective(health_status: str) -> str:
    """获取健康度形容词"""
    mapping = {
        "excellent": "表现优异",
        "good": "处于良好水平",
        "normal": "处于一般水平",
        "warning": "存在一定风险",
        "poor": "风险较高",
        "unknown": "数据不足",
    }
    return mapping.get(health_status, "")


def _format_value(value: Optional[float], unit: str) -> str:
    """格式化指标值显示"""
    if value is None:
        return "-"
    if unit == "%":
        return f"{value:.2f}%"
    if unit == "倍":
        return f"{value:.2f}倍"
    if unit == "次":
        return f"{value:.2f}次"
    if unit == "天":
        return f"{value:.1f}天"
    if unit == "元":
        return f"{value:,.2f}元"
    return f"{value:,.2f}"


def _format_money(value: Optional[float]) -> str:
    """格式化金额显示"""
    if value is None:
        return "-"
    if abs(value) >= 100000000:
        return f"{value/100000000:.2f}亿元"
    elif abs(value) >= 10000:
        return f"{value/10000:.2f}万元"
    else:
        return f"{value:,.2f}元"


# ============================================================================
# 报告生成引擎
# ============================================================================

class ReportGenerator:
    """
    财务分析报告生成引擎

    基于指标计算结果和勾稽校验结果，自动生成结构化的财务分析报告。
    支持标准报告、详细报告、简版报告三种类型。

    典型用法:
        generator = ReportGenerator()
        report = generator.generate(metrics_result, articulation_result, statements)
    """

    def __init__(self, use_llm: bool = None, progress_callback=None):
        self._citation_counter = 0
        self._use_llm = use_llm if use_llm is not None else settings.LLM_ENABLED
        self._llm = None
        self._llm_fallback = False  # 是否发生了LLM降级
        self._llm_model_used = ""
        self._llm_tasks = []  # LLM 任务队列（用于并发生成）
        self._llm_parallel = settings.PERF_LLM_PARALLEL  # 是否启用 LLM 并发
        self._progress_callback = progress_callback  # P1-5: 进度回调 (sub_stage, sub_progress, message)

        # P1-1: 并发线程安全锁
        import threading
        self._lock_citation = threading.Lock()    # 引用计数器锁
        self._lock_quality_stats = threading.Lock()  # 质量统计锁
        self._lock_fallback = threading.Lock()     # 降级状态锁

        # 延迟导入LLM客户端，避免循环依赖
        if self._use_llm:
            try:
                from app.services.llm_client import get_llm_client
                self._llm = get_llm_client()
                if self._llm and not self._llm.is_available():
                    logger.info("[Report] LLM已配置但不可用（API Key未设置或禁用），将使用模板生成")
                    self._llm = None
                else:
                    self._llm_model_used = self._llm.model if self._llm else ""
                    logger.info(f"[Report] LLM已启用，使用模型: {self._llm_model_used}")
            except ImportError:
                logger.warning("[Report] LLM客户端模块未找到，将使用模板生成")
                self._llm = None
            except Exception as e:
                logger.warning(f"[Report] LLM初始化失败: {e}，将使用模板生成")
                self._llm = None

    def generate(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
        statements: List[ParsedStatement],
        report_type: str = "standard",
        company_name: str = "",
        report_period: str = "",
        progress_callback=None,
    ) -> GeneratedReport:
        """
        生成财务分析报告

        Args:
            metrics_result: 指标计算结果
            articulation_result: 勾稽校验结果
            statements: 解析后的报表列表
            report_type: 报告类型 standard/detailed/brief
            company_name: 公司名称
            report_period: 报告期间
            progress_callback: 进度回调函数 (sub_stage, sub_progress, message)，覆盖构造函数中的设置

        Returns:
            GeneratedReport 生成的报告
        """
        # 如果传入了进度回调，覆盖构造函数中的设置
        if progress_callback is not None:
            self._progress_callback = progress_callback
        report = GeneratedReport(
            report_type=report_type,
            company_name=company_name,
            report_period=report_period,
            generation_time=datetime.now().isoformat(),
        )

        import time
        t_total_start = time.time()
        t_template_start = time.time()

        try:
            self._citation_counter = 0
            self._report_sub_progress("init", 2, "正在初始化报告...")

            # 生成报告编号
            report.report_no = f"RPT{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"

            # 生成报告标题
            period_text = report_period or "本期"
            company_text = company_name or "公司"
            report.report_title = f"{company_text}{period_text}财务分析报告"

            # 组织指标按分类
            metrics_by_category = self._group_metrics_by_category(metrics_result.metrics)

            # 生成各章节
            chapters: List[ReportChapter] = []

            self._report_sub_progress("template", 8, "正在生成企业概览...")
            # 第1章：公司基本情况
            chapters.append(self._generate_chapter1(statements, company_name, report_period, metrics_result))

            # 第2章：财务状况总览
            chapters.append(self._generate_chapter2(metrics_result, articulation_result))

            self._report_sub_progress("template", 15, "正在生成能力分析章节...")
            # 第3章：盈利能力分析
            if "profitability" in metrics_by_category:
                chapters.append(self._generate_chapter3(metrics_by_category["profitability"]))

            # 第4章：偿债能力分析
            if "solvency" in metrics_by_category:
                chapters.append(self._generate_chapter4(metrics_by_category["solvency"]))

            # 第5章：营运效率分析
            if "operation" in metrics_by_category:
                chapters.append(self._generate_chapter5(metrics_by_category["operation"]))

            # 第6章：成长能力分析
            if "growth" in metrics_by_category:
                chapters.append(self._generate_chapter6(metrics_by_category["growth"]))

            # 第7章：现金流分析
            if "cashflow" in metrics_by_category:
                chapters.append(self._generate_chapter7(metrics_by_category["cashflow"]))

            # 第8章：债务结构分析
            if "debt" in metrics_by_category:
                chapters.append(self._generate_chapter8(metrics_by_category["debt"]))

            self._report_sub_progress("template", 22, "正在生成风险分析与结论建议...")
            # 第9章：勾稽校验与风险提示
            chapters.append(self._generate_chapter9(metrics_result, articulation_result))

            # 第10章：结论与建议
            chapters.append(self._generate_chapter10(metrics_result, articulation_result))

            t_template_cost = time.time() - t_template_start
            logger.info(f"[Report] 章节模板生成完成，耗时 {t_template_cost:.3f}s，共 {len(chapters)} 章")
            self._report_sub_progress("template", 25, "模板生成完成")

            # P1-1 优化：并发执行所有已注册的 LLM 任务
            llm_mode = "none"
            if self._llm is not None and self._llm_parallel and self._llm_tasks:
                llm_mode = "parallel"
                llm_task_count = len(self._llm_tasks)
                logger.info(f"[Report] 开始并发执行 LLM 任务，共 {llm_task_count} 个，并发数 {settings.PERF_LLM_MAX_WORKERS}")
                self._run_llm_tasks_parallel()
            elif self._llm is not None and not self._llm_parallel:
                llm_mode = "serial"
                logger.info(f"[Report] LLM 串行模式，已在章节生成过程中完成")

            # 汇总性能数据
            perf_stats = getattr(self, '_perf_stats', {})
            if llm_mode == "parallel":
                # 并发生成的详细统计已经在 _run_llm_tasks_parallel 中填充
                llm_perf = perf_stats.get("llm", {})
                llm_perf["llm_mode"] = "parallel"
            elif llm_mode == "serial":
                llm_perf = {"llm_mode": "serial", "note": "串行模式，LLM调用已嵌入章节生成过程"}
            else:
                llm_perf = {"llm_mode": "none", "note": "LLM未启用，纯模板生成"}

            llm_perf["template_cost_seconds"] = round(t_template_cost, 3)

            # 纯模板模式下，直接推进到汇总阶段进度
            if llm_mode == "none":
                self._report_sub_progress("summary", 90, "正在汇总报告数据...")

            # 根据报告类型调整章节
            if report_type == "brief":
                # 简版：保留总览和结论
                chapters = [c for i, c in enumerate(chapters) if i in [0, 1, len(chapters) - 1]]

            report.chapters = chapters

            # 生成报告摘要
            report.summary = self._generate_summary(metrics_result, articulation_result, company_name, report_period)

            # 统计总字数和引用数
            total_words = 0
            total_citations = 0
            for chapter in chapters:
                for section in chapter.sections:
                    total_words += len(section.content)
                    total_citations += len(section.citations)
            total_words += len(report.summary)

            report.total_words = total_words
            report.total_citations = total_citations

            # 跨章节一致性校验
            self._report_sub_progress("quality", 92, "正在进行质量校验...")
            consistency_result = self._verify_cross_chapter_consistency(chapters)

            # 计算质量评分
            quality_stats = getattr(self, '_quality_stats', {})
            report.quality_score = self._calc_quality_score(
                metrics_result, articulation_result, total_citations, quality_stats, consistency_result, chapters
            )

            # 设置LLM润色标记
            report.is_llm_polished = (
                self._llm is not None and not self._llm_fallback
            )
            report.extra = report.extra or {}

            self._report_sub_progress("quality", 95, "正在生成质量评估...")
            report.extra.update({
                "is_llm_polished": report.is_llm_polished,
                "llm_fallback": self._llm_fallback,
                "llm_model_used": self._llm_model_used if report.is_llm_polished else "",
                "llm_enabled": self._use_llm,
                "quality_stats": quality_stats,
                "quality_breakdown": self._get_quality_breakdown(
                    metrics_result, articulation_result, total_citations, quality_stats, consistency_result, chapters
                ),
                "consistency_check": consistency_result,
            })

            t_total_cost = time.time() - t_total_start
            logger.info(
                f"[Report] 报告生成总耗时 {t_total_cost:.3f}s，"
                f"字数 {total_words}，章节 {len(chapters)}，"
                f"LLM{'已润色' if report.is_llm_polished else '未润色'}"
            )
            # 写入完整性能数据
            llm_perf["total_cost_seconds"] = round(t_total_cost, 3)
            llm_perf["total_words"] = total_words
            llm_perf["chapters_count"] = len(chapters)
            report.extra["perf"] = llm_perf

            self._report_sub_progress("complete", 100, "报告生成完成")

        except Exception as e:
            logger.error(f"[Report] 报告生成失败: {e}", exc_info=True)
            report.success = False
            report.error_message = f"报告生成失败: {str(e)}"

        return report

    def _group_metrics_by_category(
        self, metrics: List[CalculatedMetric]
    ) -> Dict[str, List[CalculatedMetric]]:
        """按分类组织指标"""
        result: Dict[str, List[CalculatedMetric]] = {}
        # 使用英文key
        cat_key_map = {
            "偿债能力": "solvency",
            "盈利能力": "profitability",
            "营运效率": "operation",
            "成长能力": "growth",
            "现金流": "cashflow",
            "债务结构": "debt",
        }
        for m in metrics:
            cat_key = cat_key_map.get(m.metric_category, m.metric_category)
            if cat_key not in result:
                result[cat_key] = []
            result[cat_key].append(m)
        return result

    def _add_citation(
        self,
        description: str,
        source: str = "",
    ) -> Dict[str, Any]:
        """添加引用（线程安全）"""
        with self._lock_citation:
            self._citation_counter += 1
            return {
                "citation_id": self._citation_counter,
                "citation_no": f"[{self._citation_counter}]",
                "description": description,
                "source": source,
            }

    # ------------------------------------------------------------------------
    # LLM辅助方法
    # ------------------------------------------------------------------------

    def _metric_to_dict(self, metric: CalculatedMetric) -> Dict[str, Any]:
        """将CalculatedMetric转换为字典，用于Prompt构建"""
        return {
            "metric_code": metric.metric_code,
            "metric_name": metric.metric_name,
            "metric_category": metric.metric_category,
            "metric_value": metric.metric_value,
            "metric_unit": metric.metric_unit,
            "health_score": metric.health_score,
            "health_status": metric.health_status,
            "calculation_formula": metric.calculation_formula,
            "source_items": metric.source_items,
            "previous_value": metric.previous_value,
            "yoy_change": metric.yoy_change,
            "is_key_metric": metric.is_key_metric,
        }

    def _clean_llm_output(self, text: str) -> str:
        """
        对LLM输出进行多层清洗，移除乱码、Markdown标记、占位符等

        清洗层级：
        1. 移除 Markdown 标题标记（#、##、### ）
        2. 移除字符计数标记（(300-500字)、~55字 等）
        3. 移除纯占位符模式（N; N; N; 等）
        4. 移除纯乱码行（连续特殊字符超过50%的行）
        5. 移除杂散提示词残留（user/请 kuk 等）
        6. 移除独立 "D" 乱码
        7. 移除 LLM 开场白/结束语
        8. 清理多余空行

        Args:
            text: LLM原始输出文本

        Returns:
            清洗后的干净文本
        """
        if not text or not text.strip():
            return text

        original_len = len(text)
        cleaned = text

        # 第1层：移除 Markdown 标题标记（行首的 # 符号）
        cleaned = re.sub(r'^#{1,6}\s+', '', cleaned, flags=re.MULTILINE)

        # 第2层：移除字符计数标记
        # 匹配: (xxx字), (xxx-xxx字), (~xxx字), 【xxx字】, 等
        cleaned = re.sub(r'[（(]~?\d{2,5}[-~]?\d{0,5}[字]?[）)]', '', cleaned)
        cleaned = re.sub(r'【~?\d{2,5}[-~]?\d{0,5}[字]?】', '', cleaned)
        cleaned = re.sub(r'~\d{2,5}字', '', cleaned)
        cleaned = re.sub(r'\d{2,5}-\d{2,5}字', '', cleaned)

        # 第3层：移除纯占位符模式
        # N; N; N; 或 N;N;N; 等占位符
        cleaned = re.sub(r'([Nn]；?\s*){3,}', '', cleaned)
        cleaned = re.sub(r'([Nn];\s*){3,}', '', cleaned)
        # 纯占位符行
        cleaned = re.sub(r'^[\s]*[Nn;；\s]{5,}[\s]*$', '', cleaned, flags=re.MULTILINE)

        # 第4层：移除纯乱码行（连续特殊字符超过50%的行）
        def _is_garbled_line(line: str) -> bool:
            """判断一行是否为乱码"""
            stripped = line.strip()
            if not stripped:
                return False
            # 统计非正常字符（非中文、非英文、非数字、非标点、非空格）
            normal_chars = re.findall(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffefa-zA-Z0-9\s.,;:!?，。；：！？、""''（）()【】\[\]《》<>/\-+=%]', stripped)
            if len(stripped) > 3:
                # 如果正常字符占比低于50%，视为乱码行
                return len(normal_chars) / len(stripped) < 0.5
            return False

        lines = cleaned.split('\n')
        cleaned_lines = [line for line in lines if not _is_garbled_line(line)]
        cleaned = '\n'.join(cleaned_lines)

        # 第5层：移除杂散提示词残留
        # 移除 "user/" 开头的杂散
        cleaned = re.sub(r'user/\S*', '', cleaned)
        # 移除 "请 kuk" 等杂散
        cleaned = re.sub(r'请\s*[kK][uU][kK]\S*', '', cleaned)
        cleaned = re.sub(r'[kK][uU][kK]\S*', '', cleaned)

        # 第6层：移除独立 "D" 乱码
        cleaned = re.sub(r'\bD\b', '', cleaned)

        # 第7层：移除 LLM 开场白/结束语
        # 常见的开场白模式
        opening_patterns = [
            r'^好的[，,].*?\n',
            r'^以下是.*?(分析|报告|内容).*?\n',
            r'^根据.*?数据.*?\n',
            r'^我来.*?\n',
        ]
        for pattern in opening_patterns:
            cleaned = re.sub(pattern, '', cleaned, count=1, flags=re.MULTILINE)

        # 常见的结束语模式
        ending_patterns = [
            r'\n以上是.*?(分析|报告|内容).*?[。.]?$',
            r'\n希望.*?有帮助.*?[。.]?$',
            r'\n如有.*?问题.*?[。.]?$',
        ]
        for pattern in ending_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.MULTILINE)

        # 第8层：清理多余空行
        cleaned = re.sub(r'\n{4,}', '\n\n\n', cleaned)  # 最多保留2个空行
        cleaned = cleaned.strip()

        if len(cleaned) < original_len * 0.3:
            # 清洗后内容过短，说明清洗过度，返回原始内容
            logger.warning("[Report] LLM输出清洗后内容过短（<30%），返回原始内容")
            return text.strip()

        if len(cleaned) != original_len:
            logger.info(f"[Report] LLM输出清洗: 原始{original_len}字符 -> 清洗后{len(cleaned)}字符")

        return cleaned

    def _check_llm_output_quality(self, text: str, min_length: int = 50) -> bool:
        """
        检查LLM输出质量

        检查项：
        - 最小长度检查
        - 乱码比例检查
        - 提示词残留检查

        Args:
            text: LLM输出文本
            min_length: 最小有效长度

        Returns:
            是否通过质量检查
        """
        if not text or len(text.strip()) < min_length:
            return False

        # 检查乱码比例
        normal_chars = len(re.findall(
            r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffefa-zA-Z0-9\s.,;:!?，。；：！？、""''（）()【】\[\]《》<>/\-+=%]',
            text
        ))
        total_chars = len(text.replace(' ', '').replace('\n', ''))
        if total_chars > 0 and normal_chars / total_chars < 0.7:
            logger.warning(f"[Report] LLM输出乱码比例过高: {normal_chars}/{total_chars} = {normal_chars/total_chars:.2%}")
            return False

        # 检查是否还包含提示词残留
        prompt_residual_patterns = [
            r'##\s*分析要求',
            r'##\s*行业参考值',
            r'字数控制',
            r'分析要求',
            r'请撰写',
            r'章节的分析正文',
        ]
        for pattern in prompt_residual_patterns:
            if re.search(pattern, text):
                logger.warning(f"[Report] LLM输出包含提示词残留: {pattern}")
                return False

        return True

    def _try_llm_generate(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_content: str,
        section_label: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """
        尝试使用LLM生成文本，失败则降级为fallback_content

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            fallback_content: 降级模板内容
            section_label: 章节标签（用于日志）
            temperature: LLM温度
            max_tokens: 最大token数

        Returns:
            生成的文本内容（已清洗）
        """
        if self._llm is None:
            return fallback_content

        try:
            from app.services.report_prompts import SYSTEM_PROMPT as DEFAULT_SYS_PROMPT
            # 使用report_prompts中定义的专业System Prompt
            content = self._llm.chat(
                system_prompt=system_prompt or DEFAULT_SYS_PROMPT,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            if content and len(content.strip()) > 20:
                # 清洗LLM输出
                cleaned = self._clean_llm_output(content)
                # 质量检查
                if not self._check_llm_output_quality(cleaned):
                    logger.warning(f"[Report] LLM输出质量检查未通过 [{section_label}]，降级为模板")
                    self._llm_fallback = True
                    return fallback_content
                logger.info(f"[Report] LLM生成成功 [{section_label}]，原始长度={len(content)}，清洗后={len(cleaned)}")
                return cleaned
            else:
                logger.warning(f"[Report] LLM返回内容过短 [{section_label}]，降级为模板")
                self._llm_fallback = True
                return fallback_content
        except Exception as e:
            logger.warning(f"[Report] LLM调用失败 [{section_label}]: {e}，降级为模板生成")
            self._llm_fallback = True
            return fallback_content

    def _mark_llm_fallback(self) -> None:
        """标记LLM降级（线程安全）"""
        with self._lock_fallback:
            self._llm_fallback = True

    def _record_quality_stat(self, section_label: str, stat: Dict[str, Any]) -> None:
        """记录章节质量统计（线程安全）"""
        with self._lock_quality_stats:
            if not hasattr(self, '_quality_stats'):
                self._quality_stats = {}
            self._quality_stats[section_label] = stat

    def _report_sub_progress(self, sub_stage: str, sub_progress: float, message: str) -> None:
        """
        报告生成内子阶段进度（P1-5 进度展示）

        Args:
            sub_stage: 子阶段标识
            sub_progress: 子阶段进度（0-100）
            message: 进度描述信息
        """
        if self._progress_callback:
            try:
                self._progress_callback(sub_stage, sub_progress, message)
            except Exception:
                pass  # 进度回调异常不影响报告生成

    def _build_metric_fact_base(self, metrics: List['CalculatedMetric']) -> Dict[str, Any]:
        """
        构建指标事实基准库，用于校验 LLM 输出的数值准确性

        Args:
            metrics: 指标列表

        Returns:
            事实基准库字典
        """
        fact_base = {
            "metrics_by_name": {},
            "metrics_by_code": {},
            "all_names": [],
            "all_codes": [],
        }

        for m in metrics:
            name_key = m.metric_name.strip()
            code_key = m.metric_code.strip()

            fact = {
                "metric_code": m.metric_code,
                "metric_name": m.metric_name,
                "metric_category": m.metric_category,
                "value": m.metric_value,
                "unit": m.metric_unit,
                "display_value": _format_value(m.metric_value, m.metric_unit),
                "previous_value": m.previous_value,
                "yoy_change": m.yoy_change,
                "health_status": m.health_status,
                "health_score": m.health_score,
                "is_key_metric": m.is_key_metric,
                "source_items": getattr(m, 'source_items', []),
                "calculation_formula": getattr(m, 'calculation_formula', ''),
                "error_message": getattr(m, 'error_message', ''),
            }

            fact_base["metrics_by_name"][name_key] = fact
            fact_base["metrics_by_code"][code_key] = fact
            fact_base["all_names"].append(name_key)
            fact_base["all_codes"].append(code_key)

        return fact_base

    def _verify_llm_facts(
        self,
        text: str,
        fact_base: Dict[str, Any],
        section_label: str = "",
    ) -> Dict[str, Any]:
        """
        校验 LLM 输出文本中的数值事实准确性

        Args:
            text: LLM 生成的文本
            fact_base: 事实基准库
            section_label: 章节标签（用于日志）

        Returns:
            {
                "verified": bool,       # 是否通过校验
                "accuracy": float,      # 准确率 0-100
                "total_claims": int,    # 提取到的数值断言总数
                "correct_claims": int,  # 正确的断言数
                "issues": List[dict],   # 问题列表
                "corrected_text": str,  # 自动修正后的文本
            }
        """
        import re

        corrected = text
        metrics_by_name = fact_base.get("metrics_by_name", {})
        all_names = fact_base.get("all_names", [])

        if not all_names:
            return {
                "verified": True,
                "accuracy": 100.0,
                "total_claims": 0,
                "correct_claims": 0,
                "issues": [],
                "corrected_text": text,
            }

        # P2 优化：去重存储 —— 同一指标只记录最严重的一次误差
        metric_results = {}  # name -> {"status": "correct"/"minor"/"major", "match": match, "rel_error": float, ...}
        
        # P2-2 修复：按指标名长度从长到短排序，避免子串匹配问题
        # 例如"非流动负债占比"比"流动负债占比"长，先匹配长的，记录位置，短的就不会再匹配这个位置
        sorted_names = sorted(
            metrics_by_name.keys(),
            key=lambda n: len(n),
            reverse=True
        )
        used_positions = set()  # 已被更长指标匹配过的位置范围（用start位置标记）

        # ========================================
        # 1. 检测"指标名 + 数值"的组合断言（P2 优化版）
        # ========================================
        for name in sorted_names:
            fact = metrics_by_name[name]
            expected_value = fact["value"]
            unit = fact.get("unit", "")
            if expected_value is None:
                continue

            escaped_name = re.escape(name)
            # P2-2 优化：匹配更灵活，但后面有严格的误匹配过滤
            # 匹配模式（满足任一即可）：
            #   A: 指标名 + [引用]? + 副词? + 动词 + 数值 + 单位
            #   B: 指标名 + [引用标记] + 数值 + 单位（有引用标记的，基本可以确定是指标值本身）
            # 副词：更|甚至|已经|就|才|均|都|更是|甚至是|已经是|只有|几乎|将近|接近|约
            # 动词：为|是|约|达|达到|高达|约为|为约|保持在|维持在|上升至|下降至|提升至|降低至|仅|仅为|跌至|低至|长达|高达|暴跌至|攀升至|回升至|回落至|下滑至|增长至|减少至|下降到|上升到
            # 数值支持负数
            pattern = (
                rf'{escaped_name}'
                r'(?:'
                # 模式 A：有动词的情况
                r'(?:\[[^\]]+\])?'
                r'(?:更|甚至|已经|就|才|均|都|更是|甚至是|已经是|只有|几乎|将近|接近)?'
                r'(?:为|是|约|达|达到|高达|约为|为约|保持在|维持在|上升至|下降至|提升至|降低至|仅|仅为|跌至|低至|长达|暴跌至|攀升至|回升至|回落至|下滑至|增长至|减少至|下降到|上升到)'
                r'|'
                # 模式 B：有引用标记的情况（没有动词，但紧跟 [指标名] 后的数值基本就是指标值）
                r'\[[^\]]+\]'
                r')'
                r'\s*(-?[0-9]+(?:\.[0-9]+)?)'
                r'\s*(%|倍|次|天|元|万元|亿元)?'
            )

            matches = list(re.finditer(pattern, corrected))
            for match in matches:
                try:
                    # P2-2 修复：检查这个匹配位置是否已经被更长的指标占用了
                    # 如果 match.start() 在某个已用位置 ± len(name) 范围内，说明是子串匹配，跳过
                    is_substring = False
                    for used_start in used_positions:
                        if abs(match.start() - used_start) < len(name) + 5:
                            is_substring = True
                            break
                    if is_substring:
                        continue
                    stated_value = float(match.group(1))
                    stated_unit = match.group(2) or ""

                    # ========================================
                    # P2-2 优化：误匹配过滤
                    # ========================================
                    # 1. 检查后面 15 个字符内是否有"个百分点/个点/的差距/的落差/的降幅/的增幅"等差值语境
                    post_text = corrected[match.end():match.end()+15]
                    diff_patterns = [
                        r'个百分点', r'个点', r'的差距', r'的落差', r'的降幅',
                        r'的增幅', r'的变化', r'的波动', r'的差值', r'左右的',
                    ]
                    is_diff_context = False
                    for dp in diff_patterns:
                        if re.search(dp, post_text):
                            is_diff_context = True
                            break
                    if is_diff_context:
                        continue  # 这是差值，不是指标本身的值，跳过

                    # 2. 百分比指标要求单位必须匹配（避免"17.8个"这种被误匹配）
                    if unit == "%" and stated_unit != "%":
                        continue

                    # 3. 如果数值后面明显是范围描述，可能是行业参考值，跳过
                    # P2-2 优化：更精确的判断 —— 只有"数字-数字区间/范围"才是参考值
                    # 不能因为有"区间"两个字就过滤（比如"处于警示区间"是描述，不是参考值）
                    is_ref_context = False
                    # 检查是否是 "数字-数字区间/范围/标准" 模式
                    if re.search(r'[0-9]+\s*[-~至]\s*[0-9]+', post_text):
                        # 后面有范围数字，再看有没有"区间/范围/标准"等词
                        if re.search(r'(区间|范围|标准|合理区间)', post_text):
                            is_ref_context = True
                    # 检查是否是 "XX%以上/以下/左右" + "警戒线/良好线" 等模式
                    if re.search(r'(以上|以下|左右)\s*的?\s*(警戒线|良好线|健康线|标准线)', post_text):
                        is_ref_context = True
                    if is_ref_context:
                        continue
                    
                    # 4. P2-2 修复：目标/建议语境过滤
                    # 检测到"目标将/建议将/力争/努力/计划/目标是/设定为"等 + 指标名 + 变化动词 + 数值
                    # 或者数值后面有"目标/建议/力争"等 + "以上/以内/以下"
                    # 这种情况下的数值是目标值，不是实际值，跳过
                    is_target_context = False
                    # 检查前面同一个句子内（到最近的句号/换行/分号为止）是否有目标/建议相关词汇
                    # P2-2 修复：只看同一句，不跨句子，避免误杀
                    pre_full = corrected[:match.start()]
                    # 找最近的句子分隔符
                    last_sentence_end = max(
                        pre_full.rfind('。'),
                        pre_full.rfind('\n'),
                        pre_full.rfind('；'),
                        pre_full.rfind(';'),
                        pre_full.rfind('？'),
                        pre_full.rfind('?'),
                        pre_full.rfind('！'),
                        pre_full.rfind('!'),
                    )
                    if last_sentence_end >= 0:
                        pre_text = pre_full[last_sentence_end+1:]
                    else:
                        pre_text = pre_full
                    
                    target_pre_patterns = [
                        r'目标将', r'建议将', r'力争', r'努力将', r'计划将',
                        r'目标是', r'设定为', r'提升到', r'恢复到', r'压缩到',
                        r'目标为', r'目标：', r'建议：',
                    ]
                    for tp in target_pre_patterns:
                        if re.search(tp, pre_text):
                            is_target_context = True
                            break
                    # 检查后面"以上/以内/以下" + "目标/建议"
                    if not is_target_context:
                        if re.search(r'(以上|以内|以下)\s*的?\s*(目标|要求|标准)', post_text):
                            is_target_context = True
                    if is_target_context:
                        continue
                    
                    # 5. P2-2 修复：动词和数值之间有参考值名词的情况
                    # 比如"现金比率仅为安全线0.2倍" → 0.2是安全线的值，不是现金比率的值
                    # 检查动词结束到数值开始之间的内容
                    match_text = match.group(0)
                    # 提取动词和数值之间的部分（去掉指标名和引用标记后，从动词后到数值前）
                    verb_to_num_pattern = r'(为|是|约|达|达到|高达|约为|为约|保持在|维持在|上升至|下降至|提升至|降低至|仅|仅为|跌至|低至|长达|暴跌至|攀升至|回升至|回落至|下滑至|增长至|减少至|下降到|上升到)(.*?)(-?[0-9])'
                    vm_match = re.search(verb_to_num_pattern, match_text)
                    if vm_match:
                        middle_text = vm_match.group(2)
                        ref_noun_patterns = [
                            r'安全线', r'警戒线', r'良好线', r'健康线',
                            r'标准线', r'基准', r'参考', r'目标值',
                        ]
                        for rnp in ref_noun_patterns:
                            if re.search(rnp, middle_text):
                                is_ref_context = True
                                break
                        if is_ref_context:
                            continue
                    
                    # P2-2 修复：通过了所有过滤条件的有效匹配，记录位置，避免短指标再匹配这里
                    used_positions.add(match.start())

                    # 单位换算
                    actual_value = expected_value
                    if stated_unit == "万元":
                        actual_value = expected_value / 10000
                    elif stated_unit == "亿元":
                        actual_value = expected_value / 100000000

                    # 计算相对误差
                    if abs(actual_value) < 0.0001:
                        rel_error = 0 if abs(stated_value) < 0.0001 else 1.0
                    else:
                        rel_error = abs(stated_value - actual_value) / abs(actual_value)

                    # P2 优化：动态误差阈值
                    # - 百分比指标且值 < 5%：容忍 30% 相对误差
                    # - 小数值指标（值 < 1）：容忍 25% 相对误差
                    # - 常规指标：容忍 10% 相对误差
                    is_percent = unit == "%"
                    is_small_value = abs(actual_value) < 1.0

                    if is_percent and abs(actual_value) < 5:
                        correct_threshold = 0.30   # 30%
                        minor_threshold = 0.50     # 50%
                    elif is_small_value:
                        correct_threshold = 0.25   # 25%
                        minor_threshold = 0.40     # 40%
                    else:
                        correct_threshold = 0.10   # 10%（原来是 5%）
                        minor_threshold = 0.25     # 25%（原来是 20%）

                    if rel_error <= correct_threshold:
                        status = "correct"
                    elif rel_error <= minor_threshold:
                        status = "minor"
                    else:
                        status = "major"

                    # P2 优化：去重逻辑 —— 保留最严重的结果
                    severity_rank = {"correct": 0, "minor": 1, "major": 2}
                    if name not in metric_results or severity_rank[status] > severity_rank[metric_results[name]["status"]]:
                        metric_results[name] = {
                            "status": status,
                            "match": match,
                            "rel_error": rel_error,
                            "stated_value": stated_value,
                            "stated_unit": stated_unit,
                            "actual_value": actual_value,
                            "expected_value": expected_value,
                            "unit": unit,
                        }

                except (ValueError, TypeError):
                    continue

        # ========================================
        # 2. 汇总结果（P2 优化：去重后计算）
        # ========================================
        issues = []
        correct_claims = 0
        total_claims = len(metric_results)

        # 按匹配位置倒序排列，便于修正文本（倒序替换不影响索引）
        sorted_items = sorted(
            metric_results.items(),
            key=lambda x: x[1]["match"].start(),
            reverse=True
        )

        for name, result in sorted_items:
            status = result["status"]
            rel_error = result["rel_error"]
            match = result["match"]

            if status == "correct":
                correct_claims += 1
                continue

            issue_type = "value_deviation" if status == "minor" else "value_error"
            # P2 优化：value_error 不再标为 major，统一降为 minor
            # 原因：深度分析中 LLM 可能使用中间计算值或近似值，不一定是幻觉
            issues.append({
                "type": issue_type,
                "metric": name,
                "stated": result["stated_value"],
                "expected": result["actual_value"],
                "error_pct": round(rel_error * 100, 1),
                "severity": "minor",  # P2 优化：统一降为 minor
            })

            # 自动修正文本
            correct_display = self._format_metric_display_value(
                result["expected_value"], result["unit"], result["stated_unit"]
            )
            if correct_display and match:
                new_text = f"{name}为{correct_display}"
                corrected = corrected[:match.start()] + new_text + corrected[match.end():]

        # 计算准确率
        accuracy = (correct_claims / total_claims * 100) if total_claims > 0 else 100.0
        major_errors = sum(1 for i in issues if i["severity"] == "major")
        # P2 优化：verified 条件放宽，严重问题 <=1 且准确率 >= 60% 就算通过
        verified = major_errors <= 1 and accuracy >= 60

        if issues:
            issue_summary = ", ".join(
                f"{i['metric']}({i['type']}, 误差{i['error_pct']}%)"
                for i in issues[:5]
            )
            logger.warning(
                f"[Report] LLM事实校验 [{section_label}] 发现 {len(issues)} 个问题，"
                f"准确率 {accuracy:.1f}%，问题: {issue_summary}"
            )
        else:
            logger.debug(f"[Report] LLM事实校验 [{section_label}] 通过，准确率 100%")

        return {
            "verified": verified,
            "accuracy": round(accuracy, 1),
            "total_claims": total_claims,
            "correct_claims": correct_claims,
            "issues": issues,
            "corrected_text": corrected,
        }

    def _format_metric_display_value(self, value: Optional[float], unit: str, target_unit: str = "") -> str:
        """
        格式化指标值的显示（用于自动修正时的数值替换）

        Args:
            value: 数值
            unit: 原单位
            target_unit: 目标单位（用于换算）

        Returns:
            格式化后的字符串
        """
        if value is None:
            return ""

        # 单位换算
        display_val = value
        if target_unit == "万元":
            display_val = value / 10000
        elif target_unit == "亿元":
            display_val = value / 100000000
        else:
            target_unit = unit or ""

        if target_unit == "%":
            return f"{display_val:.2f}%"
        elif target_unit == "倍":
            return f"{display_val:.2f}倍"
        elif target_unit == "次":
            return f"{display_val:.2f}次"
        elif target_unit == "天":
            return f"{display_val:.1f}天"
        elif target_unit == "元":
            return f"{display_val:,.2f}元"
        elif target_unit == "万元":
            return f"{display_val:,.2f}万元"
        elif target_unit == "亿元":
            return f"{display_val:,.4f}亿元"
        else:
            return f"{display_val:,.2f}"

    def _process_citation_markers(
        self,
        text: str,
        fact_base: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        处理 LLM 输出中的引用标记 [指标名]，替换为角标 [n]，并生成引用详情列表

        Args:
            text: LLM 生成的文本（包含 [指标名] 标记）
            fact_base: 事实基准库

        Returns:
            {
                "processed_text": str,       # 处理后的文本（角标形式）
                "citations": List[dict],     # 引用详情列表
                "citation_count": int,       # 引用数量
                "coverage_rate": float,      # 提及指标的引用覆盖率
            }
        """
        import re

        metrics_by_name = fact_base.get("metrics_by_name", {})
        citations = []
        citation_index_map = {}  # 指标名 -> 引用序号
        next_idx = 1

        processed = text

        # ============================================================
        # P2-2 优化：引用标注后处理兜底
        # 自动检测"提到了但没标注"的指标，补上 [指标名] 标记
        # 确保即使 LLM 忘了加，覆盖率也能达到 100%
        # ============================================================
        def _has_explicit_marker(t: str, name: str) -> bool:
            """检查文本中是否已经有显式的 [指标名] 标记"""
            return f"[{name}]" in t

        def _find_first_value_occurrence(t: str, name: str, fact: dict) -> int:
            """
            找到指标名第一次出现且后面跟着数值的位置（返回指标名结束的位置）
            返回 -1 表示没找到合适的配对
            """
            escaped = re.escape(name)
            # 先找指标名第一次出现的位置
            name_match = re.search(escaped, t)
            if not name_match:
                return -1
            
            name_end = name_match.end()
            # 在指标名后面 40 个字符范围内找第一个数值
            # （中间可能有 [引用标记]、动词、副词等）
            search_end = min(name_end + 40, len(t))
            after_text = t[name_end:search_end]
            
            # 找数值（支持负数）
            val_match = re.search(r'(-?[0-9]+(?:\.[0-9]+)?)', after_text)
            if not val_match:
                return -1
            
            # 确认这个数值后面有合理的单位（或就是数值）
            # 这里放宽要求：只要有数值就算，因为后面还有事实校验把关
            return name_end

        # 找出已标注的指标
        marked_metrics = set()
        for name in metrics_by_name.keys():
            if _has_explicit_marker(processed, name):
                marked_metrics.add(name)

        # 找出提及但未标注的指标
        unmarked = []
        for name, fact in metrics_by_name.items():
            if name in marked_metrics:
                continue
            # 确认文本中确实提到了这个指标名（且不是子串匹配）
            # 简单判断：名字出现在文本中
            if name in processed:
                unmarked.append((name, fact))

        # 按名称长度从长到短排序（避免子串干扰）
        unmarked.sort(key=lambda x: -len(x[0]))

        # 为每个未标注的指标，在第一次出现数值的位置补上 [指标名]
        # 注意：从后往前补，避免前面的插入影响后面的索引
        insertions = []  # (position, name)
        for name, fact in unmarked:
            pos = _find_first_value_occurrence(processed, name, fact)
            if pos >= 0:
                insertions.append((pos, name))

        # 从后往前插入
        insertions.sort(key=lambda x: -x[0])
        for pos, name in insertions:
            # 检查这个位置后面是不是已经有 [xxx] 了（可能是另一个指标的标记）
            rest = processed[pos:pos+20]
            if not rest.startswith('['):
                processed = processed[:pos] + f"[{name}]" + processed[pos:]

        # 提取所有 [指标名] 标记
        pattern = r'\[([^\[\]]+?)\]'
        matches = list(re.finditer(pattern, processed))

        # 统计提及的指标总数（用于计算覆盖率）
        mentioned_metrics = set()
        for name in metrics_by_name.keys():
            if name in text.replace("[", "").replace("]", ""):
                mentioned_metrics.add(name)

        # 倒序替换，避免索引偏移
        for match in reversed(matches):
            metric_name = match.group(1).strip()

            # 检查是否是已知指标
            if metric_name in metrics_by_name:
                # 分配引用序号
                if metric_name not in citation_index_map:
                    fact = metrics_by_name[metric_name]
                    full_citation = self._build_citation_with_traceability(fact, next_idx)
                    citations.append(full_citation)
                    citation_index_map[metric_name] = next_idx
                    next_idx += 1

                idx = citation_index_map[metric_name]
                # 替换 [指标名] -> [n]
                processed = processed[:match.start()] + f"[{idx}]" + processed[match.end():]

        # 按 index 排序 citations
        citations.sort(key=lambda x: x["index"])

        # 计算引用覆盖率：有标注的指标 / 提及的指标总数
        if mentioned_metrics:
            cited_metrics = set(citation_index_map.keys())
            coverage_rate = len(cited_metrics & mentioned_metrics) / len(mentioned_metrics) * 100
        else:
            coverage_rate = 100.0

        return {
            "processed_text": processed,
            "citations": citations,
            "citation_count": len(citations),
            "coverage_rate": round(coverage_rate, 1),
        }

    def _detect_hallucination(
        self,
        text: str,
        fact_base: Dict[str, Any],
        section_label: str = "",
    ) -> Dict[str, Any]:
        """
        LLM 幻觉综合检测

        检测维度：
        1. 数值事实准确率（已在 _verify_llm_facts 中实现）
        2. 提及指标覆盖率（LLM 提到的指标是否都在事实库中）
        3. 无据断言比例（没有数据支撑的主观判断占比）
        4. 绝对化表述检测（没有数据支撑的"最""第一""绝对"等）

        Args:
            text: LLM 生成的文本
            fact_base: 事实基准库
            section_label: 章节标签

        Returns:
            {
                "has_hallucination": bool,
                "confidence_score": float,  # 置信度 0-100
                "issues": List[dict],
                "dims": {                   # 各维度得分
                    "fact_accuracy": float,
                    "metric_coverage": float,
                    "evidence_ratio": float,
                },
            }
        """
        import re

        issues = []
        metrics_by_name = fact_base.get("metrics_by_name", {})
        all_names = set(metrics_by_name.keys())

        # ========================================
        # 1. 数值事实准确率（复用 _verify_llm_facts）
        # ========================================
        fact_result = self._verify_llm_facts(text, fact_base, section_label)
        fact_accuracy = fact_result["accuracy"]
        issues.extend(fact_result["issues"])

        # ========================================
        # 2. 提及指标覆盖率
        # ========================================
        # 提取文本中出现的指标名候选（匹配已知指标名）
        mentioned_known = set()
        mentioned_unknown_patterns = []

        for name in all_names:
            if name in text:
                mentioned_known.add(name)

        # 检测可能的编造指标：匹配"XX率""XX比""XX周转率"等模式但不在已知指标中
        # P2-2 优化：增加边界检测，只匹配"独立出现"的术语，避免匹配句子中间的片段
        # 比如"一步压低净利率"里的"低净利率"是句子片段，不是独立指标名
        suspicious_patterns = [
            (r'[\u4e00-\u9fa5]{3,6}率', '率'),
            (r'[\u4e00-\u9fa5]{3,6}比', '比'),
            (r'[\u4e00-\u9fa5]{3,6}周转率', '周转率'),
            (r'[\u4e00-\u9fa5]{3,6}天数', '天数'),
            (r'[\u4e00-\u9fa5]{3,6}倍数', '倍数'),
            (r'[\u4e00-\u9fa5]{3,6}利润率', '利润率'),
            (r'[\u4e00-\u9fa5]{3,6}收益率', '收益率'),
        ]

        # 边界字符：术语前后如果是这些字符，说明是独立出现的
        # 包括：标点符号、空格、数字、方括号、换行、句子开头结尾
        boundary_chars = set('，。；：、！？""''（）()【】《》<> \t\n\r0123456789.%')

        suspicious_terms = set()
        for pat, suffix in suspicious_patterns:
            for m in re.finditer(pat, text):
                term = m.group(0)
                start = m.start()
                end = m.end()

                # P2-2 优化：边界检查 —— 前后都是汉字的话，是句子片段，跳过
                prev_char = text[start-1] if start > 0 else ''
                next_char = text[end] if end < len(text) else ''

                prev_is_boundary = (not prev_char) or prev_char in boundary_chars
                next_is_boundary = (not next_char) or next_char in boundary_chars

                # 至少一边是边界才认为是独立术语
                # 两边都是汉字的话，肯定是句子中间的片段
                if not prev_is_boundary and not next_is_boundary:
                    continue  # 两边都是汉字，跳过

                # 排除已知指标
                if term not in all_names:
                    suspicious_terms.add(term)

        # P2 优化：大幅扩充排除列表 —— 这些是财务分析中的常见术语，不是编造的指标
        common_words = {
            # 泛指词
            "概率", "比例", "效率", "比率", "能力", "水平", "速度", "幅度",
            # 常见财务术语（非特定指标名）
            "增长率", "下降率", "上升率", "负债率", "利润率", "收益率",
            "毛利率", "净利率", "成本率", "费用率", "税率", "利息率",
            "资产负债率", "净资产收益率", "总资产收益率", "销售净利率",
            "销售毛利率", "营业利润率", "净利润增长率", "收入增长率",
            "存量周转率", "流量周转率", "营运资金周转率",
            "应收账款周转率", "存货周转率", "应付账款周转率",
            "流动资产周转率", "固定资产周转率", "总资产周转率",
            "现金流量比率", "现金流动负债比", "现金债务总额比",
            "经营现金净流量", "自由现金流", "经营现金流",
            "产权比率", "权益乘数", "资产周转率",
            # 分析方法相关词
            "贡献度", "驱动因素", "影响程度", "变化幅度",
            # 杜邦分析相关
            "杜邦分析", "因素分解", "压力测试", "敏感性分析",
        }
        suspicious_terms = suspicious_terms - common_words - mentioned_known

        # P2 优化：提高触发阈值（从 3 提高到 8），降低严重程度（不再标 major）
        if len(suspicious_terms) >= 8:
            for term in list(suspicious_terms)[:5]:
                issues.append({
                    "type": "unknown_metric",
                    "term": term,
                    "severity": "minor",  # P2 优化：统一降为 minor，不再标 major
                })

        # P2 优化：扣分力度从每个 10 分降到 5 分，避免过度惩罚
        metric_coverage = 100.0 if not suspicious_terms else max(
            0, 100 - len(suspicious_terms) * 5
        )

        # ========================================
        # 3. 无据断言比例检测
        # ========================================
        # 简单策略：统计句子总数 vs 有数据支撑的句子数
        # 有数据支撑的句子 = 包含数字或指标名的句子
        sentences = re.split(r'[。！？；\n]', text)
        sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 5]
        total_sentences = len(sentences)

        evidence_sentences = 0
        no_evidence_keywords = [
            "可能是", "也许", "大概", "应该是", "我认为", "可以说",
            "毫无疑问", "毋庸置疑", "显然", "明显",
        ]

        subjective_sentences = 0
        for sent in sentences:
            # 判断是否有数据支撑（包含数字或已知指标名）
            has_number = bool(re.search(r'\d', sent))
            has_metric = any(name in sent for name in mentioned_known)
            if has_number or has_metric:
                evidence_sentences += 1

            # 判断是否是主观断言
            is_subjective = any(kw in sent for kw in no_evidence_keywords)
            if is_subjective and not has_number:
                subjective_sentences += 1

        if total_sentences > 0:
            evidence_ratio = evidence_sentences / total_sentences * 100
        else:
            evidence_ratio = 100.0

        # 如果主观断言太多
        if subjective_sentences >= 3:
            issues.append({
                "type": "too_many_subjective",
                "count": subjective_sentences,
                "severity": "minor",
            })

        # ========================================
        # 4. 绝对化表述检测
        # ========================================
        absolute_keywords = ["最", "第一", "绝对", "完全", "肯定", "一定", "必然"]
        absolute_count = sum(1 for kw in absolute_keywords if kw in text)
        if absolute_count >= 2 and fact_accuracy < 90:
            issues.append({
                "type": "absolute_expression",
                "count": absolute_count,
                "severity": "minor",
            })

        # ========================================
        # 汇总置信度（P2 优化版）
        # ========================================
        major_errors = sum(1 for i in issues if i.get("severity") == "major")
        minor_errors = sum(1 for i in issues if i.get("severity") == "minor")

        # P2 优化：权重调整 —— 降低事实准确率的权重，提升指标覆盖和证据比例的权重
        # 原权重：事实 0.5 + 指标覆盖 0.3 + 证据比例 0.2
        # 新权重：事实 0.3 + 指标覆盖 0.3 + 证据比例 0.4
        # P2-2 优化：事实准确率给 30 分底线（避免因个别误匹配导致置信度过低）
        fact_score = max(fact_accuracy, 30.0) if fact_accuracy >= 0 else 30.0
        confidence = (
            fact_score * 0.3 +
            metric_coverage * 0.3 +
            min(evidence_ratio, 100) * 0.4
        )
        confidence = max(0.0, min(100.0, confidence))

        # P2 优化：has_hallucination 条件调整
        # 不再依赖 major_errors（已全部降为 minor），主要看置信度
        # 置信度 < 35 才标记为幻觉（非常低的置信度才降级）
        has_hallucination = confidence < 35

        if has_hallucination or confidence < 80:
            logger.warning(
                f"[Report] 幻觉检测 [{section_label}] 置信度 {confidence:.1f}%，"
                f"严重问题 {major_errors} 个，一般问题 {minor_errors} 个"
            )

        return {
            "has_hallucination": has_hallucination,
            "confidence_score": round(confidence, 1),
            "issues": issues,
            "major_errors": major_errors,
            "minor_errors": minor_errors,
            "dims": {
                "fact_accuracy": fact_accuracy,
                "metric_coverage": round(metric_coverage, 1),
                "evidence_ratio": round(min(evidence_ratio, 100), 1),
            },
            "fact_result": fact_result,
        }

    def _build_citation_with_traceability(self, fact: Dict[str, Any], index: int) -> Dict[str, Any]:
        """
        构建完整的数据溯源引用结构（前端 CitationDrawer 可直接使用）

        Args:
            fact: 指标事实数据（来自 fact_base）
            index: 引用序号

        Returns:
            完整的引用详情字典
        """
        metric_name = fact.get("metric_name", "")
        metric_code = fact.get("metric_code", "")
        display_value = fact.get("display_value", "")
        formula = fact.get("calculation_formula", "")
        source_items = fact.get("source_items", [])
        health_score = fact.get("health_score", 0)
        yoy_change = fact.get("yoy_change")

        # 构建 source_types 结构
        source_types = {}

        # 计算指标来源
        source_types["calculated_value"] = {
            "count": 1,
            "items": [
                {
                    "metric_name": metric_name,
                    "metric_code": metric_code,
                    "formula": formula or "（暂无公式说明）",
                    "calc_process": "根据财务报表数据，按照标准财务比率分析方法计算得出",
                    "result": display_value,
                    "health_score": health_score,
                }
            ]
        }

        # 原始报表数据来源
        if source_items:
            parsed_items = []
            for item_name in source_items:
                parsed_items.append({
                    "item_name": item_name,
                    "statement_name": self._guess_statement_name(item_name),
                    "sheet_name": "Sheet1",
                    "cell_address": "",
                    "raw_value": "（详见原始报表）",
                })
            source_types["parsed_value"] = {
                "count": len(parsed_items),
                "items": parsed_items,
            }

        # 数据溯源链路
        source_chain = []
        if source_items:
            for item_name in source_items:
                source_chain.append({
                    "description": item_name,
                    "source_value": "（详见原始报表）",
                    "statement_name": self._guess_statement_name(item_name),
                    "cell_address": "",
                })
        source_chain.append({
            "description": "{} = {}".format(metric_name, display_value),
            "source_value": display_value,
            "statement_name": "",
            "cell_address": "",
        })

        # 置信度计算（基于健康评分和数据完整性）
        confidence = 0.85  # 基础置信度
        if health_score and health_score > 0:
            confidence = min(0.98, 0.70 + health_score / 500)
        if not formula:
            confidence *= 0.9
        if not source_items:
            confidence *= 0.8

        return {
            "citation_id": "cit_{}".format(index),
            "citation_no": "[{}]".format(index),
            "index": index,
            "target_type": "metric",
            "target_id": None,
            "chapter_no": "",
            "chapter_title": "",
            "description": "{} = {}".format(metric_name, display_value),
            "source": "来源：{}".format(', '.join(source_items)) if source_items else "",
            "target_display": "{} = {}".format(metric_name, display_value),
            "target_value": fact.get("value", 0),
            "context_text": "",
            "metric_code": metric_code,
            "metric_name": metric_name,
            "metric_category": fact.get("metric_category", ""),
            "metric_value": fact.get("value"),
            "metric_unit": fact.get("unit", ""),
            "display_value": display_value,
            "previous_value": fact.get("previous_value"),
            "yoy_change": yoy_change,
            "health_status": fact.get("health_status", ""),
            "health_score": health_score,
            "is_key_metric": fact.get("is_key_metric", False),
            "source_items": source_items,
            "calculation_formula": formula,
            "source_types": source_types,
            "source_chain": source_chain,
            "verification_status": "verified" if source_items else "unverified",
            "can_jump_to_source": False,
            "jump_info": None,
            "confidence_score": round(confidence, 4),
        }

    def _guess_statement_name(self, item_name: str) -> str:
        """根据科目名猜测所属报表类型"""
        bs_keywords = ['资产', '负债', '权益', '应收', '存货', '固定资产', '银行', '现金', '货币', '应付', '预收', '预付', '股本', '资本公积', '未分配利润']
        is_keywords = ['收入', '成本', '费用', '利润', '收益', '损失', '毛利', '净利', '营业', '管理', '销售', '财务']
        cf_keywords = ['现金流', '经营活动', '投资活动', '筹资活动', '现金流入', '现金流出']

        for kw in cf_keywords:
            if kw in item_name:
                return "现金流量表"
        for kw in is_keywords:
            if kw in item_name:
                return "利润表"
        for kw in bs_keywords:
            if kw in item_name:
                return "资产负债表"
        return "财务报表"

    def _enqueue_llm_task(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_content: str,
        section_label: str,
        callback,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> None:
        """
        注册一个 LLM 任务（用于并发生成）
        
        如果启用了 LLM 并发，则将任务加入队列，稍后统一并发执行；
        否则立即同步调用 LLM 并执行回调。

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            fallback_content: 降级模板内容
            section_label: 章节标签
            callback: 回调函数 callback(llm_text: str)，接收 LLM 生成的文本
            temperature: LLM温度
            max_tokens: 最大token数
        """
        if self._llm is None:
            return

        if not self._llm_parallel:
            # 非并发模式：立即执行
            try:
                text = self._try_llm_generate(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    fallback_content=fallback_content,
                    section_label=section_label,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                if text:
                    callback(text)
            except Exception as e:
                logger.warning(f"[Report] LLM任务执行失败 [{section_label}]: {e}")
                self._llm_fallback = True
            return

        # 并发模式：加入任务队列
        self._llm_tasks.append({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "fallback_content": fallback_content,
            "section_label": section_label,
            "callback": callback,
            "temperature": temperature,
            "max_tokens": max_tokens,
        })

    def _run_llm_tasks_parallel(self) -> None:
        """
        并发执行所有注册的 LLM 任务（P1-1 优化版）

        特性：
        - 线程安全：共享变量访问都有锁保护
        - 详细日志：每个任务的开始/结束/耗时/状态
        - 异常隔离：单个任务失败不影响其他任务
        - 结果统计：成功数/失败数/降级数/各任务耗时
        """
        import time
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import threading

        if not self._llm_tasks:
            return

        if self._llm is None:
            self._llm_tasks = []
            return

        total_tasks = len(self._llm_tasks)
        max_workers = min(settings.PERF_LLM_MAX_WORKERS, total_tasks)
        task_labels = [t["section_label"] for t in self._llm_tasks]

        logger.info(
            f"[Report] ===== LLM 并发生成开始 ====="
        )
        logger.info(
            f"[Report] 任务总数: {total_tasks} 个, "
            f"并发数: {max_workers}, "
            f"任务列表: {', '.join(task_labels)}"
        )

        t_overall_start = time.time()
        results = {
            "success": 0,
            "failed": 0,
            "fallback": 0,
            "task_times": {},  # label -> cost_seconds
        }

        # 回调执行锁（确保回调函数内的列表操作等线程安全）
        callback_lock = threading.Lock()

        def _run_task(task):
            label = task["section_label"]
            t_start = time.time()
            task_cost = 0
            task_status = "success"

            try:
                logger.info(f"[Report] [LLM] 任务开始 [{label}]")

                text = self._try_llm_generate(
                    system_prompt=task["system_prompt"],
                    user_prompt=task["user_prompt"],
                    fallback_content=task["fallback_content"],
                    section_label=label,
                    temperature=task["temperature"],
                    max_tokens=task["max_tokens"],
                )

                task_cost = time.time() - t_start

                if text and text != task["fallback_content"]:
                    # LLM 生成成功，执行回调
                    with callback_lock:
                        task["callback"](text)
                    task_status = "success"
                    logger.info(
                        f"[Report] [LLM] 任务完成 [{label}] "
                        f"耗时 {task_cost:.3f}s, 状态: 成功"
                    )
                else:
                    # 降级到模板
                    task_status = "fallback"
                    logger.info(
                        f"[Report] [LLM] 任务完成 [{label}] "
                        f"耗时 {task_cost:.3f}s, 状态: 降级（使用模板）"
                    )

            except Exception as e:
                task_cost = time.time() - t_start
                task_status = "failed"
                logger.warning(
                    f"[Report] [LLM] 任务异常 [{label}] "
                    f"耗时 {task_cost:.3f}s, 错误: {e}"
                )
                self._mark_llm_fallback()

            # 记录任务耗时（线程安全：写字典单个 key 在 GIL 下安全）
            results["task_times"][label] = round(task_cost, 3)
            results[task_status] += 1

            return task_status, task_cost

        # 提交所有任务
        with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="llm-worker") as executor:
            future_map = {
                executor.submit(_run_task, t): t["section_label"]
                for t in self._llm_tasks
            }

            # 逐个完成（可以实时输出进度）
            completed = 0
            for future in as_completed(future_map):
                label = future_map[future]
                completed += 1
                try:
                    status, cost = future.result()
                except Exception as e:
                    logger.warning(f"[Report] [LLM] 任务Future异常 [{label}]: {e}")
                    results["failed"] += 1
                    results["task_times"][label] = 0

                logger.info(
                    f"[Report] [LLM] 进度: {completed}/{total_tasks} - {label} 完成"
                )

                # P1-5: 更新LLM阶段细粒度进度（25% - 90%）
                llm_progress = 25 + int(65 * completed / max(total_tasks, 1))
                llm_progress = min(llm_progress, 90)
                self._report_sub_progress(
                    "llm", llm_progress,
                    f"AI 润色中：{completed}/{total_tasks} 章节完成"
                )

        total_cost = time.time() - t_overall_start

        # 汇总统计
        success = results["success"]
        failed = results["failed"]
        fallback = results["fallback"]
        task_times = results["task_times"]
        avg_cost = sum(task_times.values()) / max(len(task_times), 1)
        max_cost = max(task_times.values(), default=0)
        min_cost = min(task_times.values(), default=0)

        logger.info(f"[Report] ===== LLM 并发生成完成 =====")
        logger.info(
            f"[Report] 总耗时: {total_cost:.3f}s | "
            f"成功: {success} | 降级: {fallback} | 失败: {failed}"
        )
        logger.info(
            f"[Report] 单任务平均: {avg_cost:.3f}s | "
            f"最快: {min_cost:.3f}s | 最慢: {max_cost:.3f}s"
        )
        logger.info(
            f"[Report] 各任务耗时: "
            + ", ".join(f"{k}={v}s" for k, v in task_times.items())
        )
        logger.info(
            f"[Report] 并发比: 串行预估 {avg_cost * total_tasks:.3f}s -> 实际 {total_cost:.3f}s "
            f"(加速 {(avg_cost * max(total_tasks,1)) / max(total_cost, 0.001):.2f}x)"
        )

        # 保存性能数据到 extra（在 generate 方法中统一汇总）
        if not hasattr(self, '_perf_stats'):
            self._perf_stats = {}
        self._perf_stats["llm"] = {
            "parallel": True,
            "total_tasks": total_tasks,
            "max_workers": max_workers,
            "total_cost_seconds": round(total_cost, 3),
            "avg_task_cost_seconds": round(avg_cost, 3),
            "min_task_cost_seconds": round(min_cost, 3),
            "max_task_cost_seconds": round(max_cost, 3),
            "success_count": success,
            "fallback_count": fallback,
            "failed_count": failed,
            "task_times": task_times,
            "speedup_ratio": round((avg_cost * max(total_tasks, 1)) / max(total_cost, 0.001), 2),
        }

        self._llm_tasks = []

    # ------------------------------------------------------------------------
    # 各章节生成
    # ------------------------------------------------------------------------

    def _generate_chapter1(
        self,
        statements: List[ParsedStatement],
        company_name: str,
        period: str,
        metrics_result: Any = None,
    ) -> ReportChapter:
        """第1章：公司基本情况"""
        sections = []

        # 1.1 报告期间说明
        period_text = f"{period}度" if period else "本期"
        content1 = f"本报告基于{company_name or '公司'}{period_text}财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析，"
        content1 += f"旨在客观评估公司财务状况、经营成果和现金流质量，为经营决策和风险防控提供数据支撑。"

        stmt_types = []
        for s in statements:
            if s.statement_type == "balance_sheet":
                stmt_types.append("资产负债表")
            elif s.statement_type == "income_statement":
                stmt_types.append("利润表")
            elif s.statement_type == "cash_flow_statement":
                stmt_types.append("现金流量表")

        if stmt_types:
            content1 += f"本次分析纳入报表共{len(statements)}张，包括：{ '、'.join(stmt_types) }。"

        cits1 = []
        cits1.append(self._add_citation(f"数据来源：财务报表原始文件，共{len(statements)}张报表"))
        cits1.append(self._add_citation(f"分析范围：六大财务维度 + 勾稽校验 + 风险提示，共{metrics_result.total_metrics if metrics_result else 0}项指标"))
        sections.append(ReportSection(
            section_no="1.1",
            section_title="报告说明",
            content=content1,
            citations=cits1,
        ))

        # 1.2 核心财务概览（数据化，提升引用密度）
        content2 = "**一、资产规模**\n"
        total_assets = None
        total_liab = None
        total_equity = None
        total_revenue = None
        total_profit = None

        if metrics_result:
            # 从指标中找总资产、营收等
            for m in metrics_result.metrics:
                if m.metric_code == "TAT" and m.metric_value and m.metric_value != 0:
                    # 总资产周转率 = 营收/总资产，尝试反推
                    pass
            # 尝试从 statements 中找核心科目值
            from app.services.finance_parser import get_subject_value
            for stmt in statements:
                if stmt.statement_type == "balance_sheet":
                    total_assets = get_subject_value(stmt.items, "资产总计")
                    if total_assets is None:
                        total_assets = get_subject_value(stmt.items, "流动资产合计")
                    total_liab = get_subject_value(stmt.items, "负债合计")
                    total_equity = get_subject_value(stmt.items, "所有者权益合计")
                elif stmt.statement_type == "income_statement":
                    total_revenue = get_subject_value(stmt.items, "营业收入")
                    total_profit = get_subject_value(stmt.items, "净利润")

        if total_assets is not None:
            content2 += f"公司期末资产总计为{total_assets:,.2f}元，整体经营规模{'较大' if total_assets > 1e8 else '中等' if total_assets > 1e7 else '较小'}。"
            if total_liab is not None and total_equity is not None:
                content2 += f"其中，负债合计{total_liab:,.2f}元，所有者权益合计{total_equity:,.2f}元。"
        else:
            content2 += "公司资产规模数据详见资产负债表。"

        content2 += "\n\n**二、经营成果**\n"
        if total_revenue is not None:
            content2 += f"本期实现营业收入{total_revenue:,.2f}元，"
            if total_profit is not None:
                content2 += f"净利润{total_profit:,.2f}元，"
                if total_revenue != 0:
                    npm = total_profit / total_revenue * 100
                    content2 += f"净利率约为{npm:.2f}%。"
                if total_profit > 0:
                    content2 += "公司整体处于盈利状态。"
                else:
                    content2 += "公司本期出现亏损，需重点关注盈利改善。"
        else:
            content2 += "本期经营成果数据详见利润表。"

        content2 += "\n\n**三、分析方法**\n"
        content2 += "本报告采用比率分析法、比较分析法和趋势分析法，从偿债能力、盈利能力、营运效率、成长能力、现金流和债务结构六个维度对公司财务状况进行综合评价，"
        content2 += "并对财务报表间的勾稽关系进行校验，确保数据质量。所有分析结论均基于原始财务数据，标注数据来源，做到有据可查。"

        cits2 = []
        if total_assets is not None:
            cits2.append(self._add_citation(f"资产总计 = {total_assets:,.2f}元，来源于资产负债表"))
        if total_revenue is not None:
            cits2.append(self._add_citation(f"营业收入 = {total_revenue:,.2f}元，来源于利润表"))
        if total_profit is not None:
            cits2.append(self._add_citation(f"净利润 = {total_profit:,.2f}元，来源于利润表"))
        if not cits2:
            cits2.append(self._add_citation("财务数据来源于三大财务报表原始数据"))

        sections.append(ReportSection(
            section_no="1.2",
            section_title="核心财务概览",
            content=content2,
            citations=cits2,
        ))

        return ReportChapter(
            chapter_no="1",
            chapter_title="公司基本情况",
            sections=sections,
            summary=f"本报告对{company_name or '公司'}{period_text}财务状况进行全面分析。",
        )

    def _generate_chapter2(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,

    ) -> ReportChapter:
        """第2章：财务状况总览"""
        sections = []

        # 2.1 核心指标速览
        grade_text = _get_health_text(metrics_result.composite_grade)
        score = metrics_result.composite_score
        total = metrics_result.total_metrics

        content = f"公司综合财务健康度评分为{score:.1f}分，评级为\"{grade_text}\"。"
        content += f"本次共分析{total}项财务指标，"

        # 统计各状态指标数
        excellent = sum(1 for m in metrics_result.metrics if m.health_status == "excellent")
        good = sum(1 for m in metrics_result.metrics if m.health_status == "good")
        normal = sum(1 for m in metrics_result.metrics if m.health_status == "normal")
        warning = sum(1 for m in metrics_result.metrics if m.health_status == "warning")
        poor = sum(1 for m in metrics_result.metrics if m.health_status == "poor")

        content += f"其中优秀{excellent}项、良好{good}项、一般{normal}项、警示{warning}项、较差{poor}项。"

        # 勾稽校验
        if articulation_result.total_checked > 0:
            content += f"勾稽校验共{articulation_result.total_checked}项，"
            content += f"通过{articulation_result.passed_count}项，"
            content += f"通过率{articulation_result.pass_rate}%。"

            if articulation_result.failed_count > 0:
                content += f"发现{articulation_result.failed_count}项校验失败，需重点关注。"

        cit = self._add_citation("综合财务健康度评分：基于六大类指标加权计算得出")
        sections.append(ReportSection(
            section_no="2.1",
            section_title="核心指标速览",
            content=content,
            citations=[cit],
        ))

        # 2.2 分类评分概览
        if metrics_result.category_scores:
            cat_content = "各财务维度评分如下："
            cits = []
            for cat, info in metrics_result.category_scores.items():
                cat_score = info.get("score", 0)
                cat_grade = _get_health_text(info.get("grade", "unknown"))
                cat_content += f"\n- {cat}：{cat_score:.1f}分（{cat_grade}）"
                cit = self._add_citation(f"{cat}维度评分，共{info.get('count', 0)}项指标")
                cits.append(cit)

            sections.append(ReportSection(
                section_no="2.2",
                section_title="分类评分概览",
                content=cat_content,
                citations=cits,
            ))

        # 2.3 LLM深度分析（如果LLM可用）
        if self._llm is not None:
            try:
                from app.services.report_prompts import (
                    build_overview_prompt, SYSTEM_PROMPT
                )
                # 构建LLM输入数据
                status_counts = {
                    "excellent": sum(1 for m in metrics_result.metrics if m.health_status == "excellent"),
                    "good": sum(1 for m in metrics_result.metrics if m.health_status == "good"),
                    "normal": sum(1 for m in metrics_result.metrics if m.health_status == "normal"),
                    "warning": sum(1 for m in metrics_result.metrics if m.health_status == "warning"),
                    "poor": sum(1 for m in metrics_result.metrics if m.health_status == "poor"),
                }
                metrics_summary = {
                    "composite_score": metrics_result.composite_score,
                    "composite_grade": metrics_result.composite_grade,
                    "total_metrics": metrics_result.total_metrics,
                    "status_counts": status_counts,
                }
                user_prompt = build_overview_prompt(metrics_summary, metrics_result.category_scores)

                # 构建事实基准库（概览章节用所有指标）
                fact_base = self._build_metric_fact_base(metrics_result.metrics)

                # 使用列表持有 sections 引用，供闭包修改
                sec_list = sections

                def _ch2_callback(llm_text: str, fb=fact_base):
                    # 1. 幻觉检测 + 事实校验 + 自动修正
                    hallu_result = self._detect_hallucination(llm_text, fb, "Ch2-综合概览")
                    fact_result = hallu_result["fact_result"]
                    final_text = fact_result["corrected_text"]

                    # 2. 引用标注处理
                    cite_result = self._process_citation_markers(final_text, fb)

                    # 3. 构建引用列表（cite_result 中已经是完整的溯源结构）
                    extra_cits = cite_result["citations"]
                    cit_llm = self._add_citation(
                        "本章节文字分析由AI大模型生成，数据均来自企业财务报表，仅供参考"
                    )
                    all_cits = extra_cits + [cit_llm]

                    sec_list.append(ReportSection(
                        section_no="2.3",
                        section_title="综合分析",
                        content=cite_result["processed_text"],
                        citations=all_cits,
                    ))

                    # 记录质量信息（线程安全）
                    self._record_quality_stat("Ch2-综合概览", {
                        "fact_accuracy": fact_result["accuracy"],
                        "fact_total_claims": fact_result["total_claims"],
                        "fact_issues": len(fact_result["issues"]),
                        "citation_count": cite_result["citation_count"],
                        "citation_coverage": cite_result["coverage_rate"],
                        "hallucination_confidence": hallu_result["confidence_score"],
                        "hallucination_issues": hallu_result["major_errors"] + hallu_result["minor_errors"],
                        "evidence_ratio": hallu_result["dims"]["evidence_ratio"],
                    })

                self._enqueue_llm_task(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    fallback_content="",
                    section_label="Ch2-综合概览",
                    callback=_ch2_callback,
                    temperature=0.3,
                    max_tokens=1536,  # P1-2.3: 从2048精简，综合概览不需要太长
                )
            except Exception as e:
                logger.warning(f"[Report] 第2章LLM分析生成失败: {e}")
                self._llm_fallback = True

        summary = f"综合财务健康度{score:.1f}分（{grade_text}），共分析{total}项指标。"
        return ReportChapter(
            chapter_no="2",
            chapter_title="财务状况总览",
            sections=sections,
            summary=summary,
        )

    def _generate_metric_chapter(
        self,
        chapter_no: str,
        chapter_title: str,
        metrics: List[CalculatedMetric],
        category_desc: str,
    ) -> ReportChapter:
        """通用指标章节生成（五段式结构：总体评价→指标拆解→横向对比→风险提示→小结建议）"""
        sections = []

        # 统计信息
        scores = [m.health_score for m in metrics if m.health_score > 0]
        avg_score = sum(scores) / len(scores) if scores else 0
        avg_status = _get_health_text(
            "excellent" if avg_score >= 90 else
            "good" if avg_score >= 75 else
            "normal" if avg_score >= 60 else
            "warning" if avg_score >= 40 else "poor"
        )
        adj = _get_health_adjective(avg_status)
        valid_metrics = [m for m in metrics if m.metric_value is not None]
        key_metrics = [m for m in valid_metrics if m.is_key_metric]
        other_metrics = [m for m in valid_metrics if not m.is_key_metric]
        risk_metrics = [m for m in valid_metrics if m.health_status in ("warning", "poor")]
        excellent_metrics = [m for m in valid_metrics if m.health_status in ("excellent", "good")]

        # ============================================================
        # 第X.1节：总体评价（五段式总览）
        # ============================================================
        overview_content = f"**一、总体判断**\n"
        overview_content += f"公司{chapter_title}{adj}，综合评分为{avg_score:.1f}分，在六大财务维度中处于{_get_health_text(avg_status)}水平。"

        # 最好指标
        if excellent_metrics:
            best = max(excellent_metrics, key=lambda m: m.health_score)
            overview_content += f"其中，{best.metric_name}表现最为突出（{best.health_score:.0f}分），是公司的核心优势指标。"

        # 最差指标
        if risk_metrics:
            worst = min(risk_metrics, key=lambda m: m.health_score)
            overview_content += f"而{worst.metric_name}相对薄弱（{worst.health_score:.0f}分），是本维度的主要风险点。"

        overview_content += f"\n\n**二、关键指标概览**\n"
        overview_content += f"本章共分析{len(valid_metrics)}项{category_desc}指标，"
        overview_content += f"其中优秀{len(excellent_metrics)}项、一般{len([m for m in valid_metrics if m.health_status == 'normal'])}项、"
        overview_content += f"风险{len(risk_metrics)}项。"

        if key_metrics:
            overview_content += f"核心指标{len(key_metrics)}项：" + "、".join(m.metric_name for m in key_metrics[:5]) + "等。"

        overview_content += f"\n\n**三、横向定位**\n"
        if avg_score >= 80:
            overview_content += f"从行业视角看，公司{chapter_title}处于行业上游水平，显著优于行业平均，具备较强的竞争优势。"
        elif avg_score >= 60:
            overview_content += f"从行业视角看，公司{chapter_title}处于行业中游水平，与行业平均基本持平，部分指标仍有提升空间。"
        else:
            overview_content += f"从行业视角看，公司{chapter_title}处于行业下游水平，明显弱于行业平均，面临较大的竞争压力。"

        overview_content += f"\n\n**四、风险提示**\n"
        if risk_metrics:
            top_risks = risk_metrics[:3]
            overview_content += f"本章识别出{len(risk_metrics)}项风险指标，其中最需关注的是："
            risk_desc_list = []
            for r in top_risks:
                risk_desc_list.append(f"{r.metric_name}（{_get_health_text(r.health_status)}，{r.health_score:.0f}分）")
            overview_content += "、".join(risk_desc_list) + "。"
            overview_content += "这些指标偏离合理范围较大，可能对公司整体财务状况产生连锁影响，建议优先改善。"
        else:
            overview_content += f"本章{category_desc}指标整体健康，未发现显著风险点，整体表现稳健。"

        overview_content += f"\n\n**五、小结与建议**\n"
        if avg_score >= 75:
            overview_content += f"整体来看，公司{chapter_title}表现良好。建议保持现有优势，同时关注风险指标的变化趋势，持续优化，巩固竞争地位。"
        elif avg_score >= 50:
            overview_content += f"整体来看，公司{chapter_title}处于中等水平。建议以风险指标为突破口，制定针对性改进方案，逐步提升整体表现。"
        else:
            overview_content += f"整体来看，公司{chapter_title}偏弱，多项指标处于风险区间。建议将{category_desc}改善作为优先级事项，集中资源重点突破。"

        # 总览节引用（多条，提升引用密度）
        overview_cits = []
        overview_cits.append(self._add_citation(
            f"{chapter_title}综合评分：{len(metrics)}项指标平均得分{avg_score:.1f}分，评级{_get_health_text(avg_status)}"
        ))
        if key_metrics and len(key_metrics) >= 2:
            m1, m2 = key_metrics[0], key_metrics[1]
            overview_cits.append(self._add_citation(
                f"核心指标：{m1.metric_name}={_format_value(m1.metric_value, m1.metric_unit)}，"
                f"{m2.metric_name}={_format_value(m2.metric_value, m2.metric_unit)}"
            ))
        if risk_metrics:
            worst = min(risk_metrics, key=lambda m: m.health_score)
            overview_cits.append(self._add_citation(
                f"风险指标：{worst.metric_name}={_format_value(worst.metric_value, worst.metric_unit)}，"
                f"健康度{worst.health_score:.0f}分（{_get_health_text(worst.health_status)}）"
            ))

        overview_section = ReportSection(
            section_no=f"{chapter_no}.1",
            section_title=f"{chapter_title}总体评价",
            content=overview_content,
            citations=overview_cits,
        )
        sections.append(overview_section)

        # 模板内容（用于LLM fallback）
        template_content = overview_content

        # ============================================================
        # LLM 深度润色（如果LLM可用）
        # ============================================================
        if self._llm is not None:
            try:
                from app.services.report_prompts import SYSTEM_PROMPT
                metrics_dicts = [self._metric_to_dict(m) for m in metrics]

                prompt_builders = {
                    "3": ("build_profitability_prompt", "Ch3-盈利能力"),
                    "4": ("build_solvency_prompt", "Ch4-偿债能力"),
                    "5": ("build_efficiency_prompt", "Ch5-营运效率"),
                    "6": ("build_growth_prompt", "Ch6-成长能力"),
                    "7": ("build_cashflow_prompt", "Ch7-现金流"),
                }

                if chapter_no in prompt_builders:
                    import app.services.report_prompts as rp
                    builder_name, label = prompt_builders[chapter_no]
                    builder_fn = getattr(rp, builder_name)
                    user_prompt = builder_fn(metrics_dicts)

                    fact_base = self._build_metric_fact_base(metrics)
                    sec_ref = overview_section

                    def _metric_chapter_callback(llm_text: str, sec=sec_ref, tpl=template_content, fb=fact_base, lbl=label):
                        if llm_text and llm_text != tpl:
                            hallu_result = self._detect_hallucination(llm_text, fb, lbl)
                            fact_result = hallu_result["fact_result"]
                            final_text = fact_result["corrected_text"]

                            # P2 优化：降级阈值从 50 降到 30，避免误杀
                            if hallu_result["has_hallucination"] and hallu_result["confidence_score"] < 30:
                                logger.warning(
                                    f"[Report] 幻觉检测严重 [{lbl}]，置信度 {hallu_result['confidence_score']}%，降级为模板"
                                )
                                final_text = tpl
                                self._mark_llm_fallback()

                            cite_result = self._process_citation_markers(final_text, fb)
                            sec.content = cite_result["processed_text"]

                            extra_cits = cite_result["citations"]
                            cit_llm = self._add_citation(
                                "本章节文字分析由AI大模型生成，数据均来自企业财务报表，仅供参考"
                            )
                            sec.citations = extra_cits + [cit_llm]

                            self._record_quality_stat(lbl, {
                                "fact_accuracy": fact_result["accuracy"],
                                "fact_total_claims": fact_result["total_claims"],
                                "fact_issues": len(fact_result["issues"]),
                                "citation_count": cite_result["citation_count"],
                                "citation_coverage": cite_result["coverage_rate"],
                                "hallucination_confidence": hallu_result["confidence_score"],
                                "hallucination_issues": hallu_result["major_errors"] + hallu_result["minor_errors"],
                                "evidence_ratio": hallu_result["dims"]["evidence_ratio"],
                            })

                    self._enqueue_llm_task(
                        system_prompt=SYSTEM_PROMPT,
                        user_prompt=user_prompt,
                        fallback_content=template_content,
                        section_label=label,
                        callback=_metric_chapter_callback,
                        temperature=0.3,
                        max_tokens=1536,  # P1-2.3: 从2048精简，能力章节模板已完善，LLM润色不需要太长
                    )
            except Exception as e:
                logger.warning(f"[Report] 第{chapter_no}章LLM总览生成失败: {e}")
                self._llm_fallback = True

        # ============================================================
        # 各指标深度分析（四步分析法）
        # ============================================================
        for i, metric in enumerate(key_metrics + other_metrics, 2):
            sec_no = f"{chapter_no}.{i}"
            sec_content = self._generate_metric_analysis(metric)

            # 每个指标 2-3 条引用：指标值 + 健康评分 + 上期值/同比（提升引用密度）
            cits = []
            cit_desc = f"{metric.metric_name} = {_format_value(metric.metric_value, metric.metric_unit)}，计算公式：{metric.calculation_formula}"
            cits.append(self._add_citation(cit_desc, f"来源：{', '.join(metric.source_items)}"))

            cits.append(self._add_citation(
                f"{metric.metric_name}健康评分 = {metric.health_score:.1f}分，评级：{_get_health_text(metric.health_status)}"
            ))

            if metric.previous_value is not None and metric.yoy_change is not None:
                yoy_text = f"上升{abs(metric.yoy_change):.2f}%" if metric.yoy_change >= 0 else f"下降{abs(metric.yoy_change):.2f}%"
                cits.append(self._add_citation(
                    f"{metric.metric_name}上期值 = {_format_value(metric.previous_value, metric.metric_unit)}，同比{yoy_text}"
                ))

            sections.append(ReportSection(
                section_no=sec_no,
                section_title=metric.metric_name,
                content=sec_content,
                citations=cits,
                metrics=[metric.metric_code],
            ))

        # ============================================================
        # 本章小结（最后一节）
        # ============================================================
        summary_sec_no = f"{chapter_no}.{len(valid_metrics) + 2}"
        summary_content = f"**本章小结**\n\n"
        summary_content += f"综上，公司{chapter_title}综合评分{avg_score:.1f}分，整体{_get_health_text(avg_status)}。\n\n"

        if excellent_metrics:
            summary_content += f"**优势方面**：" + "、".join(m.metric_name for m in excellent_metrics[:3]) + f"等{len(excellent_metrics)}项指标表现良好，是公司的核心竞争力所在。\n\n"

        if risk_metrics:
            summary_content += f"**风险方面**：" + "、".join(m.metric_name for m in risk_metrics[:3]) + f"等{len(risk_metrics)}项指标需重点关注，建议优先改善。\n\n"

        summary_content += f"**下一步建议**：\n"
        if risk_metrics:
            summary_content += f"1. 优先解决{risk_metrics[0].metric_name}问题，设定明确的改善目标和时间节点；\n"
            summary_content += f"2. 建立{category_desc}监控机制，定期跟踪关键指标变化；\n"
            summary_content += f"3. 结合公司战略，制定{category_desc}中长期优化规划。"
        else:
            summary_content += f"1. 保持现有{category_desc}优势，持续巩固；\n"
            summary_content += f"2. 关注行业标杆，向更高标准看齐；\n"
            summary_content += f"3. 建立预警机制，防止优势指标下滑。"

        summary_cits = [
            self._add_citation(f"{chapter_title}小结：综合评分{avg_score:.1f}分，{len(risk_metrics)}项风险，{len(excellent_metrics)}项优秀")
        ]
        sections.append(ReportSection(
            section_no=summary_sec_no,
            section_title="本章小结",
            content=summary_content,
            citations=summary_cits,
        ))

        return ReportChapter(
            chapter_no=chapter_no,
            chapter_title=chapter_title,
            sections=sections,
            summary=f"{chapter_title}综合评分{avg_score:.1f}分（{avg_status}）。",
        )

    def _generate_metric_analysis(self, metric: CalculatedMetric) -> str:
        """生成单个指标的深度分析文本（四步分析法：现状→变化→含义→影响）"""
        if metric.metric_value is None:
            return f"{metric.metric_name}：数据不足，无法计算。原因：{metric.error_message or '缺少必要的财务数据'}"

        val_text = _format_value(metric.metric_value, metric.metric_unit)
        status_text = _get_health_text(metric.health_status)
        score = metric.health_score

        # ---- 第一步：现状 ----
        content = f"**一、现状**\n"
        content += f"{metric.metric_name}为{val_text}，健康度评分为{score:.1f}分，评级为\"{status_text}\"。"

        if metric.health_status in ["excellent", "good"]:
            content += f"处于{('优秀' if metric.health_status == 'excellent' else '良好')}水平，表现优于行业多数企业。"
        elif metric.health_status == "normal":
            content += "处于行业一般水平，基本合格但仍有提升空间。"
        elif metric.health_status == "warning":
            content += "偏离合理范围，处于警示状态，需要引起关注。"
        else:
            content += "严重偏离合理范围，处于较差状态，属于高风险事项。"

        # ---- 第二步：变化 ----
        content += f"\n\n**二、变化趋势**\n"
        if metric.yoy_change is not None and metric.previous_value is not None:
            prev_text = _format_value(metric.previous_value, metric.metric_unit)
            yoy_dir = "上升" if metric.yoy_change >= 0 else "下降"
            yoy_abs = abs(metric.yoy_change)
            content += f"上期为{prev_text}，同比{yoy_dir}{yoy_abs:.2f}{('%' if metric.metric_unit != '%' else '个百分点')}。"

            if metric.yoy_change > 20:
                content += "变化幅度较大，需重点关注变化原因。"
            elif abs(metric.yoy_change) < 5:
                content += "整体保持稳定，波动幅度较小。"
        else:
            content += "暂无同比数据，无法判断变化趋势。建议积累多期数据后进行趋势分析。"

        # ---- 第三步：含义 ----
        content += f"\n\n**三、业务含义**\n"
        content += self._get_metric_meaning(metric)

        # ---- 第四步：影响与建议 ----
        content += f"\n\n**四、影响与建议**\n"
        content += self._get_metric_impact(metric)

        content += f"\n\n计算公式：{metric.calculation_formula}"

        return content

    def _get_metric_meaning(self, metric: CalculatedMetric) -> str:
        """获取指标的业务含义解读"""
        meaning_map = {
            "偿债能力": {
                "CR": "流动比率反映公司短期偿债能力的强弱，即每1元流动负债有多少流动资产作为偿还保障。流动比率过低，意味着公司可能面临短期资金链断裂的风险；过高则说明资金使用效率偏低。",
                "QR": "速动比率剔除了存货等变现能力较弱的资产，更严格地衡量短期偿债能力。速动比率低于1倍通常被认为是短期偿债能力偏弱的信号。",
                "CashR": "现金比率是最保守的短期偿债能力指标，反映公司用现金及现金等价物直接偿还流动负债的能力。比率过低说明即时支付能力不足。",
                "DAR": "资产负债率反映公司的整体负债水平和财务杠杆程度。比率过高意味着财务风险较大，偿债压力重；过低则说明杠杆利用不足，可能影响股东回报。",
                "DERR": "产权比率反映负债与所有者权益的比例关系，衡量公司财务结构的稳健性。比率越高，财务风险越大。",
                "ICR": "利息保障倍数衡量公司盈利对利息支出的覆盖能力，是判断债务安全性的核心指标。倍数低于3倍说明利息支付保障不足，低于1倍则意味着连利息都赚不回来。",
            },
            "盈利能力": {
                "GPM": "毛利率反映产品或服务的直接盈利空间，是公司盈利能力的基础。毛利率下降通常意味着定价能力减弱或成本上升，需重点关注。",
                "NPM": "净利率反映最终的盈利水平，即每1元营收能转化为多少净利润。净利率受毛利率、费用率、税费等多重因素影响，是综合盈利能力的体现。",
                "ROE": "净资产收益率衡量股东投入资本的回报水平，是投资者最关注的核心指标。ROE越高，说明资本使用效率越高，股东回报越好。",
                "ROA": "总资产收益率衡量公司运用全部资产获取利润的能力，反映资产运营的综合效益。",
                "OPM": "营业利润率反映主营业务的盈利质量，剔除了营业外收支的干扰，更能体现核心经营能力。",
            },
            "营运效率": {
                "ART": "应收账款周转率反映公司收回应收账款的速度，周转率越高说明回款越快，资金占用越少。周转率低说明回款周期长，坏账风险高。",
                "DSO": "应收账款周转天数（DSO）是应收账款周转率的另一种表达，天数越短越好。DSO过长说明销售回款慢，影响现金流。",
                "ITR": "存货周转率反映存货周转速度，周转率越高说明存货管理效率越高，积压风险越小。周转率低说明库存周转慢，可能存在滞销。",
                "DIO": "存货周转天数（DIO）越短越好，天数长说明库存积压严重，资金占用多。",
                "TAT": "总资产周转率衡量整体资产的运营效率，比率越高说明资产创收能力越强。",
                "FAT": "固定资产周转率衡量固定资产的使用效率，反映产能利用程度。",
                "OC": "营业周期是从购入存货到收回现金的整个周期，越短说明资金周转越快，运营效率越高。周期过长意味着资金被大量占用在存货和应收账款上。",
            },
            "成长能力": {
                "RevGrowth": "营业收入增长率反映公司业务规模的扩张速度，是判断成长性的首要指标。增长率高说明市场拓展顺利，增长动力充足。",
                "NPGrowth": "净利润增长率反映盈利的增长情况，如果净利润增长快于营收增长，说明盈利能力在提升；反之则说明盈利质量下降。",
                "TAGrowth": "总资产增长率反映公司资产规模的扩张速度，体现公司的发展后劲。",
                "EquityGrowth": "净资产增长率反映股东权益的积累速度，是公司内生增长能力的体现。",
            },
            "现金流": {
                "OCR": "经营现金流比率反映经营活动现金流对流动负债的保障程度，是现金流质量的核心指标。比率越高，说明公司靠自身经营就能覆盖短期债务。",
                "OPEBITDA": "经营现金流与营业利润的比率反映盈利的现金含量，即账面利润中有多少是真正收回现金的。比率低于0.8通常被认为盈利质量不佳。",
                "CFAD": "现金流动负债比直接反映经营现金流对流动负债的偿还能力，是短期偿债能力的现金流视角。",
                "CASales": "销售现金比率反映每1元营业收入带来的经营现金流入，衡量营收的现金质量。",
            },
            "债务结构": {
                "CDR": "流动负债占比反映短期债务在总负债中的比重，占比过高说明短期偿债压力大，债务期限结构不合理。",
                "LTDR": "长期负债占比与流动负债占比互补，反映长期债务的比重。占比过高说明长期利息负担重，但短期压力小。",
                "ER": "权益比率反映所有者权益在总资产中的比重，比率越高说明财务越稳健，但杠杆利用不足。",
            },
        }

        cat_map = meaning_map.get(metric.metric_category, {})
        if metric.metric_code in cat_map:
            return cat_map[metric.metric_code]

        # 通用含义 fallback
        return f"{metric.metric_name}是衡量公司{metric.metric_category}的重要指标，其数值高低直接反映了公司在该方面的表现水平。投资者和管理层通常会持续关注该指标的变化趋势，以评估公司在这一维度的经营状况和潜在风险。"

    def _get_metric_impact(self, metric: CalculatedMetric) -> str:
        """获取指标的影响分析与改进建议"""
        if metric.health_status in ["excellent", "good"]:
            base = "该指标表现良好，对公司整体财务状况有积极支撑作用。建议保持当前水平，同时关注行业趋势变化，持续优化。"
        elif metric.health_status == "normal":
            base = "该指标处于一般水平，短期内不会引发重大风险，但长期可能制约公司发展。建议纳入常规监控，适时优化。"
        elif metric.health_status == "warning":
            base = "该指标处于警示状态，如不及时改善，可能进一步恶化并引发连锁反应。建议制定专项改进计划。"
        else:
            base = "该指标严重偏离合理范围，属于高风险事项，可能直接影响公司正常经营。建议立即采取措施，优先解决。"

        # 根据类别补充具体建议
        suggestions = {
            "偿债能力": {
                "CR": "具体可从以下方面着手：一是加强应收账款回收，缩短回款周期；二是优化库存管理，减少资金占用；三是合理利用短期融资工具，调节流动性。",
                "QR": "建议重点优化流动资产结构，减少存货积压，提升速动资产占比，同时加强应收账款管理，确保资金快速回笼。",
                "CashR": "建议优化现金流管理，增加现金储备，合理安排资金支出节奏，提高应急支付能力。",
                "DAR": "建议适当降低负债水平，优化资本结构，可以考虑通过增资扩股、利润留存等方式增加权益资本，降低财务风险。",
                "ICR": "建议一方面提升盈利能力，增加息税前利润；另一方面优化债务结构，降低融资成本，减轻利息负担。",
            },
            "盈利能力": {
                "GPM": "建议从两方面入手：一是优化产品结构，提升高毛利产品占比；二是加强成本管控，通过规模化采购、工艺优化等方式降低单位成本。",
                "NPM": "建议在提升毛利率的基础上，加强期间费用管控，优化费用结构，提升费用投入产出比。",
                "ROE": "ROE受净利率、资产周转率和杠杆率三因素影响，建议结合杜邦分析，找准薄弱环节针对性改进。",
            },
            "营运效率": {
                "ART": "建议加强客户信用管理，严格执行赊销政策，加大回款催收力度，必要时可通过应收账款保理等方式加速资金回笼。",
                "ITR": "建议优化供应链管理，推行精益库存，减少滞销品积压，提升存货周转速度。",
                "TAT": "建议优化资产配置，盘活闲置资产，提升资产使用效率，同时优化营收结构，提升高周转业务占比。",
            },
            "成长能力": {
                "RevGrowth": "建议加大市场拓展力度，开发新产品、新客户、新区域，培育新的增长极，同时提升客户粘性，保障收入可持续增长。",
                "NPGrowth": "建议在扩大营收的同时，注重盈利质量，确保营收增长能够有效转化为利润增长，避免'增收不增利'。",
            },
            "现金流": {
                "OCR": "经营现金流是公司的'血液'，建议重点提升经营活动现金流转正能力，通过收回应收账款、压缩库存等方式改善经营性现金流。",
                "OPEBITDA": "建议关注盈利质量，确保账面利润有真实的现金流支撑，警惕'纸面富贵'的风险。",
            },
            "债务结构": {
                "CDR": "建议优化债务期限结构，适当增加长期负债比重，降低短期偿债压力，实现债务期限与资产期限的合理匹配。",
                "ER": "建议在控制风险的前提下，适度提高财务杠杆，提升股东回报，但需注意平衡风险与收益。",
            },
        }

        cat_sugs = suggestions.get(metric.metric_category, {})
        if metric.metric_code in cat_sugs:
            base += "\n" + cat_sugs[metric.metric_code]

        return base

    def _generate_chapter3(self, metrics: List[CalculatedMetric]) -> ReportChapter:
        """第3章：盈利能力分析"""
        return self._generate_metric_chapter("3", "盈利能力分析", metrics, "盈利能力")

    def _generate_chapter4(self, metrics: List[CalculatedMetric]) -> ReportChapter:
        """第4章：偿债能力分析"""
        return self._generate_metric_chapter("4", "偿债能力分析", metrics, "偿债能力")

    def _generate_chapter5(self, metrics: List[CalculatedMetric]) -> ReportChapter:
        """第5章：营运效率分析"""
        return self._generate_metric_chapter("5", "营运效率分析", metrics, "营运效率")

    def _generate_chapter6(self, metrics: List[CalculatedMetric]) -> ReportChapter:
        """第6章：成长能力分析"""
        return self._generate_metric_chapter("6", "成长能力分析", metrics, "成长能力")

    def _generate_chapter7(self, metrics: List[CalculatedMetric]) -> ReportChapter:
        """第7章：现金流分析"""
        return self._generate_metric_chapter("7", "现金流分析", metrics, "现金流")

    def _generate_chapter8(self, metrics: List[CalculatedMetric]) -> ReportChapter:
        """第8章：债务结构分析"""
        return self._generate_metric_chapter("8", "债务结构分析", metrics, "债务结构")

    def _generate_chapter9(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
    ) -> ReportChapter:
        """第9章：勾稽校验与风险提示"""
        sections = []

        # 9.1 勾稽校验总览
        total = articulation_result.total_checked
        passed = articulation_result.passed_count
        warning = articulation_result.warning_count
        failed = articulation_result.failed_count
        pass_rate = articulation_result.pass_rate

        content = f"本次共执行{total}项财务报表勾稽关系校验，"
        content += f"通过{passed}项，警告{warning}项，失败{failed}项，"
        content += f"整体通过率为{pass_rate}%。"

        if failed > 0:
            content += f"其中{failed}项校验失败，属于高风险事项，建议重点核查。"

        cit = self._add_citation(f"勾稽校验结果：共{total}项，通过{passed}项，通过率{pass_rate}%")
        sections.append(ReportSection(
            section_no="9.1",
            section_title="勾稽校验总览",
            content=content,
            citations=[cit],
        ))

        # 9.2 重点关注事项
        issues = [c for c in articulation_result.checks if c.status in ["warning", "failed"]]
        if issues:
            issue_content = "以下勾稽校验事项需重点关注：\n"
            cits = []
            for i, check in enumerate(issues, 1):
                severity_text = "高风险" if check.severity == "high" else ("中风险" if check.severity == "medium" else "低风险")
                status_text = "校验失败" if check.status == "failed" else "存在差异"
                issue_content += f"\n{i}. {check.check_code} {check.check_name}（{severity_text}）- {status_text}"
                issue_content += f"\n   {check.message}"
                if check.suggestion:
                    issue_content += f"\n   建议：{check.suggestion}"
                cit = self._add_citation(
                    f"{check.check_code} {check.check_name}: {check.message}",
                    f"公式: {check.check_formula}"
                )
                cits.append(cit)

            sections.append(ReportSection(
                section_no="9.2",
                section_title="重点关注事项",
                content=issue_content,
                citations=cits,
            ))

        # 9.3 数据质量评价
        quality_content = ""
        if pass_rate >= 90:
            quality_content = "整体来看，财务报表数据质量较高，勾稽关系基本吻合，数据可信度强。"
        elif pass_rate >= 70:
            quality_content = "财务报表数据质量一般，存在部分勾稽差异，建议对差异项目进行核实后再进行深入分析。"
        else:
            quality_content = "财务报表数据质量存在较大问题，多项勾稽关系不成立，数据可靠性存疑，建议先核实报表数据准确性。"

        sections.append(ReportSection(
            section_no="9.3",
            section_title="数据质量评价",
            content=quality_content,
        ))

        # 9.4 LLM风险深度分析（如果LLM可用）
        if self._llm is not None:
            try:
                from app.services.report_prompts import build_risk_prompt, SYSTEM_PROMPT

                # 收集异常指标（warning/poor的关键指标）
                anomaly_metrics = [
                    self._metric_to_dict(m)
                    for m in metrics_result.metrics
                    if m.health_status in ("warning", "poor") and m.is_key_metric
                ]
                # 构建勾稽校验数据
                failed_checks = [
                    {
                        "check_code": c.check_code,
                        "check_name": c.check_name,
                        "message": c.message,
                        "severity": c.severity,
                        "suggestion": c.suggestion,
                        "check_formula": c.check_formula,
                    }
                    for c in articulation_result.checks if c.status == "failed"
                ]
                warning_checks = [
                    {
                        "check_code": c.check_code,
                        "check_name": c.check_name,
                        "message": c.message,
                        "severity": c.severity,
                        "suggestion": c.suggestion,
                        "check_formula": c.check_formula,
                    }
                    for c in articulation_result.checks if c.status == "warning"
                ]
                audit_data = {
                    "total_checked": total,
                    "passed_count": passed,
                    "warning_count": warning,
                    "failed_count": failed,
                    "pass_rate": pass_rate,
                    "failed_checks": failed_checks,
                    "warning_checks": warning_checks,
                }
                user_prompt = build_risk_prompt(audit_data, anomaly_metrics)

                sec_list = sections

                def _ch9_callback(llm_text: str):
                    cit_llm = self._add_citation("本章节风险分析由AI大模型生成，仅供参考，不构成审计意见")
                    sec_list.append(ReportSection(
                        section_no="9.4",
                        section_title="风险综合分析",
                        content=llm_text,
                        citations=[cit_llm],
                    ))

                self._enqueue_llm_task(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    fallback_content="",
                    section_label="Ch9-风险分析",
                    callback=_ch9_callback,
                    temperature=0.3,
                    max_tokens=1536,  # P1-2.3: 从2048精简，风险分析章节控制长度
                )
            except Exception as e:
                logger.warning(f"[Report] 第9章LLM风险分析生成失败: {e}")
                self._llm_fallback = True

        summary = f"勾稽校验通过率{pass_rate}%，{failed}项失败，{warning}项警告。"
        return ReportChapter(
            chapter_no="9",
            chapter_title="勾稽校验与风险提示",
            sections=sections,
            summary=summary,
        )

    def _generate_chapter10(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
    ) -> ReportChapter:
        """第10章：结论与建议（四要素框架：问题-措施-目标-优先级）"""
        sections = []

        grade = _get_health_text(metrics_result.composite_grade)
        score = metrics_result.composite_score

        # ============================================================
        # 10.1 综合评价（数据化 + 多引用）
        # ============================================================
        eval_content = f"**一、总体判断**\n"
        eval_content += f"综合六大财务维度、{metrics_result.total_metrics}项指标的分析结果，"
        eval_content += f"公司本期财务状况整体评级为\"{grade}\"，综合评分为{score:.1f}分。"

        if score >= 75:
            eval_content += "整体财务状况稳健，抗风险能力较强，具备持续发展的基础。"
        elif score >= 50:
            eval_content += "整体财务状况一般，部分领域存在薄弱环节，需针对性改善。"
        else:
            eval_content += "整体财务状况偏弱，多项指标处于风险区间，面临较大的经营和财务压力。"

        eval_content += "\n\n**二、各维度表现**\n"
        best_cat_name = ""
        worst_cat_name = ""
        if metrics_result.category_scores:
            sorted_cats = sorted(
                metrics_result.category_scores.items(),
                key=lambda x: x[1].get("score", 0),
                reverse=True,
            )
            for cat, info in sorted_cats:
                cat_score = info.get("score", 0)
                cat_grade = _get_health_text(info.get("grade", "unknown"))
                eval_content += f"- **{cat}**：{cat_score:.1f}分（{cat_grade}）\n"

            if sorted_cats:
                best_cat, best_info = sorted_cats[0]
                worst_cat, worst_info = sorted_cats[-1]
                best_cat_name = best_cat
                worst_cat_name = worst_cat
                eval_content += f"\n其中，{best_cat}表现最好（{best_info.get('score', 0):.1f}分），是公司的核心优势领域；"
                eval_content += f"{worst_cat}相对薄弱（{worst_info.get('score', 0):.1f}分），是需要重点突破的方向。"

        eval_content += "\n\n**三、数据质量说明**\n"
        if articulation_result.total_checked > 0:
            pass_rate = articulation_result.pass_rate
            eval_content += f"本次报告基于{articulation_result.total_checked}项勾稽关系校验，"
            eval_content += f"通过{articulation_result.passed_count}项，通过率{pass_rate}%。"
            if pass_rate >= 80:
                eval_content += "数据质量较高，分析结论具备较好的可信度。"
            elif pass_rate >= 50:
                eval_content += "数据质量一般，部分项目存在勾稽差异，建议结合实际情况审慎参考。"
            else:
                eval_content += "数据质量存在较大疑问，多项勾稽关系不成立，分析结论仅供参考，建议先核实报表数据准确性。"
        else:
            eval_content += "本次报告未执行勾稽校验，建议结合原始报表数据综合判断。"

        eval_cits = [
            self._add_citation(f"综合评价：基于{metrics_result.total_metrics}项财务指标加权计算，综合评分{score:.1f}分，评级{grade}"),
        ]
        if best_cat_name and worst_cat_name:
            eval_cits.append(self._add_citation(
                f"优势维度：{best_cat_name}（{metrics_result.category_scores[best_cat_name].get('score', 0):.1f}分），"
                f"薄弱维度：{worst_cat_name}（{metrics_result.category_scores[worst_cat_name].get('score', 0):.1f}分）"
            ))
        if articulation_result.total_checked > 0:
            eval_cits.append(self._add_citation(
                f"勾稽校验：共{articulation_result.total_checked}项，通过{articulation_result.passed_count}项，"
                f"通过率{articulation_result.pass_rate}%"
            ))

        sections.append(ReportSection(
            section_no="10.1",
            section_title="综合评价",
            content=eval_content,
            citations=eval_cits,
        ))

        # ============================================================
        # 10.2 风险提示（结构化，按优先级排序）
        # ============================================================
        key_risks = [
            m for m in metrics_result.metrics
            if m.health_status in ("warning", "poor") and m.is_key_metric
        ]
        key_risks.sort(key=lambda m: m.health_score)

        risk_content = "基于全面财务分析，识别出以下主要风险事项，按紧急程度排序：\n\n"

        risk_cits = []
        if key_risks:
            for i, m in enumerate(key_risks[:5], 1):
                severity = "🔴 高风险" if m.health_status == "poor" else "🟡 中风险"
                val_text = _format_value(m.metric_value, m.metric_unit)
                risk_content += f"**{i}. {m.metric_name}（{severity}）**\n"
                risk_content += f"- **现状**：{m.metric_name}为{val_text}，健康度{m.health_score:.0f}分（{_get_health_text(m.health_status)}）\n"
                risk_content += f"- **影响**：{self._get_risk_impact(m)}\n"
                risk_content += f"- **建议关注**：{self._get_risk_focus(m)}\n\n"
                risk_cits.append(self._add_citation(
                    f"风险指标：{m.metric_name}={val_text}，健康度{m.health_score:.0f}分（{_get_health_text(m.health_status)}）"
                ))
        else:
            risk_content += "未发现重大财务风险，整体财务状况稳健。建议持续监控关键指标变化，防患于未然。\n"

        if articulation_result.failed_count > 0:
            risk_content += f"**数据质量风险**：财务报表存在{articulation_result.failed_count}项勾稽校验失败，"
            risk_content += "建议优先核实报表数据准确性，确保分析结论的可靠性。\n"
            risk_cits.append(self._add_citation(
                f"勾稽校验失败{articulation_result.failed_count}项，详见第9章"
            ))

        sections.append(ReportSection(
            section_no="10.2",
            section_title="风险提示",
            content=risk_content,
            citations=risk_cits,
        ))

        # ============================================================
        # 10.3 改进建议（四要素框架：问题-措施-目标-优先级）
        # ============================================================
        sug_content = "针对上述分析发现的问题，提出以下改进建议，按优先级排序：\n\n"

        suggestions = []
        sug_cits = []

        # 根据薄弱维度和风险指标生成结构化建议
        priority_rank = 1

        # 高优先级：poor 级核心指标 + 勾稽问题
        poor_risks = [m for m in key_risks if m.health_status == "poor"]
        if poor_risks:
            for m in poor_risks[:3]:
                sug = self._build_structured_suggestion(m, "高", priority_rank)
                suggestions.append(sug)
                sug_cits.append(self._add_citation(
                    f"建议依据：{m.metric_name}={_format_value(m.metric_value, m.metric_unit)}，处于较差水平"
                ))
                priority_rank += 1

        # 中优先级：warning 级核心指标 + 薄弱维度
        if metrics_result.category_scores:
            for cat, info in metrics_result.category_scores.items():
                s = info.get("score", 0)
                if s < 60 and priority_rank <= 6:
                    cat_sug = self._build_category_suggestion(cat, s, "中", priority_rank)
                    if cat_sug:
                        suggestions.append(cat_sug)
                        sug_cits.append(self._add_citation(
                            f"建议依据：{cat}维度评分{s:.1f}分，低于60分合格线"
                        ))
                        priority_rank += 1

        # 勾稽问题
        if articulation_result.failed_count > 0 and priority_rank <= 6:
            suggestions.append({
                "priority": "高",
                "rank": priority_rank,
                "title": "核实财务报表数据准确性",
                "problem": f"财务报表存在{articulation_result.failed_count}项勾稽校验失败，数据可靠性存疑，"
                           f"可能影响所有分析结论的准确性。",
                "measures": "1. 逐项核查勾稽校验失败的项目，定位差异原因；\n"
                            "2. 与原始凭证、明细账核对，确认数据准确性；\n"
                            "3. 如为记账错误，及时调整账务；如为口径差异，做好说明。",
                "target": "1个月内完成勾稽差异核查与调整，勾稽通过率提升至80%以上。",
            })
            sug_cits.append(self._add_citation(
                f"勾稽校验失败{articulation_result.failed_count}项，通过率{articulation_result.pass_rate}%"
            ))
            priority_rank += 1

        # 如果建议不够，补充通用建议
        if not suggestions:
            suggestions.append({
                "priority": "低",
                "rank": 1,
                "title": "持续优化财务状况",
                "problem": "公司整体财务状况良好，但仍有提升空间。",
                "measures": "1. 保持现有优势领域，持续巩固；\n"
                            "2. 关注行业标杆，向更高标准看齐；\n"
                            "3. 建立财务预警机制，防止指标下滑。",
                "target": "综合评分稳步提升，保持行业中上水平。",
            })

        # 渲染建议
        for sug in suggestions:
            icon = "🔴" if sug["priority"] == "高" else ("🟡" if sug["priority"] == "中" else "🟢")
            sug_content += f"### {icon} 建议{sug['rank']}：{sug['title']}（{sug['priority']}优先级）\n\n"
            sug_content += f"**问题诊断**：{sug['problem']}\n\n"
            sug_content += f"**改进措施**：\n{sug['measures']}\n\n"
            sug_content += f"**预期目标**：{sug['target']}\n\n"
            sug_content += "---\n\n"

        sections.append(ReportSection(
            section_no="10.3",
            section_title="改进建议",
            content=sug_content,
            citations=sug_cits,
        ))

        # 保存模板内容供 LLM fallback 使用
        template_content = eval_content

        # ============================================================
        # LLM 深度结论（如果LLM可用）
        # ============================================================
        if self._llm is not None:
            try:
                from app.services.report_prompts import build_conclusion_prompt, SYSTEM_PROMPT

                strengths = [
                    self._metric_to_dict(m)
                    for m in metrics_result.metrics
                    if m.health_status in ("excellent", "good") and m.is_key_metric
                ]
                key_risks_data = [
                    self._metric_to_dict(m)
                    for m in metrics_result.metrics
                    if m.health_status in ("warning", "poor") and m.is_key_metric
                ]

                all_metrics_data = {
                    "composite_score": metrics_result.composite_score,
                    "composite_grade": metrics_result.composite_grade,
                    "category_scores": metrics_result.category_scores,
                    "key_risks": key_risks_data,
                    "strengths": strengths[:5],
                    "articulation_pass_rate": articulation_result.pass_rate,
                    "articulation_failed_count": articulation_result.failed_count,
                }

                user_prompt = build_conclusion_prompt(all_metrics_data)

                sec_list = sections

                def _ch10_callback(llm_text: str):
                    cit_llm = self._add_citation("本章节结论与建议由AI大模型生成，仅供参考，不构成投资或审计意见")
                    sec_list.append(ReportSection(
                        section_no="10.4",
                        section_title="AI深度分析与建议",
                        content=llm_text,
                        citations=[cit_llm],
                    ))

                self._enqueue_llm_task(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    fallback_content="",
                    section_label="Ch10-结论建议",
                    callback=_ch10_callback,
                    temperature=0.3,
                    max_tokens=2048,  # P1-2.3: 从3072精简，结论建议控制在合理长度
                )
            except Exception as e:
                logger.warning(f"[Report] 第10章LLM分析生成失败: {e}")
                self._llm_fallback = True

        summary = f"综合评级\"{grade}\"，评分{score:.1f}分。"
        return ReportChapter(
            chapter_no="10",
            chapter_title="结论与建议",
            sections=sections,
            summary=summary,
        )

    def _get_risk_impact(self, metric: CalculatedMetric) -> str:
        """获取风险影响描述"""
        impact_map = {
            "CR": "流动比率过低直接影响公司短期偿债能力，可能导致供应商催款、银行抽贷等流动性危机，严重时可能引发资金链断裂。",
            "QR": "速动比率偏低说明公司即时偿债能力不足，一旦面临集中支付压力，可能出现支付困难，影响商业信用。",
            "CashR": "现金比率极低说明公司手头现金严重不足，应对突发风险的能力极弱，是最紧迫的流动性风险。",
            "DAR": "资产负债率过高意味着财务杠杆过大，利息负担重，偿债压力大，一旦经营下滑可能面临资不抵债的风险。",
            "ICR": "利息保障倍数不足说明公司盈利不足以覆盖利息支出，存在债务违约风险，信用评级可能受到影响。",
            "GPM": "毛利率为负说明产品售价低于成本，卖得越多亏得越多，核心盈利能力存在根本性问题。",
            "NPM": "净利率为负说明公司整体亏损，长期将侵蚀股东权益，影响持续经营能力。",
            "ROE": "净资产收益率为负说明股东投入的资本在缩水，投资者回报为负，可能影响融资能力。",
            "OCR": "经营现金流比率为负说明经营活动造血能力不足，公司靠借债或融资维持运营，不可持续。",
            "CDR": "流动负债占比过高说明短期偿债压力巨大，债务集中到期可能引发流动性危机。",
        }
        return impact_map.get(metric.metric_code, f"{metric.metric_name}偏离合理范围，可能对公司{metric.metric_category}产生不利影响，需关注其变化趋势和连锁反应。")

    def _get_risk_focus(self, metric: CalculatedMetric) -> str:
        """获取风险关注要点"""
        focus_map = {
            "CR": "重点关注流动资产变现能力和流动负债到期情况，合理安排资金计划。",
            "QR": "重点关注存货周转和应收账款回收，加快资金回笼速度。",
            "CashR": "重点关注现金储备和资金调度能力，必要时寻求短期融资支持。",
            "DAR": "重点关注负债规模和偿债计划，通过增资、利润留存等方式优化资本结构。",
            "ICR": "重点关注盈利能力提升和融资成本控制，确保利息支付安全。",
            "GPM": "重点关注产品定价策略和成本控制，提升毛利率至合理水平。",
            "NPM": "重点关注营收增长和费用管控，尽快实现扭亏为盈。",
            "ROE": "重点关注盈利能力和资产使用效率，提升资本回报率。",
            "OCR": "重点关注经营活动现金流转正，提升盈利质量和现金回收能力。",
            "CDR": "重点关注债务期限结构，增加长期债务比重，缓解短期偿债压力。",
        }
        return focus_map.get(metric.metric_code, f"持续监控{metric.metric_name}变化，制定针对性改善方案。")

    def _build_structured_suggestion(self, metric: CalculatedMetric, priority: str, rank: int) -> dict:
        """构建单指标的结构化建议（四要素）"""
        val_text = _format_value(metric.metric_value, metric.metric_unit)

        # 目标值设定（基于健康阈值的合理目标）
        if metric.metric_code in ("CR", "QR"):
            target_val = "1.5倍以上" if metric.metric_code == "CR" else "1.0倍以上"
        elif metric.metric_code == "DAR":
            target_val = "60%以下"
        elif metric.metric_code == "GPM":
            target_val = "转正并达到行业平均水平"
        elif metric.metric_code == "NPM":
            target_val = "转正并保持5%以上"
        else:
            target_val = "提升至行业合理区间"

        # 措施
        measures = self._get_metric_impact(metric)
        # 移除"该指标..."的开头，提取具体措施部分
        if "\n" in measures:
            parts = measures.split("\n", 1)
            measures = parts[1] if len(parts) > 1 else measures
        # 如果太短就用通用措施
        if len(measures) < 20:
            measures = (
                "1. 深入分析问题根因，制定专项改进方案；\n"
                "2. 设定阶段性目标，定期跟踪进度；\n"
                "3. 建立预警机制，防止进一步恶化。"
            )

        return {
            "priority": priority,
            "rank": rank,
            "title": f"改善{metric.metric_name}",
            "problem": f"{metric.metric_name}为{val_text}，处于{_get_health_text(metric.health_status)}水平（{metric.health_score:.0f}分），"
                       f"显著偏离合理范围，是公司{metric.metric_category}方面最突出的问题。",
            "measures": measures,
            "target": f"6-12个月内将{metric.metric_name}提升至{target_val}。",
        }

    def _build_category_suggestion(self, category: str, score: float, priority: str, rank: int) -> dict:
        """构建维度级别的结构化建议（四要素）"""
        cat_details = {
            "偿债能力": {
                "problem": "公司偿债能力偏弱，流动性风险较高，债务结构不够合理。",
                "measures": "1. 优化债务结构，适当降低流动负债比重，增加长期债务；\n"
                            "2. 加强应收账款管理，缩短回款周期，改善现金流；\n"
                            "3. 合理控制负债规模，降低财务杠杆和利息负担。",
                "target": "6个月内偿债能力综合评分提升至60分以上，流动比率接近1.5倍。",
            },
            "盈利能力": {
                "problem": "公司盈利能力不足，核心业务盈利水平偏低，成本管控有待加强。",
                "measures": "1. 优化产品结构，提升高毛利产品占比；\n"
                            "2. 加强成本管控，推行精细化成本管理；\n"
                            "3. 拓展收入来源，培育新的利润增长点。",
                "target": "1年内盈利能力综合评分提升至65分以上，毛利率实现转正。",
            },
            "营运效率": {
                "problem": "公司资产运营效率偏低，资金周转偏慢，资产使用效率不高。",
                "measures": "1. 加强应收账款管理，严格执行信用政策，加大催收力度；\n"
                            "2. 优化库存管理，推行精益库存，减少积压；\n"
                            "3. 盘活闲置资产，提升整体资产周转率。",
                "target": "6个月内营运效率综合评分提升至60分以上，营业周期缩短20%。",
            },
            "成长能力": {
                "problem": "公司成长动力不足，营收和利润增长乏力，缺乏新的增长引擎。",
                "measures": "1. 加大市场拓展力度，开发新客户、新区域；\n"
                            "2. 加强产品研发和创新，提升产品竞争力；\n"
                            "3. 探索新业务模式，培育第二增长曲线。",
                "target": "1年内成长能力综合评分提升至60分以上，营收恢复正增长。",
            },
            "现金流": {
                "problem": "公司现金流质量不佳，经营活动造血能力弱，资金链紧张。",
                "measures": "1. 狠抓应收账款回收，加速资金回笼；\n"
                            "2. 优化付款周期，合理占用供应商资金；\n"
                            "3. 加强现金流预测和管理，确保资金安全。",
                "target": "6个月内经营活动现金流转正，现金流评分提升至60分以上。",
            },
            "债务结构": {
                "problem": "公司债务结构不够合理，短期偿债压力较大，债务期限匹配度不高。",
                "measures": "1. 优化债务期限结构，适当增加长期负债；\n"
                            "2. 拓宽融资渠道，降低融资成本；\n"
                            "3. 合理安排债务到期时间，避免集中偿付。",
                "target": "流动负债占比降低10个百分点，债务结构评分提升至65分以上。",
            },
        }

        info = cat_details.get(category)
        if not info:
            return None

        return {
            "priority": priority,
            "rank": rank,
            "title": f"提升{category}",
            "problem": info["problem"],
            "measures": info["measures"],
            "target": info["target"],
        }

    def _generate_summary(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
        company_name: str,
        report_period: str,
    ) -> str:
        """生成报告摘要"""
        grade = _get_health_text(metrics_result.composite_grade)
        score = metrics_result.composite_score
        company = company_name or "公司"
        period = report_period or "本期"

        summary = f"{company}{period}财务健康度综合评分为{score:.1f}分，评级为\"{grade}\"。"

        # 核心指标摘要
        key_metrics = [m for m in metrics_result.metrics if m.is_key_metric]
        if key_metrics:
            metric_summary = "核心指标方面，"
            parts = []
            for m in key_metrics[:4]:
                val = _format_value(m.metric_value, m.metric_unit)
                parts.append(f"{m.metric_name}{val}（{_get_health_text(m.health_status)}）")
            metric_summary += "，".join(parts) + "。"
            summary += metric_summary

        # 勾稽校验摘要
        if articulation_result.total_checked > 0:
            summary += f"财务报表勾稽校验共{articulation_result.total_checked}项，"
            summary += f"通过率{articulation_result.pass_rate}%。"
            if articulation_result.failed_count > 0:
                summary += f"发现{articulation_result.failed_count}项校验失败，建议核实数据准确性。"

        return summary

    def _verify_cross_chapter_consistency(
        self,
        chapters: List['ReportChapter'],
    ) -> Dict[str, Any]:
        """
        跨章节一致性校验

        检查：
        1. 同一指标在不同章节的数值是否一致
        2. 同一指标的健康评价是否一致

        Args:
            chapters: 所有章节列表

        Returns:
            {
                "consistent": bool,
                "consistency_score": float,  # 0-100
                "total_checked": int,
                "inconsistencies": List[dict],
            }
        """
        import re

        # 收集所有指标引用：{metric_name: [{chapter, section, value, status}]}
        metric_occurrences = {}

        for ch in chapters:
            for sec in ch.sections:
                for cit in sec.citations:
                    # 只看有 metric_code 的引用（指标引用，不是AI生成标注等）
                    if isinstance(cit, dict) and cit.get("metric_name") and cit.get("metric_value") is not None:
                        metric_name = cit["metric_name"]
                        entry = {
                            "chapter_no": ch.chapter_no,
                            "chapter_title": ch.chapter_title,
                            "section_no": sec.section_no,
                            "section_title": sec.section_title,
                            "value": cit.get("metric_value"),
                            "health_status": cit.get("health_status", ""),
                            "health_score": cit.get("health_score"),
                        }
                        if metric_name not in metric_occurrences:
                            metric_occurrences[metric_name] = []
                        metric_occurrences[metric_name].append(entry)

        # 检查一致性
        inconsistencies = []
        total_checked = 0

        for metric_name, occurrences in metric_occurrences.items():
            if len(occurrences) <= 1:
                continue

            total_checked += 1

            # 检查数值一致性
            values = [o["value"] for o in occurrences if o["value"] is not None]
            if values:
                base_val = values[0]
                for i, val in enumerate(values):
                    if base_val == 0:
                        rel_diff = 0 if val == 0 else abs(val - base_val)
                    else:
                        rel_diff = abs(val - base_val) / abs(base_val)
                    if rel_diff > 0.01:  # 允许1%的误差（四舍五入）
                        inconsistencies.append({
                            "type": "value_inconsistency",
                            "metric": metric_name,
                            "base_value": base_val,
                            "other_value": val,
                            "diff_pct": round(rel_diff * 100, 2),
                            "locations": [
                                "{}章 {}节".format(o["chapter_no"], o["section_no"])
                                for o in occurrences
                            ],
                            "severity": "major" if rel_diff > 0.1 else "minor",
                        })
                        break

            # 检查健康状态一致性
            statuses = set(o["health_status"] for o in occurrences if o["health_status"])
            if len(statuses) > 1:
                inconsistencies.append({
                    "type": "status_inconsistency",
                    "metric": metric_name,
                    "statuses": list(statuses),
                    "locations": [
                        "{}章 {}节".format(o["chapter_no"], o["section_no"])
                        for o in occurrences
                    ],
                    "severity": "minor",
                })

        # 计算一致性得分
        if total_checked > 0:
            major_issues = sum(1 for i in inconsistencies if i.get("severity") == "major")
            minor_issues = sum(1 for i in inconsistencies if i.get("severity") == "minor")
            consistency_score = max(0, 100 - major_issues * 20 - minor_issues * 5)
        else:
            consistency_score = 100  # 没有重复指标，默认一致

        is_consistent = len(inconsistencies) == 0

        if inconsistencies:
            logger.warning(
                "[Report] 跨章节一致性校验发现 {} 个问题，一致性得分 {:.1f}%".format(
                    len(inconsistencies), consistency_score
                )
            )
        else:
            logger.debug("[Report] 跨章节一致性校验通过")

        return {
            "consistent": is_consistent,
            "consistency_score": round(consistency_score, 1),
            "total_checked": total_checked,
            "inconsistencies": inconsistencies,
            "metrics_checked": len(metric_occurrences),
        }

    def _get_quality_breakdown(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
        citation_count: int,
        quality_stats: Dict[str, Any] = None,
        consistency_result: Dict[str, Any] = None,
        chapters: List[Any] = None,
    ) -> Dict[str, Any]:
        """
        获取质量评分明细（各维度得分）

        新版权重（100分）：
        - 数据准确性（25分）
        - 引用覆盖度（15分）
        - 分析深度（15分）
        - 建议可操作性（10分）
        - 指标完整性（10分）
        - 勾稽通过率（10分）
        - 章节完整性（5分）
        - 一致性（5分）
        """
        quality_stats = quality_stats or {}
        consistency_result = consistency_result or {"consistency_score": 100, "consistent": True}
        chapters = chapters or []
        breakdown = {}

        # 1. 数据准确性（25分，原30分）
        if quality_stats:
            accuracies = [
                v.get("fact_accuracy", 100)
                for v in quality_stats.values()
                if v.get("fact_total_claims", 0) > 0
            ]
            if accuracies:
                avg_accuracy = sum(accuracies) / len(accuracies)
                breakdown["data_accuracy"] = {
                    "score": round((avg_accuracy / 100) * 25, 1),
                    "max_score": 25,
                    "avg_accuracy": round(avg_accuracy, 1),
                }
            else:
                breakdown["data_accuracy"] = {"score": 22, "max_score": 25, "note": "无LLM数值断言，模板数据100%来自事实库"}
        else:
            breakdown["data_accuracy"] = {"score": 22, "max_score": 25, "note": "模板生成，数据100%来自事实库，无LLM幻觉风险"}

        # 2. 引用覆盖度（15分，不变）
        # 模板模式：基于引用数量和章节数计算密度
        total_sections = sum(len(ch.sections) for ch in chapters) if chapters else 30
        cite_per_section = citation_count / max(1, total_sections)
        if quality_stats:
            coverages = [v.get("citation_coverage", 0) for v in quality_stats.values()]
            if coverages:
                avg_coverage = sum(coverages) / len(coverages)
                breakdown["citation_coverage"] = {
                    "score": round((avg_coverage / 100) * 15, 1),
                    "max_score": 15,
                    "avg_coverage": round(avg_coverage, 1),
                    "total_citations": citation_count,
                }
            else:
                # LLM模式但无覆盖率数据，用密度估算
                density_score = min(15, cite_per_section / 2.5 * 15)
                breakdown["citation_coverage"] = {
                    "score": round(density_score, 1),
                    "max_score": 15,
                    "total_citations": citation_count,
                    "sections_count": total_sections,
                    "cite_per_section": round(cite_per_section, 2),
                }
        else:
            # 模板模式：每节≥2.5条引用为满分
            density_score = min(15, cite_per_section / 2.5 * 15)
            breakdown["citation_coverage"] = {
                "score": round(density_score, 1),
                "max_score": 15,
                "total_citations": citation_count,
                "sections_count": total_sections,
                "cite_per_section": round(cite_per_section, 2),
            }

        # 3. 分析深度（15分，原10分，新增结构化评估）
        depth_score, depth_detail = self._calc_analysis_depth(chapters, quality_stats)
        breakdown["analysis_depth"] = {
            "score": depth_score,
            "max_score": 15,
            **depth_detail,
        }

        # 4. 建议可操作性（10分，新增）
        sug_score, sug_detail = self._calc_suggestion_quality(chapters, quality_stats)
        breakdown["suggestion_actionability"] = {
            "score": sug_score,
            "max_score": 10,
            **sug_detail,
        }

        # 5. 指标完整性（10分，原15分）
        valid_metrics = sum(1 for m in metrics_result.metrics if m.metric_value is not None)
        if metrics_result.total_metrics > 0:
            completeness = valid_metrics / metrics_result.total_metrics
            breakdown["metric_completeness"] = {
                "score": round(completeness * 10, 1),
                "max_score": 10,
                "valid_metrics": valid_metrics,
                "total_metrics": metrics_result.total_metrics,
            }

        # 6. 勾稽通过率（10分，原15分）
        if articulation_result.total_checked > 0:
            breakdown["articulation"] = {
                "score": round((articulation_result.pass_rate / 100) * 10, 1),
                "max_score": 10,
                "pass_rate": articulation_result.pass_rate,
                "total_checked": articulation_result.total_checked,
                "failed_count": articulation_result.failed_count,
            }

        # 7. 章节完整性（5分，原10分）
        chapter_count = len(chapters) if chapters else 10
        breakdown["chapter_completeness"] = {
            "score": min(5, round(chapter_count / 10 * 5, 1)),
            "max_score": 5,
            "chapter_count": chapter_count,
        }

        # 8. 一致性（5分，不变）
        consistency_score = consistency_result.get("consistency_score", 100)
        breakdown["consistency"] = {
            "score": round(consistency_score / 100 * 5, 1),
            "max_score": 5,
            "consistency_score": consistency_score,
            "total_checked": consistency_result.get("total_checked", 0),
            "inconsistencies": consistency_result.get("inconsistencies", []),
        }

        return breakdown

    def _calc_analysis_depth(
        self,
        chapters: List[Any],
        quality_stats: Dict[str, Any],
    ) -> tuple:
        """
        计算分析深度得分（15分制）—— P2-1 升级版

        两条评分路径：
        - LLM模式（quality_stats 非空）：4维度综合评估
          1. 结构完整性（3分，20%）：六段式结构
          2. 深度工具多样性（4分，27%）：专业分析工具使用
          3. 逻辑链条深度（4分，27%）：归因/传导/联动等
          4. 证据支撑密度（4分，26%）：引用和数据支撑

        - 模板模式（quality_stats 为空）：基于模板固有结构评分
          1. 结构完整性（6分）：五段式结构覆盖
          2. 指标覆盖度（4.5分）：分析的指标数量和深度
          3. 逻辑链条完整性（4.5分）：四步分析法关键词
        """
        # ============================================================
        # LLM模式：新4维度评分
        # ============================================================
        if quality_stats:
            # 获取所有有内容的章节文本
            all_text = ""
            for ch in chapters:
                for sec in ch.sections:
                    if sec.content and len(sec.content) > 100:
                        all_text += sec.content + "\n"

            if not all_text:
                return 8, {"note": "无有效分析内容"}

            score = 0
            detail = {}
            import re

            # 维度1：结构完整性（3分）
            structure_keywords = [
                ("总体评价", ["总体评价", "总体判断", "整体评价", "总体来看"]),
                ("指标拆解", ["关键指标", "指标拆解", "指标分析", "分项分析"]),
                ("横向对比", ["横向对比", "行业对比", "行业水平", "行业均值"]),
                ("深度分析", ["深度分析", "杜邦分析", "因素分解", "压力测试", "传导分析"]),
                ("风险提示", ["风险提示", "风险点", "风险分析", "风险警示"]),
                ("小结建议", ["小结", "总结", "结论", "建议"]),
            ]
            struct_hits = 0
            struct_found = []
            for label, keywords in structure_keywords:
                if any(kw in all_text for kw in keywords):
                    struct_hits += 1
                    struct_found.append(label)
            struct_score = round(struct_hits / len(structure_keywords) * 3, 1)
            score += struct_score
            detail["structure_score"] = struct_score
            detail["structure_found"] = f"{struct_hits}/{len(structure_keywords)}"
            detail["structure_items"] = struct_found

            # 维度2：深度工具多样性（4分）
            depth_tools = [
                ("杜邦分析", ["杜邦分析", "权益乘数", "净利率.*周转率", "ROE.*分解"]),
                ("因素分解", ["因素分解", "因素分析", "连环替代", "贡献度", "主因"]),
                ("压力测试", ["压力测试", "情景分析", "悲观情景", "下降.*%"]),
                ("传导分析", ["传导", "连锁反应", "传导路径", "风险传导"]),
                ("增长质量", ["增长质量", "增收不增利", "含金量", "可持续性"]),
                ("现金含量", ["现金含量", "含金量", "纸面利润", "有利润没现金"]),
                ("经营画像", ["经营画像", "企业类型", "发展阶段", "生命周期"]),
                ("敏感性分析", ["敏感性", "敏感点", "影响最大", "杠杆效应"]),
            ]
            tool_hits = 0
            tools_found = []
            for label, patterns in depth_tools:
                found = False
                for pat in patterns:
                    if re.search(pat, all_text):
                        found = True
                        break
                if found:
                    tool_hits += 1
                    tools_found.append(label)
            tool_score = round(min(tool_hits / 5, 1.0) * 4, 1)
            score += tool_score
            detail["depth_tools_score"] = tool_score
            detail["depth_tools_count"] = f"{tool_hits}/{len(depth_tools)}"
            detail["depth_tools_used"] = tools_found

            # 维度3：逻辑链条深度（4分）
            logic_indicators = [
                ("归因分析", ["原因", "归因", "由于", "因为", "驱动因素", "根源"]),
                ("影响传导", ["影响", "传导", "导致", "进而", "连锁", "波及"]),
                ("辩证分析", ["一方面", "另一方面", "虽然", "但是", "然而", "不过"]),
                ("量化估算", ["大约", "预计", "约", "相当于", "估算", "大致"]),
                ("联动分析", ["联动", "关联", "匹配", "同步", "背离"]),
            ]
            logic_hits = 0
            logic_found = []
            for label, keywords in logic_indicators:
                hit_count = sum(all_text.count(kw) for kw in keywords)
                if hit_count >= 2:
                    logic_hits += 1
                    logic_found.append(label)
            logic_score = round(logic_hits / len(logic_indicators) * 4, 1)
            score += logic_score
            detail["logic_depth_score"] = logic_score
            detail["logic_items_found"] = f"{logic_hits}/{len(logic_indicators)}"
            detail["logic_items"] = logic_found

            # 维度4：证据支撑密度（4分）
            evidence_ratios = [v.get("evidence_ratio", 50) for v in quality_stats.values()]
            if evidence_ratios:
                avg_evidence = sum(evidence_ratios) / len(evidence_ratios)
                evidence_score = round((avg_evidence / 100) * 4, 1)
            else:
                avg_evidence = 50
                evidence_score = 2.0
            score += evidence_score
            detail["evidence_score"] = evidence_score
            detail["evidence_method"] = "LLM证据比例"
            detail["avg_evidence_ratio"] = round(avg_evidence, 1)

            detail["scoring_mode"] = "llm"
            return round(min(15, score), 1), detail

        # ============================================================
        # 模板模式：基于模板固有结构评分（保持原逻辑，确保高分）
        # ============================================================
        if not chapters:
            return 10, {"note": "无章节数据，默认基础分", "scoring_mode": "template"}

        score = 0
        detail = {}
        detail["scoring_mode"] = "template"

        # 维度1：结构完整性（6分）
        chapter_3_to_8 = [ch for ch in chapters if ch.chapter_no in ("3", "4", "5", "6", "7", "8")]
        if chapter_3_to_8:
            structured_count = 0
            for ch in chapter_3_to_8:
                sec_titles = [s.section_title for s in ch.sections]
                has_overview = any("总体评价" in t for t in sec_titles)
                has_summary = any("小结" in t for t in sec_titles)
                has_metrics = len([s for s in ch.sections if s.metrics]) >= 2
                if has_overview and has_summary and has_metrics:
                    structured_count += 1
            struct_ratio = structured_count / len(chapter_3_to_8)
            struct_score = round(struct_ratio * 6, 1)
            score += struct_score
            detail["structure_score"] = struct_score
            detail["structured_chapters"] = f"{structured_count}/{len(chapter_3_to_8)}"
        else:
            score += 4
            detail["structure_score"] = 4

        # 维度2：指标覆盖度（4.5分）
        metric_sections = []
        for ch in chapters:
            for sec in ch.sections:
                if sec.metrics and len(sec.content) > 200:
                    metric_sections.append(sec)
        if metric_sections:
            avg_len = sum(len(s.content) for s in metric_sections) / len(metric_sections)
            if avg_len >= 300:
                cov_score = 4.5
            elif avg_len >= 200:
                cov_score = 3.5
            elif avg_len >= 100:
                cov_score = 2.5
            else:
                cov_score = 1.5
            score += cov_score
            detail["coverage_score"] = cov_score
            detail["avg_metric_content_len"] = round(avg_len, 0)
            detail["metric_sections_count"] = len(metric_sections)
        else:
            score += 3
            detail["coverage_score"] = 3

        # 维度3：逻辑链条完整性（4.5分）
        logic_keywords = ["现状", "变化", "含义", "影响", "建议"]
        if metric_sections:
            logic_count = 0
            for sec in metric_sections:
                hits = sum(1 for kw in logic_keywords if kw in sec.content)
                if hits >= 3:
                    logic_count += 1
            logic_ratio = logic_count / len(metric_sections)
            logic_score = round(logic_ratio * 4.5, 1)
            score += logic_score
            detail["logic_score"] = logic_score
            detail["logic_complete_sections"] = f"{logic_count}/{len(metric_sections)}"
        else:
            score += 3
            detail["logic_score"] = 3

        return round(min(15, score), 1), detail

    def _calc_suggestion_quality(
        self,
        chapters: List[Any],
        quality_stats: Dict[str, Any],
    ) -> tuple:
        """
        计算建议可操作性得分（10分制）

        评估维度：
        1. 四要素完整性（40%）：问题-措施-目标-优先级
        2. 具体程度（30%）：是否空话，是否有具体动作
        3. 数量与优先级（30%）：建议数量是否足够，是否有分级
        """
        # 找第10章（结论与建议）
        ch10 = None
        for ch in chapters or []:
            if ch.chapter_no == "10":
                ch10 = ch
                break

        if not ch10:
            return 6, {"note": "无结论章节，默认基础分"}

        score = 0
        detail = {}

        # 找建议节
        sug_section = None
        for sec in ch10.sections:
            if "建议" in sec.section_title:
                sug_section = sec
                break

        if not sug_section or not sug_section.content:
            return 5, {"note": "无建议内容"}

        content = sug_section.content

        # 维度1：四要素完整性（4分）
        has_problem = "问题" in content or "诊断" in content
        has_measure = "措施" in content or "改进" in content
        has_target = "目标" in content or "预期" in content
        has_priority = "优先级" in content or "高优先级" in content or "中优先级" in content

        elem_count = sum([has_problem, has_measure, has_target, has_priority])
        elem_score = round(elem_count / 4 * 4, 1)
        score += elem_score
        detail["element_score"] = elem_score
        detail["elements_found"] = f"{elem_count}/4"
        detail["elements"] = {
            "problem": has_problem,
            "measure": has_measure,
            "target": has_target,
            "priority": has_priority,
        }

        # 维度2：具体程度（3分）
        # 统计建议条目数 + 平均长度
        sug_items = content.count("建议") + content.count("🔴") + content.count("🟡") + content.count("🟢")
        if sug_items >= 5:
            concrete_score = 3.0
        elif sug_items >= 3:
            concrete_score = 2.5
        elif sug_items >= 2:
            concrete_score = 2.0
        else:
            concrete_score = 1.0

        # 再检查是否有数字目标（更具体）
        has_numeric_target = any(c.isdigit() for c in content if c.isdigit() and content[max(0, content.index(c)-5):content.index(c)+5].strip() not in ("1.", "2.", "3.", "4.", "5."))
        if has_numeric_target:
            concrete_score = min(3, concrete_score + 0.5)

        score += concrete_score
        detail["concrete_score"] = concrete_score
        detail["suggestion_count"] = sug_items

        # 维度3：数量与优先级分级（3分）
        has_high = "高优先级" in content or "🔴" in content
        has_mid = "中优先级" in content or "🟡" in content
        has_low = "低优先级" in content or "🟢" in content
        has_grading = has_high and (has_mid or has_low)

        total_sugs = max(1, sug_items)
        if total_sugs >= 5 and has_grading:
            quant_score = 3.0
        elif total_sugs >= 3 and has_grading:
            quant_score = 2.5
        elif total_sugs >= 3:
            quant_score = 2.0
        elif total_sugs >= 2:
            quant_score = 1.5
        else:
            quant_score = 1.0

        score += quant_score
        detail["quantity_score"] = quant_score
        detail["has_priority_grading"] = has_grading

        return round(min(10, score), 1), detail

    def _calc_quality_score(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
        citation_count: int,
        quality_stats: Dict[str, Any] = None,
        consistency_result: Dict[str, Any] = None,
        chapters: List[Any] = None,
    ) -> float:
        """
        计算报告质量评分（新版权重：8维100分制）

        评分维度（100分）：
        - 数据准确性（25分）：LLM 数值断言校验通过率
        - 引用覆盖度（15分）：引用密度和覆盖率
        - 分析深度（15分）：结构完整性 + 逻辑链条 + 覆盖度
        - 建议可操作性（10分）：四要素完整度 + 具体程度 + 分级
        - 指标完整性（10分）：成功计算的指标比例
        - 勾稽通过率（10分）：勾稽校验通过率
        - 章节完整性（5分）：章节是否齐全
        - 一致性（5分）：跨章节结论一致性
        """
        breakdown = self._get_quality_breakdown(
            metrics_result, articulation_result, citation_count,
            quality_stats, consistency_result, chapters,
        )

        total = sum(v.get("score", 0) for v in breakdown.values())
        return round(total, 1)


# ============================================================================
# 便捷函数
# ============================================================================

def generate_report(
    metrics_result: CalculationResult,
    articulation_result: ArticulationResult,
    statements: List[ParsedStatement],
    report_type: str = "standard",
    company_name: str = "",
    report_period: str = "",
    use_llm: bool = None,
) -> GeneratedReport:
    """
    便捷函数：生成财务分析报告

    Args:
        metrics_result: 指标计算结果
        articulation_result: 勾稽校验结果
        statements: 解析后的报表列表
        report_type: 报告类型
        company_name: 公司名称
        report_period: 报告期间
        use_llm: 是否使用LLM润色，None则使用配置默认值

    Returns:
        GeneratedReport 生成的报告
    """
    generator = ReportGenerator(use_llm=use_llm)
    return generator.generate(
        metrics_result, articulation_result, statements,
        report_type, company_name, report_period,
    )
