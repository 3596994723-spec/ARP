import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from app.database import get_db
from app.models import UploadTask, User, Report
from app.utils.response import success_response
from app.routers.upload import processing_tasks
from app.routers.auth import get_current_user

router = APIRouter(prefix="/source", tags=["数据源/SSE"])


@router.get("/tasks/{task_id}/progress")
async def get_task_progress(
    task_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    SSE 进度推送接口

    从 processing_tasks 内存队列中读取实时进度事件并推送给前端。
    如果任务已完成，直接发送 complete 事件后关闭连接。
    如果任务还未开始或正在处理中，则轮询 processing_tasks 获取新事件。
    """
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    async def event_generator():
        # 如果任务已经完成，直接发送完成事件
        if task.task_status == "completed":
            # 获取真实的 report_id
            report = db.query(Report).filter(
                Report.task_id == task_id,
                Report.is_deleted == False
            ).order_by(Report.created_at.desc()).first()

            report_id = report.id if report else 4001
            yield {
                "event": "complete",
                "data": json.dumps({
                    "type": "complete",
                    "stage": "complete",
                    "progress_percent": 100,
                    "message": "处理完成",
                    "report_id": report_id,
                    "download_url": f"/api/v1/report/{report_id}/download",
                    "preview_url": f"/api/v1/report/{report_id}/preview"
                }, ensure_ascii=False)
            }
            return

        # 如果任务失败，发送错误事件
        if task.task_status == "failed":
            yield {
                "event": "error",
                "data": json.dumps({
                    "type": "error",
                    "stage": "failed",
                    "message": task.error_message or "处理失败",
                }, ensure_ascii=False)
            }
            return

        # 确保任务在 processing_tasks 中有条目
        if task_id not in processing_tasks:
            processing_tasks[task_id] = {"events": [], "stage": "pending", "stage_name": "等待中"}

        # 从上次消费的位置开始推送事件
        last_sent_index = 0

        while True:
            # 检查客户端是否断开连接
            if await request.is_disconnected():
                break

            task_data = processing_tasks.get(task_id, {})
            events = task_data.get("events", [])

            # 推送新事件
            while last_sent_index < len(events):
                evt = events[last_sent_index]
                event_type = evt.get("type", "progress")

                # SSE event 名：progress / stage_change / complete / error
                sse_event = "progress"
                if event_type == "stage_change":
                    sse_event = "stage_change"
                elif event_type == "complete":
                    sse_event = "complete"
                elif event_type == "error":
                    sse_event = "error"

                yield {
                    "event": sse_event,
                    "data": json.dumps(evt, ensure_ascii=False)
                }

                last_sent_index += 1

                # 如果是完成或错误事件，结束推送
                if event_type in ("complete", "error"):
                    return

            # 检查任务状态是否已在数据库中标记为完成（防止事件丢失）
            db.refresh(task)
            if task.task_status == "completed":
                # 发送完成事件
                report = db.query(Report).filter(
                    Report.task_id == task_id,
                    Report.is_deleted == False
                ).order_by(Report.created_at.desc()).first()
                report_id = report.id if report else None

                yield {
                    "event": "complete",
                    "data": json.dumps({
                        "type": "complete",
                        "stage": "complete",
                        "progress_percent": 100,
                        "message": "处理完成",
                        "report_id": report_id,
                        "download_url": f"/api/v1/report/{report_id}/download" if report_id else "",
                        "preview_url": f"/api/v1/report/{report_id}/preview" if report_id else ""
                    }, ensure_ascii=False)
                }
                return

            if task.task_status == "failed":
                yield {
                    "event": "error",
                    "data": json.dumps({
                        "type": "error",
                        "stage": "failed",
                        "message": task.error_message or "处理失败",
                    }, ensure_ascii=False)
                }
                return

            # 等待一段时间后再检查
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
