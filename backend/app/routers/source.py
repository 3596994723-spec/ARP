import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from app.database import get_db
from app.models import UploadTask, User
from app.utils.response import success_response
from app.routers.upload import processing_tasks
from app.routers.auth import get_current_user

router = APIRouter(prefix="/source", tags=["数据源/SSE"])

@router.get("/tasks/{task_id}/progress")
async def get_task_progress(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    async def event_generator():
        if task.task_status == "completed":
            yield {
                "event": "complete",
                "data": json.dumps({
                    "stage": "complete",
                    "progress_percent": 100,
                    "message": "处理完成",
                    "report_id": 4001,
                    "download_url": "/api/v1/report/4001/download",
                    "preview_url": "/api/v1/report/4001/preview"
                }, ensure_ascii=False)
            }
            return
        
        if task_id not in processing_tasks:
            processing_tasks[task_id] = {"events": []}
        
        initial_events = [
            {"type": "progress", "stage": "parse", "stage_name": "解析文件", "progress_percent": 5, "message": "正在识别文件格式...", "timestamp": None},
            {"type": "progress", "stage": "parse", "stage_name": "解析文件", "progress_percent": 15, "message": "正在识别资产负债表结构...", "timestamp": None},
            {"type": "progress", "stage": "parse", "stage_name": "解析文件", "progress_percent": 30, "message": "已识别资产负债表，开始解析利润表...", "timestamp": None},
            {"type": "progress", "stage": "parse", "stage_name": "解析文件", "progress_percent": 45, "message": "正在执行科目智能映射...", "timestamp": None},
            {"type": "stage_change", "previous_stage": "parse", "new_stage": "analyze", "new_stage_name": "指标计算"},
            {"type": "progress", "stage": "analyze", "stage_name": "指标计算", "progress_percent": 55, "message": "正在计算盈利能力指标...", "timestamp": None},
            {"type": "progress", "stage": "analyze", "stage_name": "指标计算", "progress_percent": 65, "message": "正在执行勾稽关系校验...", "timestamp": None},
            {"type": "stage_change", "previous_stage": "analyze", "new_stage": "report", "new_stage_name": "生成报告"},
            {"type": "progress", "stage": "report", "stage_name": "生成报告", "progress_percent": 75, "message": "正在生成分析报告...", "timestamp": None},
            {"type": "progress", "stage": "report", "stage_name": "生成报告", "progress_percent": 85, "message": "正在添加溯源引用...", "timestamp": None},
            {"type": "progress", "stage": "report", "stage_name": "生成报告", "progress_percent": 92, "message": "正在优化报告文字...", "timestamp": None},
            {"type": "complete", "stage": "complete", "progress_percent": 100, "message": "处理完成", "report_id": 4001, "download_url": "/api/v1/report/4001/download", "preview_url": "/api/v1/report/4001/preview"},
        ]
        
        for evt in initial_events:
            yield {
                "event": evt["type"] if evt["type"] in ["stage_change", "complete"] else "progress",
                "data": json.dumps(evt, ensure_ascii=False)
            }
            await asyncio.sleep(0.3)
    
    return EventSourceResponse(event_generator())
