"""
解析错误诊断服务

对解析失败时，提供详细的错误分类、原因分析和修复建议。
"""
import logging
from typing import Optional
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class ParseErrorCategory(str, Enum):
    """解析错误分类"""
    # 文件格式问题
    FILE_FORMAT_ERROR = "file_format_error"
    FILE_CORRUPTED = "file_corrupted"
    FILE_ENCRYPTED = "file_encrypted"
    FILE_TOO_LARGE = "file_too_large"
    
    # 内容结构问题
    NO_VALID_SHEET = "no_valid_sheet"
    NO_HEADER_ROW = "no_header_row"
    NO_DATA_ROWS = "no_data_rows"
    UNKNOWN_TEMPLATE = "unknown_template"
    COLUMN_MISMATCH = "column_mismatch"
    
    # 数据质量问题
    MISSING_REQUIRED_ITEMS = "missing_required_items"
    INVALID_NUMERIC_DATA = "invalid_numeric_data"
    INCONSISTENT_PERIODS = "inconsistent_periods"
    DATA_CONFLICT = "data_conflict"
    
    # 系统问题
    PARSE_TIMEOUT = "parse_timeout"
    SYSTEM_ERROR = "system_error"
    UNSUPPORTED_VERSION = "unsupported_version"


class ErrorSeverity(str, Enum):
    """错误严重程度"""
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ParseErrorDetail:
    """解析错误详情"""
    category: ParseErrorCategory
    severity: ErrorSeverity
    title: str
    description: str
    suggestions: list[str] = field(default_factory=list)
    affected_sheet: Optional[str] = None
    affected_rows: list[int] = field(default_factory=list)
    affected_columns: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


@dataclass
class ParseDiagnosticReport:
    """解析诊断报告"""
    success: bool
    errors: list[ParseErrorDetail] = field(default_factory=list)
    warnings: list[ParseErrorDetail] = field(default_factory=list)
    file_info: dict = field(default_factory=dict)
    summary: str = ""
    troubleshooting_guide: str = ""

    @property
    def has_critical(self) -> bool:
        return any(e.severity == ErrorSeverity.CRITICAL for e in self.errors)

    @property
    def error_count(self) -> int:
        return len(self.errors)

    @property
    def warning_count(self) -> int:
        return len(self.warnings)


