import asyncio
import json
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from app.database import get_db
from app.models import User
from app.utils.response import success_response
from app.routers.auth import get_current_user

router = APIRouter(prefix="/agent", tags=["Agent"])

agent_tasks = {}

@router.post("/tasks")
async def submit_agent_task(task_type: str = "analysis", current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task_id = len(agent_tasks) + 1000
    agent_tasks[task_id] = {
        "task_id": task_id,
        "task_type": task_type,
        "status": "pending",
        "progress": 0,
        "result": None,
        "created_at": datetime.now().isoformat()
    }
    
    return success_response({
        "task_id": task_id,
        "status": "submitted",
        "message": "Agent任务已提交"
    })

@router.get("/tasks/{task_id}/progress")
async def get_agent_progress(task_id: int, current_user: User = Depends(get_current_user)):
    async def event_generator():
        stages = [
            ("thinking", 10, "正在理解任务需求..."),
            ("planning", 25, "正在制定分析计划..."),
            ("executing", 50, "正在执行分析..."),
            ("analyzing", 75, "正在生成结论..."),
            ("complete", 100, "任务完成"),
        ]
        
        for stage, progress, message in stages:
            yield {
                "event": "progress",
                "data": json.dumps({
                    "task_id": task_id,
                    "stage": stage,
                    "progress": progress,
                    "message": message
                }, ensure_ascii=False)
            }
            await asyncio.sleep(0.5)
        
        yield {
            "event": "complete",
            "data": json.dumps({
                "task_id": task_id,
                "progress": 100,
                "result": {"summary": "分析完成", "report_id": 4001}
            }, ensure_ascii=False)
        }
    
    return EventSourceResponse(event_generator())

@router.get("/tasks/{task_id}/result")
async def get_agent_result(task_id: int, current_user: User = Depends(get_current_user)):
    return success_response({
        "task_id": task_id,
        "status": "completed",
        "result": {
            "summary": "Agent分析已完成",
            "metrics_count": 32,
            "risks_found": 3,
            "report_id": 4001
        }
    })

@router.get("/health")
async def agent_health():
    return success_response({
        "status": "healthy",
        "agent_ready": True,
        "models": ["doubao-pro", "doubao-lite"]
    })
