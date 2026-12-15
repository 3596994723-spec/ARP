import asyncio
import uuid
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import UploadTask, UploadFile as UploadFileModel, User, Report, ConflictItem
from app.config import settings
from app.utils.response import success_response
from app.utils.helpers import generate_uuid, generate_task_no
from app.routers.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["上传任务"])

# 内存中的任务进度事件（供SSE消费）
processing_tasks = {}

# 阶段映射：analysis_service 阶段 key -> 前端展示阶段名
STAGE_NAME_MAP = {
    "parsing": "解析文件",
    "calculating": "指标计算",
    "articulation": "勾稽校验",
    "report": "生成报告",
    "saving": "保存数据",
    "completed": "处理完成",
    "failed": "处理失败",
}

# 阶段顺序（用于 stage_change 事件）
STAGE_ORDER = ["parsing", "calculating", "articulation", "report", "saving"]


# ============================================================================
# 真实分析流程
# ============================================================================

async def real_processing(task_id: int, db: Session):
    """
    使用真实财务分析引擎处理任务

    流程：解析报表 → 计算指标 → 勾稽校验 → 生成报告 → 保存数据
    通过 progress_callback 将进度写入 processing_tasks，前端 SSE 可实时获取。
    分析为 CPU 密集型操作，使用 asyncio.to_thread 在后台线程执行。

    注意：此函数通过 asyncio.create_task 在后台运行，请求作用域的 db 会话
    可能已关闭。因此内部使用独立的数据库会话来操作数据库。
    """
    from app.services.analysis_service import AnalysisService
    from app.database import SessionLocal

    # 创建独立的数据库会话（请求作用域的 db 可能已被关闭）
    local_db = SessionLocal()
    try:
        task = local_db.query(UploadTask).filter(UploadTask.id == task_id).first()
        if not task:
            return

        # 任务下的全部有效文件都进入解析流程（不再只取第一个 Excel）
        files = local_db.query(UploadFileModel).filter(
            UploadFileModel.task_id == task_id,
            UploadFileModel.is_deleted == False
        ).order_by(UploadFileModel.id.asc()).all()

        if not files:
            _set_task_failed(task_id, local_db, "未找到上传文件")
            _emit_error_event(task_id, "未找到上传文件，请先上传财务报表")
            return

        file_entries = [{
            "file_id": f.id,
            "file_path": f.file_path,
            "file_name": f.original_filename,
        } for f in files]

        # 初始化任务状态
        task.task_status = "processing"
        task.started_at = datetime.now()
        task.current_stage = "parsing"
        task.progress_percent = 0
        local_db.commit()

        processing_tasks[task_id] = {
            "stage": "parsing",
            "stage_name": STAGE_NAME_MAP.get("parsing", "解析文件"),
            "events": []
        }

        # ========== 启动文档 RAG 索引（后台任务，与结构化分析并行） ==========
        asyncio.create_task(_index_document_for_rag(task_id, file_entries[0]["file_path"]))

        # 记录上一个阶段，用于发送 stage_change 事件
        # 初始化为空字符串，确保第一个进度回调时也会触发 stage_change
        last_stage = {"value": ""}

        def progress_callback(stage: str, percent: float, message: str):
            """进度回调函数（在分析线程中被调用）"""
            try:
                _emit_progress_event(task_id, stage, percent, message, last_stage)
            except Exception as e:
                logger.warning(f"[Upload] 进度回调异常: {e}")

        # 在独立线程中执行 CPU 密集型分析（全部文件一起传入，逐个解析）
        logger.info(
            f"[Upload] 任务 {task_id} 开始分析，共 {len(file_entries)} 个文件: "
            f"{[e['file_name'] for e in file_entries]}"
        )
        try:
            result = await asyncio.to_thread(
                _run_analysis_in_thread,
                task_id,
                file_entries,
                progress_callback,
            )
        except Exception as e:
            logger.error(f"[Upload] 分析任务 {task_id} 执行异常: {e}", exc_info=True)
            _set_task_failed(task_id, local_db, f"分析失败: {str(e)}")
            _emit_error_event(task_id, f"分析过程中发生错误: {str(e)}")
            return

        # 分析完成，处理结果
        if result.get("success"):
            logger.info(f"[Upload] 任务 {task_id} 分析成功，阶段结果: {result.get('stage_results', {})}")
            # 从数据库读取报告 ID
            report = local_db.query(Report).filter(
                Report.task_id == task_id,
                Report.is_deleted == False
            ).order_by(Report.created_at.desc()).first()

            report_id = report.id if report else None

            # 更新任务为完成状态（被同类型冲突拦截时保留待确认阶段）
            pending_confirmations = result.get("pending_confirmations") or []
            task.task_status = "completed"
            if pending_confirmations:
                task.current_stage = "awaiting_confirmation"
                task.progress_percent = 30
            else:
                task.current_stage = "complete"
                task.progress_percent = 100
            task.completed_at = datetime.now()
            local_db.commit()

            logger.info(
                f"[Upload] 任务 {task_id} 状态已更新为 completed，report_id={report_id}，"
                f"待确认项={len(pending_confirmations)}"
            )
            # 发送完成事件
            _emit_complete_event(task_id, report_id)
        else:
            error_msg = result.get("error_message", "未知错误")
            stage_results = result.get("stage_results", {})
            diagnostic = result.get("diagnostic")
            logger.error(f"[Upload] 任务 {task_id} 分析失败: {error_msg}，阶段结果: {stage_results}")
            _set_task_failed(task_id, local_db, error_msg)
            _emit_error_event(task_id, error_msg, diagnostic)
    finally:
        local_db.close()


