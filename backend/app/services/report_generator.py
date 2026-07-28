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

    def __init__(self, use_llm: bool = None):
        self._citation_counter = 0
        self._use_llm = use_llm if use_llm is not None else settings.LLM_ENABLED
        self._llm = None
        self._llm_fallback = False  # 是否发生了LLM降级
        self._llm_model_used = ""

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

        Returns:
            GeneratedReport 生成的报告
        """
        report = GeneratedReport(
            report_type=report_type,
            company_name=company_name,
            report_period=report_period,
            generation_time=datetime.now().isoformat(),
        )

        try:
            self._citation_counter = 0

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

            # 第1章：公司基本情况
            chapters.append(self._generate_chapter1(statements, company_name, report_period))

            # 第2章：财务状况总览
            chapters.append(self._generate_chapter2(metrics_result, articulation_result))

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

            # 第9章：勾稽校验与风险提示
            chapters.append(self._generate_chapter9(metrics_result, articulation_result))

            # 第10章：结论与建议
            chapters.append(self._generate_chapter10(metrics_result, articulation_result))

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

            # 计算质量评分
            report.quality_score = self._calc_quality_score(
                metrics_result, articulation_result, total_citations
            )

            # 设置LLM润色标记
            report.is_llm_polished = (
                self._llm is not None and not self._llm_fallback
            )
            report.extra = {
                "is_llm_polished": report.is_llm_polished,
                "llm_fallback": self._llm_fallback,
                "llm_model_used": self._llm_model_used if report.is_llm_polished else "",
                "llm_enabled": self._use_llm,
            }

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
        """添加引用"""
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

    # ------------------------------------------------------------------------
    # 各章节生成
    # ------------------------------------------------------------------------

    def _generate_chapter1(
        self,
        statements: List[ParsedStatement],
        company_name: str,
        period: str,
    ) -> ReportChapter:
        """第1章：公司基本情况"""
        sections = []

        # 1.1 报告期间
        period_text = f"{period}度" if period else "本期"
        content1 = f"本报告基于{company_name or '公司'}{period_text}财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析。"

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

        cit1 = self._add_citation(f"数据来源：财务报表原始文件，共{len(statements)}张报表")
        sections.append(ReportSection(
            section_no="1.1",
            section_title="报告期间说明",
            content=content1,
            citations=[cit1],
        ))

        # 1.2 分析方法
        content2 = "本报告采用比率分析法、比较分析法和趋势分析法，从偿债能力、盈利能力、营运效率、成长能力、现金流和债务结构六个维度对公司财务状况进行综合评价，并对财务报表间的勾稽关系进行校验，确保数据质量。"
        sections.append(ReportSection(
            section_no="1.2",
            section_title="分析方法与范围",
            content=content2,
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
                llm_content = self._try_llm_generate(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    fallback_content="",
                    section_label="Ch2-综合概览",
                    temperature=0.3,
                    max_tokens=2048,
                )
                if llm_content:
                    cit_llm = self._add_citation("本章节文字分析由AI大模型生成，仅供参考")
                    sections.append(ReportSection(
                        section_no="2.3",
                        section_title="综合分析",
                        content=llm_content,
                        citations=[cit_llm],
                    ))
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
        """通用指标章节生成"""
        sections = []

        # 总览
        scores = [m.health_score for m in metrics if m.health_score > 0]
        avg_score = sum(scores) / len(scores) if scores else 0
        avg_status = _get_health_text(
            "excellent" if avg_score >= 90 else
            "good" if avg_score >= 75 else
            "normal" if avg_score >= 60 else
            "warning" if avg_score >= 40 else "poor"
        )
        adj = _get_health_adjective(avg_status)

        # 模板降级内容
        template_content = f"公司{chapter_title}{adj}，综合评分为{avg_score:.1f}分。具体分析如下："

        # 尝试使用LLM生成章节总览分析
        overview_content = template_content
        if self._llm is not None:
            try:
                from app.services.report_prompts import SYSTEM_PROMPT
                metrics_dicts = [self._metric_to_dict(m) for m in metrics]

                # 根据章节号选择对应的build函数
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
                    llm_text = self._try_llm_generate(
                        system_prompt=SYSTEM_PROMPT,
                        user_prompt=user_prompt,
                        fallback_content=template_content,
                        section_label=label,
                        temperature=0.3,
                        max_tokens=2048,
                    )
                    if llm_text and llm_text != template_content:
                        overview_content = llm_text
            except Exception as e:
                logger.warning(f"[Report] 第{chapter_no}章LLM总览生成失败: {e}")
                self._llm_fallback = True

        cit = self._add_citation(f"{chapter_title}综合评分：{len(metrics)}项指标平均得分{avg_score:.1f}分")
        sections.append(ReportSection(
            section_no=f"{chapter_no}.1",
            section_title=f"{chapter_title}总体评价",
            content=overview_content,
            citations=[cit],
        ))

        # 各指标分析（保持模板生成，确保数据准确性）
        # 过滤掉值为None的指标，避免生成"数据不足"占位内容
        valid_metrics = [m for m in metrics if m.metric_value is not None]
        key_metrics = [m for m in valid_metrics if m.is_key_metric]
        other_metrics = [m for m in valid_metrics if not m.is_key_metric]

        for i, metric in enumerate(key_metrics + other_metrics, 2):
            sec_no = f"{chapter_no}.{i}"
            sec_content = self._generate_metric_analysis(metric)
            cit_desc = f"{metric.metric_name} = {_format_value(metric.metric_value, metric.metric_unit)}，计算公式：{metric.calculation_formula}"
            cit = self._add_citation(cit_desc, f"来源：{', '.join(metric.source_items)}")
            sections.append(ReportSection(
                section_no=sec_no,
                section_title=metric.metric_name,
                content=sec_content,
                citations=[cit],
                metrics=[metric.metric_code],
            ))

        return ReportChapter(
            chapter_no=chapter_no,
            chapter_title=chapter_title,
            sections=sections,
            summary=f"{chapter_title}综合评分{avg_score:.1f}分（{avg_status}）。",
        )

    def _generate_metric_analysis(self, metric: CalculatedMetric) -> str:
        """生成单个指标的分析文本"""
        if metric.metric_value is None:
            return f"{metric.metric_name}：数据不足，无法计算。原因：{metric.error_message or '缺少必要的财务数据'}"

        val_text = _format_value(metric.metric_value, metric.metric_unit)
        status_text = _get_health_text(metric.health_status)
        score = metric.health_score

        content = f"{metric.metric_name}为{val_text}，健康度评分为{score:.1f}分，评级为\"{status_text}\"。"

        # 根据指标类型生成不同的分析文案
        if metric.metric_category == "偿债能力":
            if metric.health_status in ["excellent", "good"]:
                content += f"公司{metric.metric_name}处于合理水平，短期偿债能力{('较强' if metric.metric_code in ['CR', 'QR', 'CashR'] else '稳健')}。"
            elif metric.health_status == "normal":
                content += f"公司{metric.metric_name}处于一般水平，需关注偿债风险变化。"
            else:
                content += f"公司{metric.metric_name}偏离合理范围，{'存在一定的偿债压力' if metric.metric_code == 'DAR' else '偿债能力较弱'}，需重点关注。"

        elif metric.metric_category == "盈利能力":
            if metric.health_status in ["excellent", "good"]:
                content += f"公司{metric.metric_name}表现良好，盈利能力较强。"
            elif metric.health_status == "normal":
                content += f"公司{metric.metric_name}处于行业一般水平，仍有提升空间。"
            else:
                content += f"公司{metric.metric_name}偏低，盈利能力有待改善，建议分析成本结构和营收增长策略。"

        elif metric.metric_category == "营运效率":
            if metric.metric_code == "OC":  # 营业周期（天数，越小越好）
                if metric.health_status in ["excellent", "good"]:
                    content += "公司营业周期较短，资金周转效率高。"
                else:
                    content += "公司营业周期偏长，资金占用较多，需关注应收账款回收和库存管理。"
            else:
                if metric.health_status in ["excellent", "good"]:
                    content += f"公司{metric.metric_name}较高，资产运营效率良好。"
                else:
                    content += f"公司{metric.metric_name}偏低，资产运营效率有待提升。"

        elif metric.metric_category == "成长能力":
            if metric.health_status in ["excellent", "good"]:
                content += f"公司{metric.metric_name}表现良好，成长动力充足。"
            elif metric.health_status == "normal":
                content += f"公司{metric.metric_name}平稳增长，成长态势稳健。"
            else:
                content += f"公司{metric.metric_name}偏弱，需关注业务增长动力。"

        elif metric.metric_category == "现金流":
            if metric.health_status in ["excellent", "good"]:
                content += f"公司{metric.metric_name}健康，现金流质量较好。"
            else:
                content += f"公司{metric.metric_name}有待改善，需关注现金流管理。"

        elif metric.metric_category == "债务结构":
            if metric.health_status in ["excellent", "good"]:
                content += f"公司{metric.metric_name}结构合理，财务杠杆适度。"
            else:
                content += f"公司{metric.metric_name}结构需优化，建议关注债务期限匹配。"

        content += f"\n计算公式：{metric.calculation_formula}"

        return content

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
                llm_content = self._try_llm_generate(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    fallback_content="",
                    section_label="Ch9-风险分析",
                    temperature=0.3,
                    max_tokens=2048,
                )
                if llm_content:
                    cit_llm = self._add_citation("本章节风险分析由AI大模型生成，仅供参考，不构成审计意见")
                    sections.append(ReportSection(
                        section_no="9.4",
                        section_title="风险综合分析",
                        content=llm_content,
                        citations=[cit_llm],
                    ))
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
        """第10章：结论与建议"""
        sections = []

        # 10.1 综合评价（模板基础内容）
        grade = _get_health_text(metrics_result.composite_grade)
        score = metrics_result.composite_score

        template_content = f"综合来看，公司本期财务状况整体评级为\"{grade}\"，综合评分为{score:.1f}分。"

        # 找最好和最差的维度
        best_cat_name = ""
        worst_cat_name = ""
        if metrics_result.category_scores:
            sorted_cats = sorted(
                metrics_result.category_scores.items(),
                key=lambda x: x[1].get("score", 0),
                reverse=True,
            )
            if sorted_cats:
                best_cat, best_info = sorted_cats[0]
                worst_cat, worst_info = sorted_cats[-1]
                template_content += f"其中，{best_cat}表现最好（{best_info.get('score', 0):.1f}分），"
                template_content += f"{worst_cat}相对薄弱（{worst_info.get('score', 0):.1f}分）。"
                best_cat_name = best_cat
                worst_cat_name = worst_cat

        # 10.2 风险提示（模板内容）
        risks = []
        for m in metrics_result.metrics:
            if m.health_status in ["warning", "poor"] and m.is_key_metric:
                risks.append(f"{m.metric_name}（{_get_health_text(m.health_status)}）")

        if articulation_result.failed_count > 0:
            risks.append(f"财务报表存在{articulation_result.failed_count}项勾稽校验失败")

        risk_content = ""
        if risks:
            risk_content = "主要风险提示：\n"
            for i, risk in enumerate(risks, 1):
                risk_content += f"{i}. {risk}\n"
        else:
            risk_content = "未发现重大财务风险，整体财务状况稳健。"

        # 10.3 改进建议（模板内容）
        suggestions = []

        # 根据薄弱维度生成建议
        if metrics_result.category_scores:
            for cat, info in metrics_result.category_scores.items():
                s = info.get("score", 0)
                if s < 60:
                    if cat == "偿债能力":
                        suggestions.append("优化债务结构，适当降低负债水平，增强短期偿债能力")
                    elif cat == "盈利能力":
                        suggestions.append("加强成本管控，提升产品毛利率，拓展盈利渠道")
                    elif cat == "营运效率":
                        suggestions.append("加强应收账款回收管理，优化库存周转，提升资产运营效率")
                    elif cat == "成长能力":
                        suggestions.append("加大市场拓展力度，培育新的业务增长点")
                    elif cat == "现金流":
                        suggestions.append("优化现金流管理，提升经营活动现金流质量")
                    elif cat == "债务结构":
                        suggestions.append("优化债务期限结构，合理安排长短期债务比例")

        if articulation_result.failed_count > 0:
            suggestions.append("核实财务报表数据准确性，解决勾稽校验中发现的问题")

        if not suggestions:
            suggestions.append("保持当前良好的财务状况，持续关注经营环境变化")

        sug_content = "改进建议：\n"
        for i, sug in enumerate(suggestions, 1):
            sug_content += f"{i}. {sug}\n"

        # 如果LLM可用，生成深度结论与建议，替换模板内容
        final_evaluation = template_content
        final_risk = risk_content
        final_suggestion = sug_content

        if self._llm is not None:
            try:
                from app.services.report_prompts import build_conclusion_prompt, SYSTEM_PROMPT

                # 收集优势指标和风险指标
                strengths = [
                    self._metric_to_dict(m)
                    for m in metrics_result.metrics
                    if m.health_status in ("excellent", "good") and m.is_key_metric
                ]
                key_risks = [
                    self._metric_to_dict(m)
                    for m in metrics_result.metrics
                    if m.health_status in ("warning", "poor") and m.is_key_metric
                ]

                all_metrics_data = {
                    "composite_score": metrics_result.composite_score,
                    "composite_grade": metrics_result.composite_grade,
                    "category_scores": metrics_result.category_scores,
                    "key_risks": key_risks,
                    "strengths": strengths[:5],
                    "articulation_pass_rate": articulation_result.pass_rate,
                    "articulation_failed_count": articulation_result.failed_count,
                }

                user_prompt = build_conclusion_prompt(all_metrics_data)
                llm_content = self._try_llm_generate(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    fallback_content="",
                    section_label="Ch10-结论建议",
                    temperature=0.3,
                    max_tokens=3072,
                )

                if llm_content:
                    # LLM生成了完整的结论内容，作为10.4节附加
                    cit_llm = self._add_citation("本章节结论与建议由AI大模型生成，仅供参考，不构成投资或审计意见")
                    sections.append(ReportSection(
                        section_no="10.1",
                        section_title="综合评价",
                        content=final_evaluation,
                        citations=[self._add_citation(f"综合评价：基于{metrics_result.total_metrics}项财务指标综合分析")],
                    ))
                    sections.append(ReportSection(
                        section_no="10.2",
                        section_title="风险提示",
                        content=final_risk,
                    ))
                    sections.append(ReportSection(
                        section_no="10.3",
                        section_title="改进建议",
                        content=final_suggestion,
                    ))
                    sections.append(ReportSection(
                        section_no="10.4",
                        section_title="AI深度分析与建议",
                        content=llm_content,
                        citations=[cit_llm],
                    ))
                    summary = f"综合评级\"{grade}\"，评分{score:.1f}分。"
                    return ReportChapter(
                        chapter_no="10",
                        chapter_title="结论与建议",
                        sections=sections,
                        summary=summary,
                    )
            except Exception as e:
                logger.warning(f"[Report] 第10章LLM分析生成失败: {e}")
                self._llm_fallback = True

        # 模板路径（LLM不可用或失败时）
        cit10 = self._add_citation(f"综合评价：基于{metrics_result.total_metrics}项财务指标综合分析")
        sections.append(ReportSection(
            section_no="10.1",
            section_title="综合评价",
            content=final_evaluation,
            citations=[cit10],
        ))

        sections.append(ReportSection(
            section_no="10.2",
            section_title="风险提示",
            content=final_risk,
        ))

        sections.append(ReportSection(
            section_no="10.3",
            section_title="改进建议",
            content=final_suggestion,
        ))

        summary = f"综合评级\"{grade}\"，评分{score:.1f}分。"
        return ReportChapter(
            chapter_no="10",
            chapter_title="结论与建议",
            sections=sections,
            summary=summary,
        )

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

    def _calc_quality_score(
        self,
        metrics_result: CalculationResult,
        articulation_result: ArticulationResult,
        citation_count: int,
    ) -> float:
        """计算报告质量评分"""
        score = 0.0

        # 指标完整性（30分）
        valid_metrics = sum(1 for m in metrics_result.metrics if m.metric_value is not None)
        if metrics_result.total_metrics > 0:
            score += (valid_metrics / metrics_result.total_metrics) * 30

        # 勾稽通过率（30分）
        if articulation_result.total_checked > 0:
            score += (articulation_result.pass_rate / 100) * 30

        # 引用丰富度（20分）
        score += min(20, citation_count / 3)

        # 章节完整性（20分）
        chapter_count = 10  # 标准报告10章
        score += min(20, chapter_count * 2)

        return round(score, 1)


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
