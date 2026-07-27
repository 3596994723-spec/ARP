"""
审报通 - 服务层模块

包含财务分析引擎的核心服务：
- finance_parser: 财务报表解析引擎
- finance_calculator: 财务指标计算引擎
- articulation_checker: 勾稽校验引擎
- report_generator: 报告生成引擎
- analysis_service: 统一调度服务
"""

from app.services.finance_parser import (
    FinanceParser,
    ParsedItem,
    ParsedStatement,
    ParseResult,
    parse_financial_file,
    get_subject_value,
    get_subject_previous_value,
)

from app.services.finance_calculator import (
    FinanceCalculator,
    CalculatedMetric,
    CalculationResult,
    FinancialDataProvider,
    calculate_financial_metrics,
)

from app.services.articulation_checker import (
    ArticulationChecker,
    ArticulationCheckResult,
    ArticulationResult,
    check_articulation,
)

from app.services.report_generator import (
    ReportGenerator,
    ReportSection,
    ReportChapter,
    GeneratedReport,
    generate_report,
)

from app.services.analysis_service import (
    AnalysisService,
    start_financial_analysis,
    get_analysis_progress,
)

from app.services.langchain_loader import (
    LangChainDocumentLoader,
    LoadedDocument,
    LoadResult,
    get_langchain_loader,
)

from app.services.rag_service import (
    KnowledgeBase,
    get_knowledge_base_async,
    get_knowledge_base,
    cleanup_knowledge_base,
)

__all__ = [
    # Parser
    "FinanceParser",
    "ParsedItem",
    "ParsedStatement",
    "ParseResult",
    "parse_financial_file",
    "get_subject_value",
    "get_subject_previous_value",
    # Calculator
    "FinanceCalculator",
    "CalculatedMetric",
    "CalculationResult",
    "FinancialDataProvider",
    "calculate_financial_metrics",
    # Articulation
    "ArticulationChecker",
    "ArticulationCheckResult",
    "ArticulationResult",
    "check_articulation",
    # Report
    "ReportGenerator",
    "ReportSection",
    "ReportChapter",
    "GeneratedReport",
    "generate_report",
    # Analysis Service
    "AnalysisService",
    "start_financial_analysis",
    "get_analysis_progress",
    # LangChain Loader
    "LangChainDocumentLoader",
    "LoadedDocument",
    "LoadResult",
    "get_langchain_loader",
    # RAG Service
    "KnowledgeBase",
    "get_knowledge_base_async",
    "get_knowledge_base",
    "cleanup_knowledge_base",
]