def _run_analysis_in_thread(
    task_id: int,
    file_entries: list,
    progress_callback,
) -> dict:
    """
    在线程中运行分析（同步函数，通过 to_thread 调用）
    每个线程使用独立的数据库会话，避免跨线程共享 Session。
    """
    from app.services.analysis_service import AnalysisService

    service = AnalysisService(db=None)  # 内部自动创建 Session
    return service.start_analysis(
        task_id=task_id,
        file_path=file_entries[0]["file_path"] if file_entries else "",
        report_type="standard",
        progress_callback=progress_callback,
        file_entries=file_entries,
    )


# ============================================================================
# 文档 RAG 索引（后台任务）
# ============================================================================

async def _index_document_for_rag(task_id: int, file_path: str):
    """
    后台任务：将上传文档加载并索引到 RAG 知识库

    使用 LangChain 文档加载器加载文件，分块后通过 FAISS
    向量索引存储，使智能对话可以检索文档内容。

    此任务与结构化分析并行运行，互不阻塞。
    """
    try:
        from app.services.langchain_loader import get_langchain_loader

        logger.info(f"[Upload] 开始文档 RAG 索引: task_id={task_id}, file={file_path}")
        loader = get_langchain_loader()
        result = await loader.load_and_index(file_path, task_id)

        if result.success:
            logger.info(
                f"[Upload] 文档 RAG 索引完成: task_id={task_id}, "
                f"chunks={len(result.documents)}, chars={result.total_chars}"
            )
        else:
            logger.warning(
                f"[Upload] 文档 RAG 索引失败: task_id={task_id}, "
                f"error={result.error_message}"
            )
    except Exception as e:
        logger.error(f"[Upload] 文档 RAG 索引异常: task_id={task_id}, error={e}", exc_info=True)


# ============================================================================
# 模拟处理流程（保留作为 fallback / 测试模式）
# ============================================================================

async def simulate_processing(task_id: int, db: Session):
    """
    模拟处理流程（fallback / 测试模式）

    当 USE_REAL_ENGINE=false 或真实分析不可用时使用。
    使用 asyncio.sleep 模拟耗时，保持进度事件格式不变。
    """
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


# ============================================================================
# 进度事件辅助函数
# ============================================================================

def _emit_progress_event(task_id: int, stage: str, percent: float, message: str, last_stage: dict):
    """
    发出进度事件，必要时附带阶段切换事件

    Args:
        task_id: 任务ID
        stage: 当前阶段 key
        percent: 进度百分比
        message: 进度消息
        last_stage: 记录上一阶段的 dict（使用 dict 实现可变闭包）
    """
    if task_id not in processing_tasks:
        return

    stage_name = STAGE_NAME_MAP.get(stage, stage)

    # 检测阶段切换（prev_stage 为空字符串表示初始状态，首次进入也视为阶段切换）
    prev_stage = last_stage.get("value")
    if prev_stage is not None and prev_stage != stage:
        processing_tasks[task_id]["events"].append({
            "type": "stage_change",
            "previous_stage": prev_stage,
            "new_stage": stage,
            "new_stage_name": stage_name,
        })

    last_stage["value"] = stage

    # 更新当前阶段
    processing_tasks[task_id]["stage"] = stage
    processing_tasks[task_id]["stage_name"] = stage_name

    # 进度事件
    processing_tasks[task_id]["events"].append({
        "type": "progress",
        "stage": stage,
        "stage_name": stage_name,
        "progress_percent": percent,
        "message": message,
        "timestamp": datetime.now().isoformat(),
    })


def _emit_complete_event(task_id: int, report_id: int = None):
    """发出完成事件"""
    if task_id not in processing_tasks:
        return

    event = {
        "type": "complete",
        "stage": "complete",
        "progress_percent": 100,
        "message": "处理完成",
        "timestamp": datetime.now().isoformat(),
    }
    if report_id:
        event["report_id"] = report_id
        event["download_url"] = f"/api/v1/report/{report_id}/download"
        event["preview_url"] = f"/api/v1/report/{report_id}/preview"

    processing_tasks[task_id]["events"].append(event)


