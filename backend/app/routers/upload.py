import asyncio
import os
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import UploadTask, UploadFile as UploadFileModel, User
from app.config import settings
from app.utils.response import success_response
from app.utils.helpers import generate_uuid, generate_task_no
from app.routers.auth import get_current_user

router = APIRouter(prefix="/upload", tags=["上传任务"])

processing_tasks = {}

async def simulate_processing(task_id: int, db: Session):
    stages = [
        ("parse", "解析文件", [
            (5, "正在识别文件格式..."),
            (15, "正在识别资产负债表结构..."),
            (30, "已识别资产负债表，开始解析利润表..."),
            (45, "正在执行科目智能映射..."),
        ]),
        ("analyze", "指标计算", [
            (55, "正在计算盈利能力指标..."),
            (65, "正在执行勾稽关系校验..."),
        ]),
        ("report", "生成报告", [
            (75, "正在生成分析报告..."),
            (85, "正在添加溯源引用..."),
            (92, "正在优化报告文字..."),
        ]),
    ]
    
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        return
    
    task.task_status = "processing"
    task.started_at = datetime.now()
    
    for stage_key, stage_name, steps in stages:
        task.current_stage = stage_key
        db.commit()
        
        processing_tasks[task_id] = {
            "stage": stage_key,
            "stage_name": stage_name,
            "events": []
        }
        
        for percent, message in steps:
            task.progress_percent = percent
            db.commit()
            processing_tasks[task_id]["events"].append({
                "type": "progress",
                "stage": stage_key,
                "stage_name": stage_name,
                "progress_percent": percent,
                "message": message,
                "timestamp": datetime.now().isoformat()
            })
            await asyncio.sleep(0.8)
        
        if stages.index((stage_key, stage_name, steps)) < len(stages) - 1:
            next_stage = stages[stages.index((stage_key, stage_name, steps)) + 1]
            processing_tasks[task_id]["events"].append({
                "type": "stage_change",
                "previous_stage": stage_key,
                "new_stage": next_stage[0],
                "new_stage_name": next_stage[1]
            })
            await asyncio.sleep(0.5)
    
    task.progress_percent = 100
    task.current_stage = "complete"
    task.task_status = "completed"
    task.completed_at = datetime.now()
    db.commit()
    
    processing_tasks[task_id]["events"].append({
        "type": "complete",
        "stage": "complete",
        "progress_percent": 100,
        "message": "处理完成",
        "report_id": 4001,
        "download_url": f"/api/v1/report/4001/download",
        "preview_url": f"/api/v1/report/4001/preview"
    })

@router.post("/tasks")
async def create_task(
    task_name: str = "财务报表分析",
    report_period: str = "2025年度",
    company_name: str = "",
    industry_type: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    task_no = f"SBT{datetime.now().strftime('%Y%m%d%H%M%S')}"
    task = UploadTask(
        task_no=task_no,
        task_name=task_name,
        report_period=report_period,
        company_name=company_name,
        industry_type=industry_type,
        task_status="pending",
        progress_percent=0
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    
    return success_response({
        "task_id": task.id,
        "task_no": task.task_no,
        "task_name": task.task_name,
        "task_status": task.task_status,
        "created_at": task.created_at.isoformat() if task.created_at else ""
    })

@router.post("/tasks/{task_id}/files")
async def upload_file(
    task_id: int,
    file: UploadFile = File(...),
    statement_type_hint: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: {ext}")
    
    stored_filename = f"{uuid.uuid4()}.{ext}"
    file_path = settings.UPLOAD_DIR / stored_filename
    
    content = await file.read()
    file_size = len(content)
    
    if file_size > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过限制")
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    db_file = UploadFileModel(
        task_id=task_id,
        original_filename=file.filename,
        stored_filename=stored_filename,
        file_path=str(file_path),
        file_size=file_size,
        file_type=ext,
        mime_type=file.content_type,
        statement_type_hint=statement_type_hint,
        parse_status="pending"
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    
    return success_response({
        "file_id": db_file.id,
        "task_id": db_file.task_id,
        "original_filename": db_file.original_filename,
        "file_size": db_file.file_size,
        "file_type": db_file.file_type,
        "statement_type_hint": db_file.statement_type_hint,
        "parse_status": db_file.parse_status,
        "uploaded_at": db_file.uploaded_at.isoformat() if db_file.uploaded_at else ""
    })

@router.get("/tasks/{task_id}/files")
async def get_task_files(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    files = db.query(UploadFileModel).filter(
        UploadFileModel.task_id == task_id,
        UploadFileModel.is_deleted == False
    ).all()
    
    return success_response({
        "task_id": task_id,
        "total": len(files),
        "files": [{
            "file_id": f.id,
            "task_id": f.task_id,
            "original_filename": f.original_filename,
            "file_size": f.file_size,
            "file_type": f.file_type,
            "statement_type_hint": f.statement_type_hint,
            "parse_status": f.parse_status,
            "parse_confidence": f.parse_confidence,
            "uploaded_at": f.uploaded_at.isoformat() if f.uploaded_at else ""
        } for f in files]
    })

@router.delete("/files/{file_id}")
async def delete_file(file_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = db.query(UploadFileModel).filter(UploadFileModel.id == file_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="文件不存在")
    
    f.is_deleted = True
    db.commit()
    
    return success_response({"file_id": file_id, "deleted": True})

@router.post("/tasks/{task_id}/process")
async def process_task(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if task_id in processing_tasks:
        return success_response({"task_id": task_id, "status": "already_processing"})
    
    processing_tasks[task_id] = {"events": []}
    
    asyncio.create_task(simulate_processing(task_id, db))
    
    return success_response({
        "task_id": task_id,
        "status": "processing",
        "message": "任务已开始处理"
    })

@router.get("/tasks")
async def list_tasks(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(UploadTask).filter(UploadTask.is_deleted == False)
    total = query.count()
    tasks = query.order_by(UploadTask.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    
    return success_response({
        "items": [{
            "task_id": t.id,
            "task_no": t.task_no,
            "task_name": t.task_name,
            "report_period": t.report_period,
            "company_name": t.company_name,
            "task_status": t.task_status,
            "current_stage": t.current_stage,
            "progress_percent": t.progress_percent,
            "created_at": t.created_at.isoformat() if t.created_at else ""
        } for t in tasks],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    })

@router.get("/tasks/{task_id}")
async def get_task(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    files = db.query(UploadFileModel).filter(
        UploadFileModel.task_id == task_id,
        UploadFileModel.is_deleted == False
    ).all()
    
    return success_response({
        "task_id": task.id,
        "task_no": task.task_no,
        "task_name": task.task_name,
        "report_period": task.report_period,
        "company_name": task.company_name,
        "industry_type": task.industry_type,
        "task_status": task.task_status,
        "current_stage": task.current_stage,
        "progress_percent": task.progress_percent,
        "error_message": task.error_message,
        "started_at": task.started_at.isoformat() if task.started_at else "",
        "completed_at": task.completed_at.isoformat() if task.completed_at else "",
        "created_at": task.created_at.isoformat() if task.created_at else "",
        "files": [{
            "file_id": f.id,
            "original_filename": f.original_filename,
            "file_size": f.file_size,
            "file_type": f.file_type,
            "statement_type_hint": f.statement_type_hint,
            "parse_status": f.parse_status,
            "parse_confidence": f.parse_confidence,
            "uploaded_at": f.uploaded_at.isoformat() if f.uploaded_at else ""
        } for f in files]
    })