class ParseErrorDiagnosticService:
    """
    解析错误诊断服务
    
    功能：
    1. 根据异常类型和上下文推断错误分类
    2. 生成详细的错误描述
    3. 提供针对性的修复建议
    4. 生成诊断报告
    """

    # 错误分类到标题和描述的映射
    ERROR_MESSAGES = {
        ParseErrorCategory.FILE_FORMAT_ERROR: {
            "title": "文件格式不支持",
            "description": "文件格式不符合要求，系统无法识别该文件类型。",
            "severity": ErrorSeverity.CRITICAL,
            "suggestions": [
                "请确认文件扩展名为 .xlsx、.xls 或 .pdf",
                "如果是WPS保存的文件，请另存为标准Excel格式",
                "检查文件是否被正确下载完整",
            ]
        },
        ParseErrorCategory.FILE_CORRUPTED: {
            "title": "文件已损坏",
            "description": "文件内容损坏或不完整，无法正常读取。",
            "severity": ErrorSeverity.CRITICAL,
            "suggestions": [
                "尝试用Excel/WPS打开文件，确认文件是否正常",
                "重新下载或获取原始文件",
                "将文件另存为新的Excel文件后重试",
                "检查文件传输过程中是否损坏",
            ]
        },
        ParseErrorCategory.FILE_ENCRYPTED: {
            "title": "文件已加密",
            "description": "文件设置了密码保护，系统无法读取内容。",
            "severity": ErrorSeverity.CRITICAL,
            "suggestions": [
                "打开文件，取消密码保护后重新上传",
                "另存为无密码的新文件后重试",
                "如果是只读保护，请解除工作表保护",
            ]
        },
        ParseErrorCategory.FILE_TOO_LARGE: {
            "title": "文件过大",
            "description": "文件大小超过系统限制。",
            "severity": ErrorSeverity.CRITICAL,
            "suggestions": [
                "删除文件中不必要的工作表和数据",
                "压缩图片或移除嵌入式对象",
                "将文件拆分为多个较小的文件分别上传",
            ]
        },
        ParseErrorCategory.NO_VALID_SHEET: {
            "title": "未找到有效工作表",
            "description": "文件中没有找到包含财务数据的有效工作表。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "确认资产负债表、利润表等财务报表在哪个工作表中",
                "确保工作表名称包含\"资产负债表\"、\"利润表\"、\"现金流量表\"等关键词",
                "检查是否有隐藏的工作表",
            ]
        },
        ParseErrorCategory.NO_HEADER_ROW: {
            "title": "未识别到表头行",
            "description": "系统无法在工作表中找到标准的财务报表表头。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "确认表头行包含\"项目\"、\"行次\"、\"期末余额\"、\"年初余额\"等列名",
                "表头行应位于数据区域的第一行或前几行",
                "确保表头没有合并单元格导致识别困难",
            ]
        },
        ParseErrorCategory.NO_DATA_ROWS: {
            "title": "未找到数据行",
            "description": "工作表中没有识别到有效的财务数据行。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "确认数据行包含货币资金、应收账款等财务科目",
                "检查数据是否从表头行下方开始",
                "确保数据区域没有被筛选或隐藏",
            ]
        },
        ParseErrorCategory.UNKNOWN_TEMPLATE: {
            "title": "报表模板不匹配",
            "description": "财务报表的格式与系统支持的模板不匹配，未能识别出标准的财务报表结构。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "系统支持企业会计准则、小企业会计准则等标准模板",
                "确保报表包含「资产负债表」「利润表」「现金流量表」等标准报表",
                "可以尝试手动映射科目对应关系",
                "联系客服添加自定义模板支持",
            ]
        },
        ParseErrorCategory.COLUMN_MISMATCH: {
            "title": "列数不匹配",
            "description": "报表中的列数与预期不符，可能缺少本期数或期初中数等关键列。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "确认报表包含期末余额/本期金额等数据列",
                "检查是否有合并单元格导致列数计算错误",
                "资产负债表应有期末余额和年初余额两列",
                "利润表应有本期金额和上期金额两列",
            ]
        },
        ParseErrorCategory.MISSING_REQUIRED_ITEMS: {
            "title": "缺少关键财务科目",
            "description": "报表中缺少计算财务指标必需的关键科目。",
            "severity": ErrorSeverity.WARNING,
            "suggestions": [
                "缺少的科目可能以不同名称存在，请检查科目命名",
                "部分指标可能无法计算，但不影响整体分析",
                "可以手动补充缺失的科目数据",
            ]
        },
        ParseErrorCategory.INVALID_NUMERIC_DATA: {
            "title": "数值格式错误",
            "description": "部分数据不是有效的数值格式，无法进行计算。",
            "severity": ErrorSeverity.WARNING,
            "suggestions": [
                "检查数据单元格是否包含文字说明或特殊符号",
                "将数据列的单元格格式设置为数值或货币",
                "移除千位分隔符、货币符号等非数字字符",
            ]
        },
        ParseErrorCategory.INCONSISTENT_PERIODS: {
            "title": "报表期间不一致",
            "description": "不同报表或不同科目的会计期间不一致。",
            "severity": ErrorSeverity.WARNING,
            "suggestions": [
                "确认资产负债表、利润表、现金流量表属于同一会计期间",
                "检查报表日期是否正确",
                "确保年初数和期末数对应正确的期间",
            ]
        },
        ParseErrorCategory.DATA_CONFLICT: {
            "title": "数据勾稽关系异常",
            "description": "报表内部或报表之间的数据存在不平衡或冲突。",
            "severity": ErrorSeverity.WARNING,
            "suggestions": [
                "检查资产负债表是否满足\"资产=负债+所有者权益\"",
                "核对利润表净利润与资产负债表未分配利润的勾稽关系",
                "查看具体的冲突提示信息进行调整",
            ]
        },
        ParseErrorCategory.PARSE_TIMEOUT: {
            "title": "解析超时",
            "description": "文件解析耗时过长，超过了系统限制。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "文件数据量过大，建议精简数据后重试",
                "检查是否有大量空行或空列",
                "稍后重试，或联系技术支持",
            ]
        },
        ParseErrorCategory.SYSTEM_ERROR: {
            "title": "系统内部错误",
            "description": "解析过程中发生了系统内部错误。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "请稍后重试",
                "检查文件是否符合标准格式",
                "如问题持续，请联系技术支持",
            ]
        },
        ParseErrorCategory.UNSUPPORTED_VERSION: {
            "title": "文件版本不支持",
            "description": "Excel文件版本过旧或过新，系统不支持。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": [
                "将文件另存为 .xlsx 格式后重试",
                "使用 Excel 2007 及以上版本格式",
                "避免使用过旧的 .xls 格式（Excel 97-2003）",
            ]
        },
    }

    def create_error(
        self,
        category: ParseErrorCategory,
        affected_sheet: Optional[str] = None,
        affected_rows: Optional[list[int]] = None,
        affected_columns: Optional[list[str]] = None,
        extra: Optional[dict] = None,
    ) -> ParseErrorDetail:
        """
        创建错误详情
        
        Args:
            category: 错误分类
            affected_sheet: 受影响的工作表
            affected_rows: 受影响的行号
            affected_columns: 受影响的列名
            extra: 额外信息
            
        Returns:
            ParseErrorDetail
        """
        info = self.ERROR_MESSAGES.get(category, {
            "title": "未知错误",
            "description": "发生了未知的解析错误。",
            "severity": ErrorSeverity.ERROR,
            "suggestions": ["请稍后重试或联系技术支持"]
        })

        # 动态调整建议（根据上下文）
        suggestions = list(info["suggestions"])
        description = info["description"]

        # 如果有受影响的sheet，补充到描述中
        if affected_sheet:
            description += f"（工作表：{affected_sheet}）"

        if affected_rows and len(affected_rows) > 0:
            rows_str = ", ".join(str(r) for r in affected_rows[:5])
            if len(affected_rows) > 5:
                rows_str += f" 等{len(affected_rows)}行"
            description += f"（涉及行：{rows_str}）"

        return ParseErrorDetail(
            category=category,
            severity=info["severity"],
            title=info["title"],
            description=description,
            suggestions=suggestions,
            affected_sheet=affected_sheet,
            affected_rows=affected_rows or [],
            affected_columns=affected_columns or [],
            extra=extra or {},
        )

    def diagnose_from_exception(
        self,
        exception: Exception,
        file_name: str = "",
        sheet_name: Optional[str] = None,
    ) -> ParseErrorDetail:
        """
        根据异常类型诊断错误
        
        Args:
            exception: 异常对象
            file_name: 文件名
            sheet_name: 工作表名
            
        Returns:
            ParseErrorDetail
        """
        error_str = str(exception).lower()
        category = ParseErrorCategory.SYSTEM_ERROR

        # 文件格式相关
        if any(kw in error_str for kw in ["unsupported format", "file format", "invalid file", "badzipfile", "not a valid"]):
            category = ParseErrorCategory.FILE_FORMAT_ERROR
        elif any(kw in error_str for kw in ["corrupt", "corrupted", "truncated", "eof"]):
            category = ParseErrorCategory.FILE_CORRUPTED
        elif any(kw in error_str for kw in ["encrypted", "password", "protected"]):
            category = ParseErrorCategory.FILE_ENCRYPTED
        elif any(kw in error_str for kw in ["too large", "file size", "oversize"]):
            category = ParseErrorCategory.FILE_TOO_LARGE
        # 超时
        elif any(kw in error_str for kw in ["timeout", "timed out"]):
            category = ParseErrorCategory.PARSE_TIMEOUT
        # 版本
        elif any(kw in error_str for kw in ["version", "excel 97", "biff"]):
            category = ParseErrorCategory.UNSUPPORTED_VERSION

        return self.create_error(category, affected_sheet=sheet_name)

    def create_report(
        self,
        success: bool,
        errors: Optional[list[ParseErrorDetail]] = None,
        warnings: Optional[list[ParseErrorDetail]] = None,
        file_info: Optional[dict] = None,
    ) -> ParseDiagnosticReport:
        """
        创建诊断报告
        
        Args:
            success: 是否解析成功
            errors: 错误列表
            warnings: 警告列表
            file_info: 文件信息
            
        Returns:
            ParseDiagnosticReport
        """
        errors = errors or []
        warnings = warnings or []
        file_info = file_info or {}

        # 生成摘要
        troubleshooting_guide = ""
        if success and not errors and not warnings:
            summary = "解析成功，未发现问题"
        elif success and warnings:
            summary = f"解析完成，但发现 {len(warnings)} 个警告，部分功能可能受影响"
            troubleshooting_guide = "请根据警告信息检查报表数据，确保数据完整性和准确性"
        elif errors:
            critical_count = sum(1 for e in errors if e.severity == ErrorSeverity.CRITICAL)
            summary = f"解析失败，共 {len(errors)} 个错误（其中严重 {critical_count} 个），{len(warnings)} 个警告"
            troubleshooting_guide = self._get_troubleshooting_guide(errors)
        else:
            summary = "解析结果未知"

        return ParseDiagnosticReport(
            success=success,
            errors=errors,
            warnings=warnings,
            file_info=file_info,
            summary=summary,
            troubleshooting_guide=troubleshooting_guide,
        )

    def _get_troubleshooting_guide(self, errors: list[ParseErrorDetail]) -> str:
        """
        根据错误列表生成排障指南

        Args:
            errors: 错误列表

        Returns:
            排障指南文本
        """
        if not errors:
            return ""

        guides = []
        category_guides = {
            ParseErrorCategory.FILE_FORMAT_ERROR: "请确认上传的文件是有效的Excel(.xlsx/.xls)或PDF格式，尝试用Excel/WPS打开文件检查是否正常",
            ParseErrorCategory.FILE_CORRUPTED: "文件可能已损坏，请重新下载或从原始来源获取文件，用Excel打开另存为新文件后重试",
            ParseErrorCategory.FILE_ENCRYPTED: "请取消文件密码保护，在Excel中通过「审阅 → 撤销工作表保护」或另存为无密码文件",
            ParseErrorCategory.FILE_TOO_LARGE: "文件过大，请尝试删除不必要的工作表或数据，或将文件拆分为多个较小的文件",
            ParseErrorCategory.NO_VALID_SHEET: "请确保文件包含名为「资产负债表」「利润表」「现金流量表」的工作表，并检查是否有隐藏工作表",
            ParseErrorCategory.NO_HEADER_ROW: "请确认表头行包含「项目」「行次」「期末余额」「年初余额」等标准列名，且位于数据区域第一行",
            ParseErrorCategory.NO_DATA_ROWS: "请确认数据区域包含有效的财务科目数据，如「货币资金」「应收账款」等，数据应从表头行下方开始",
            ParseErrorCategory.UNKNOWN_TEMPLATE: "报表模板与系统不匹配，建议使用标准财政部格式模板（企业会计准则）重新整理报表",
            ParseErrorCategory.COLUMN_MISMATCH: "报表列数不符合预期，请确保资产负债表有「期末余额」和「年初余额」两列，利润表有「本期金额」和「上期金额」",
            ParseErrorCategory.MISSING_REQUIRED_ITEMS: "缺少关键财务科目，请检查报表是否包含资产总计、负债合计、所有者权益等必需科目",
            ParseErrorCategory.INVALID_NUMERIC_DATA: "数据格式异常，请检查数据列中是否有非数字字符（如文字说明、特殊符号），将单元格格式设置为数值",
            ParseErrorCategory.INCONSISTENT_PERIODS: "报表期间不一致，请确认各报表属于同一会计期间，检查报表日期是否正确",
            ParseErrorCategory.DATA_CONFLICT: "报表数据勾稽关系异常，请核对「资产=负债+所有者权益」是否平衡，利润表与资产负债表勾稽是否正确",
            ParseErrorCategory.PARSE_TIMEOUT: "解析超时，可能是文件过大或数据过于复杂，建议精简数据后重试或联系技术支持",
            ParseErrorCategory.SYSTEM_ERROR: "系统内部错误，请稍后重试。如问题持续存在，请联系技术支持并提供错误详情",
            ParseErrorCategory.UNSUPPORTED_VERSION: "文件版本不支持，请将文件另存为.xlsx格式（Excel 2007及以上版本）后重试",
        }

        # 按严重程度排序
        sorted_errors = sorted(errors, key=lambda e: {
            ErrorSeverity.CRITICAL: 0,
            ErrorSeverity.ERROR: 1,
            ErrorSeverity.WARNING: 2,
            ErrorSeverity.INFO: 3,
        }.get(e.severity, 99))

        for i, error in enumerate(sorted_errors[:5], 1):  # 最多展示5条
            guide = category_guides.get(error.category)
            if guide:
                prefix = f"[{i}] " if len(sorted_errors) > 1 else ""
                guides.append(f"{prefix}{guide}")

        if len(sorted_errors) > 5:
            guides.append(f"... 以及其他 {len(sorted_errors) - 5} 个问题")

        if not guides:
            guides.append("请检查文件是否符合标准财务报表格式，确保数据完整且格式正确")

        return "\n\n".join(guides)

    def error_to_dict(self, error: ParseErrorDetail) -> dict:
        """将错误详情转为字典"""
        return {
            "category": error.category.value,
            "severity": error.severity.value,
            "title": error.title,
            "description": error.description,
            "suggestions": error.suggestions,
            "affected_sheet": error.affected_sheet,
            "affected_rows": error.affected_rows,
            "affected_columns": error.affected_columns,
            "extra": error.extra,
        }

    def report_to_dict(self, report: ParseDiagnosticReport) -> dict:
        """将诊断报告转为字典"""
        return {
            "success": report.success,
            "summary": report.summary,
            "troubleshooting_guide": report.troubleshooting_guide,
            "error_count": report.error_count,
            "warning_count": report.warning_count,
            "has_critical": report.has_critical,
            "errors": [self.error_to_dict(e) for e in report.errors],
            "warnings": [self.error_to_dict(w) for w in report.warnings],
            "file_info": report.file_info,
        }


# 全局单例
_diagnostic_service = None


def get_diagnostic_service() -> ParseErrorDiagnosticService:
    """获取诊断服务单例"""
    global _diagnostic_service
    if _diagnostic_service is None:
        _diagnostic_service = ParseErrorDiagnosticService()
    return _diagnostic_service