def _emit_error_event(task_id: int, message: str, diagnostic: dict = None):
    """发出错误事件"""
    if task_id not in processing_tasks:
        processing_tasks[task_id] = {"events": []}

    event_data = {
        "type": "error",
        "stage": "failed",
        "message": message,
        "timestamp": datetime.now().isoformat(),
    }
    if diagnostic:
        event_data["diagnostic"] = diagnostic

    processing_tasks[task_id]["events"].append(event_data)


def _set_task_failed(task_id: int, db: Session, error_message: str):
    """将任务标记为失败"""
    task = db.query(UploadTask).filter(UploadTask.id == task_id).first()
    if task:
        task.task_status = "failed"
        task.current_stage = "failed"
        task.error_message = error_message
        db.commit()


def _release_processing_task(task_id: int):
    """标记该任务的后台处理已结束（保留 events 供 SSE 读取，但允许再次触发处理）。"""
    entry = processing_tasks.get(task_id)
    if entry is not None:
        entry["running"] = False


async def _run_processing(process_fn, task_id: int, db: Session):
    """后台处理包装：无论成功/失败都释放 running 标记，避免任务无法重跑。"""
    try:
        await process_fn(task_id, db)
    finally:
        _release_processing_task(task_id)


# ============================================================================
# 路由定义
# ============================================================================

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
        user_id=current_user.id,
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
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if ext not in settings.ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(settings.ALLOWED_EXTENSIONS)
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: .{ext}，仅支持: {allowed_str}")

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
            "parse_error": f.parse_error,
            "sheet_count": f.sheet_count,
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
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    running_entry = processing_tasks.get(task_id)
    if running_entry and running_entry.get("running"):
        return success_response({"task_id": task_id, "status": "already_processing"})

    # 同步置为处理中：保证 process 返回后状态查询不会读到上一轮的 completed
    task.task_status = "processing"
    task.current_stage = "parsing"
    task.progress_percent = 0
    task.error_message = None
    if not task.started_at:
        task.started_at = datetime.now()
    db.commit()

    processing_tasks[task_id] = {"events": [], "running": True}

    # 根据配置选择处理模式
    if settings.USE_REAL_ENGINE:
        asyncio.create_task(_run_processing(real_processing, task_id, db))
        mode = "real"
    else:
        asyncio.create_task(_run_processing(simulate_processing, task_id, db))
        mode = "simulate"

    return success_response({
        "task_id": task_id,
        "status": "processing",
        "mode": mode,
        "message": "任务已开始处理"
    })


@router.get("/tasks")
async def list_tasks(
    page: int = 1,
    page_size: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(UploadTask).filter(
        UploadTask.is_deleted == False,
        UploadTask.user_id == current_user.id
    )
    total = query.count()
    tasks = query.order_by(UploadTask.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()

    task_list = [{
        "task_id": t.id,
        "task_no": t.task_no,
        "task_name": t.task_name,
        "report_period": t.report_period,
        "company_name": t.company_name,
        "task_status": t.task_status,
        "current_stage": t.current_stage,
        "progress_percent": t.progress_percent,
        "created_at": t.created_at.isoformat() if t.created_at else ""
    } for t in tasks]

    return success_response(task_list)


@router.get("/tasks/{task_id}")
async def get_task(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(UploadTask).filter(
        UploadTask.id == task_id,
        UploadTask.user_id == current_user.id
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    files = db.query(UploadFileModel).filter(
        UploadFileModel.task_id == task_id,
        UploadFileModel.is_deleted == False
    ).order_by(UploadFileModel.id.asc()).all()

    # C3：存在失败文件时显式返回 has_file_errors，避免前端误判为全部成功
    has_file_errors = any((f.parse_status or "") == "failed" for f in files)

    # C4：同类型报表冲突等需人工确认的项，持久化在 conflict_items
    conflict_rows = db.query(ConflictItem).filter(
        ConflictItem.task_id == task_id,
        ConflictItem.is_resolved == False,
        ConflictItem.conflict_type == "duplicate_statement_type",
    ).all()
    pending_confirmations = [{
        "conflict_id": c.id,
        "conflict_type": c.conflict_type,
        "description": c.description,
        "source_statements": c.source_statements,
    } for c in conflict_rows]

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
        "has_file_errors": has_file_errors,
        "pending_confirmations": pending_confirmations,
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
            "parse_error": f.parse_error,
            "sheet_count": f.sheet_count,
            "uploaded_at": f.uploaded_at.isoformat() if f.uploaded_at else ""
        } for f in files]
    })


@router.get("/tasks/{task_id}/status")
async def get_task_status(task_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """获取任务状态（别名接口，兼容 /tasks/{id}/status 调用方式）
    返回与 GET /tasks/{id} 相同的数据结构，方便测试脚本和文档统一表述。
    """
    return await get_task(task_id, current_user, db)
