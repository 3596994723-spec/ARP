import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from app.config import settings
from app.init_db import init_db
from app.routers import (
    system_router, upload_router, source_router, parse_router,
    analyze_router, conflict_router, report_router, risk_router,
    chat_router, auth_router, agent_router
)
from app.utils.response import error_response

app = FastAPI(title="审报通API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Request-ID"],
)

@app.middleware("http")
async def add_request_info(request: Request, call_next):
    request.state.request_id = str(uuid.uuid4())
    request.state.timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    response = await call_next(request)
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

@app.on_event("startup")
async def startup_event():
    init_db()
    print("审报通API服务启动成功！")

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=error_response(
            code=500,
            message=str(exc) or "Internal Server Error",
            data=None
        )
    )
