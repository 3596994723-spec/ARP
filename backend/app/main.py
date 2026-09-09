import time
import uuid
import logging
import sys
from typing import Dict, Any
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy import text
from app.config import settings
from app.init_db import init_db
from app.database import SessionLocal
from app.routers import (
    system_router, upload_router, source_router, parse_router,
    analyze_router, conflict_router, report_router, risk_router,
    chat_router, auth_router, agent_router, citation_router,
    statement_router, search_router, dashboard_router, knowledge_router
)
from app.utils.response import error_response
from app.exceptions import AppError, get_http_status, ERROR_CODES
from app.services.mcp_client import get_mcp_client_async
from app.agents.engine import get_agent_engine_async, cleanup_agent_engine
from app.services.rag_service import get_knowledge_base_async


def setup_logging():
    """配置日志系统"""
    log_level = logging.INFO
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="审报通API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Request-ID"],
    expose_headers=["X-Request-ID", "X-Process-Time", "Content-Type"],
)

@app.middleware("http")
async def add_request_info(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    request.state.timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = (time.time() - start_time) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    
    if process_time > 3000:
        logger.warning(f"[{request_id}] 慢请求: {request.method} {request.url.path} 耗时 {process_time:.2f}ms")
    
    return response

app.include_router(system_router, prefix=settings.API_PREFIX)
app.include_router(upload_router, prefix=settings.API_PREFIX)
app.include_router(source_router, prefix=settings.API_PREFIX)
app.include_router(parse_router, prefix=settings.API_PREFIX)
app.include_router(analyze_router, prefix=settings.API_PREFIX)
app.include_router(conflict_router, prefix=settings.API_PREFIX)
app.include_router(report_router, prefix=settings.API_PREFIX)
app.include_router(risk_router, prefix=settings.API_PREFIX)
app.include_router(chat_router, prefix=settings.API_PREFIX)
app.include_router(auth_router, prefix=settings.API_PREFIX)
app.include_router(agent_router, prefix=settings.API_PREFIX)
app.include_router(citation_router, prefix=settings.API_PREFIX)
app.include_router(statement_router, prefix=settings.API_PREFIX)
app.include_router(search_router, prefix=settings.API_PREFIX)
app.include_router(dashboard_router, prefix=settings.API_PREFIX)
app.include_router(knowledge_router, prefix=settings.API_PREFIX)

@app.on_event("startup")
async def startup_event():
    init_db()
    settings.init_dirs()
    
    # 初始化知识库（加载种子语料，确保开箱即用）
    try:
        kb = await get_knowledge_base_async()
        stats = kb.get_stats()
        logger.info(f"知识库初始化完成，共 {stats['total_items']} 条知识")
    except Exception as e:
        logger.warning(f"知识库初始化失败（不影响启动）: {e}")
    
    if settings.LLM_ENABLED:
        try:
            await get_agent_engine_async()
            logger.info("Agent引擎初始化成功")
        except Exception as e:
            logger.warning(f"Agent引擎初始化失败（不影响启动）: {e}")
    
    logger.info("审报通API服务启动成功！")
    print("审报通API服务启动成功！")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("正在关闭审报通API服务...")
    await cleanup_agent_engine()
    logger.info("审报通API服务已关闭")

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

@app.get("/health")
async def health() -> Dict[str, Any]:
    """基础健康检查"""
    return {
        "status": "ok",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "version": settings.VERSION
    }

@app.get("/health/detailed")
async def health_detailed() -> Dict[str, Any]:
    """详细健康检查（包含各组件状态）
    
    健康状态口径：
    - database、storage 为关键组件，异常时整体状态降级
    - mcp、agent_engine 为可选组件（增强功能），异常时仅组件自身标记 degraded，不影响整体
    """
    health_status = {
        "status": "healthy",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "version": settings.VERSION,
        "components": {}
    }
    
    # 数据库（关键组件）
    db_status = {"status": "unknown"}
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        db_status = {"status": "healthy"}
    except Exception as e:
        db_status = {"status": "unhealthy", "message": str(e)[:200]}
        health_status["status"] = "degraded"
    health_status["components"]["database"] = db_status
    
    # 存储（关键组件）
    storage_status = {"status": "unknown"}
    try:
        data_dir = settings.DATA_DIR
        if data_dir and data_dir.exists():
            storage_status = {"status": "healthy"}
        else:
            storage_status = {"status": "degraded", "message": "数据目录不存在"}
            if health_status["status"] == "healthy":
                health_status["status"] = "degraded"
    except Exception as e:
        storage_status = {"status": "unhealthy", "message": str(e)[:200]}
        health_status["status"] = "degraded"
    health_status["components"]["storage"] = storage_status
    
    # MCP（可选组件，失败不影响整体）
    mcp_status = {"status": "unknown", "optional": True}
    if settings.MCP_DISABLED:
        mcp_status = {"status": "disabled", "optional": True, "message": "MCP已临时禁用"}
    elif settings.LLM_ENABLED:
        try:
            import asyncio
            client = await asyncio.wait_for(get_mcp_client_async(), timeout=3.0)
            mcp_healthy = await asyncio.wait_for(client.health_check(), timeout=3.0)
            if mcp_healthy:
                mcp_status = {"status": "healthy", "optional": True}
            else:
                mcp_status = {"status": "degraded", "optional": True, "message": "MCP健康检查失败（非关键组件）"}
        except asyncio.TimeoutError:
            mcp_status = {"status": "degraded", "optional": True, "message": "MCP连接超时（非关键组件）"}
        except Exception as e:
            mcp_status = {"status": "degraded", "optional": True, "message": str(e)[:200] + "（非关键组件）"}
    else:
        mcp_status = {"status": "disabled", "optional": True, "message": "LLM未启用"}
    health_status["components"]["mcp"] = mcp_status
    
    # Agent引擎（可选组件，失败不影响整体）
    engine_status = {"status": "unknown", "optional": True}
    try:
        engine = await get_agent_engine_async()
        cache_stats = engine.get_cache_stats()
        engine_status = {
            "status": "healthy",
            "optional": True,
            "cache_stats": cache_stats
        }
    except Exception as e:
        engine_status = {"status": "degraded", "optional": True, "message": str(e)[:200] + "（非关键组件）"}
    health_status["components"]["agent_engine"] = engine_status
    
    return health_status

@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    """统一处理应用层自定义异常"""
    request_id = getattr(request.state, "request_id", "unknown")
    http_status = get_http_status(exc.code)

    # 日志中记录完整信息（包含技术细节）
    if exc.detail:
        logger.warning(f"[{request_id}] AppError [{exc.code}] {exc.message} | detail: {exc.detail}")
    else:
        logger.info(f"[{request_id}] AppError [{exc.code}] {exc.message}")

    return JSONResponse(
        status_code=http_status,
        content=error_response(
            code=exc.code,
            message=exc.message,
            data={"request_id": request_id}
        )
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    处理 FastAPI 内置的 HTTPException，转换为统一格式
    保留向后兼容：现有路由中使用的 HTTPException 仍然有效
    """
    request_id = getattr(request.state, "request_id", "unknown")
    status_code = exc.status_code
    detail = exc.detail

    # 将 HTTP 状态码映射到业务错误码，提供友好提示
    code_map = {
        400: (1001, "参数错误，请检查输入"),
        401: (1002, "未授权，请先登录"),
        403: (1003, "权限不足，无法执行此操作"),
        404: (1004, "资源不存在"),
        422: (1001, "参数错误，请检查输入"),
        429: (1005, "操作过于频繁，请稍后再试"),
    }

    biz_code, friendly_msg = code_map.get(status_code, (6001, ERROR_CODES[6001]))

    # 日志中记录原始 detail 以便排查
    logger.info(f"[{request_id}] HTTPException [{status_code}] detail={detail} -> biz_code={biz_code}")

    # 将原始 detail 放入 data 中，前端可据此显示具体错误信息
    detail_str = str(detail) if detail else ""
    return JSONResponse(
        status_code=status_code,
        content=error_response(
            code=biz_code,
            message=friendly_msg,
            data={"request_id": request_id, "detail": detail_str}
        )
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常兜底处理器，隐藏技术细节，返回友好提示"""
    request_id = getattr(request.state, "request_id", "unknown")

    # 日志中记录完整错误堆栈（便于排查）
    logger.error(f"[{request_id}] 未捕获异常: {exc}", exc_info=True)

    # 返回给前端的是友好的错误信息，不暴露技术细节
    return JSONResponse(
        status_code=500,
        content=error_response(
            code=6001,
            message=ERROR_CODES[6001],  # "服务器开小差了，请稍后重试"
            data={"request_id": request_id}
        )
    )
