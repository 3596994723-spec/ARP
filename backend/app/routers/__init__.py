from app.routers.system import router as system_router
from app.routers.upload import router as upload_router
from app.routers.source import router as source_router
from app.routers.parse import router as parse_router
from app.routers.analyze import router as analyze_router
from app.routers.conflict import router as conflict_router
from app.routers.report import router as report_router
from app.routers.risk import router as risk_router
from app.routers.chat import router as chat_router
from app.routers.auth import router as auth_router
from app.routers.agent import router as agent_router
from app.routers.citation import router as citation_router
from app.routers.statement import router as statement_router
from app.routers.search import router as search_router
from app.routers.dashboard import router as dashboard_router
from app.routers.knowledge import router as knowledge_router

__all__ = [
    "system_router",
    "upload_router",
    "source_router",
    "parse_router",
    "analyze_router",
    "conflict_router",
    "report_router",
    "risk_router",
    "chat_router",
    "auth_router",
    "agent_router",
    "citation_router",
    "statement_router",
    "search_router",
    "dashboard_router",
    "knowledge_router",
]
