import asyncio
import json
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

from app.database import get_db
from app.models import Conversation, ChatMessage, User
from app.utils.response import success_response
from app.routers.auth import get_current_user
from app.agents.engine import get_agent_engine
from app.agents.citation_manager import CitationManager
from app.exceptions import ERROR_CODES
from app.config import settings

router = APIRouter(prefix="/chat", tags=["聊天"])


class SendMessageRequest(BaseModel):
    """发送消息请求体"""
    content: str = Field(..., description="消息内容", min_length=1)
    task_id: int | None = Field(None, description="关联的任务ID")
    engine: str = Field("coze", description="引擎类型: local（本地Agent引擎）或 coze（扣子智能体）")

@router.get("/conversations")
async def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(Conversation).filter(Conversation.is_deleted == False).order_by(Conversation.updated_at.desc()).all()
    
    items = []
    for c in convs:
        msg_count = db.query(ChatMessage).filter(ChatMessage.conversation_id == c.id).count()
        last_msg = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == c.id,
            ChatMessage.role == "assistant"
        ).order_by(ChatMessage.created_at.desc()).first()
        
        items.append({
            "id": c.id,
            "title": c.title,
            "last_message": last_msg.content[:50] + "..." if last_msg and len(last_msg.content) > 50 else (last_msg.content if last_msg else ""),
            "last_message_time": c.last_message_at.isoformat() if c.last_message_at else "",
            "message_count": msg_count,
            "task_id": c.task_id,
            "created_at": c.created_at.isoformat() if c.created_at else ""
        })
    
    if not items:
        items = [{
            "id": 1,
            "title": "新对话",
            "last_message": "",
            "last_message_time": datetime.now().isoformat(),
            "message_count": 0,
            "created_at": datetime.now().isoformat()
        }]
    
    return success_response(items)

@router.post("/conversations")
async def create_conversation(title: str = "新对话", task_id: int = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = Conversation(
        title=title,
        task_id=task_id,
        last_message_at=datetime.now()
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    
    welcome_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content="您好！我是审报通财务分析助手。请问有什么可以帮您的？",
        message_type="text"
    )
    db.add(welcome_msg)
    db.commit()
    
    return success_response({
        "id": conv.id,
        "title": conv.title,
        "last_message": "您好！我是审报通财务分析助手。请问有什么可以帮您的？",
        "last_message_time": datetime.now().isoformat(),
        "message_count": 1,
        "task_id": conv.task_id,
        "created_at": conv.created_at.isoformat() if conv.created_at else ""
    })

@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.is_deleted == False
    ).order_by(ChatMessage.created_at.asc()).all()
    
    items = []
    for m in messages:
        msg_item = {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "timestamp": m.created_at.isoformat() if m.created_at else ""
        }
        # 解析元数据，添加工具调用信息
        if m.msg_metadata:
            try:
                meta = json.loads(m.msg_metadata)
                if "tool_calls" in meta:
                    msg_item["tool_calls"] = meta["tool_calls"]
            except (json.JSONDecodeError, TypeError):
                pass
        # 解析引用数据
        if m.msg_citations:
            try:
                citations_data = json.loads(m.msg_citations)
                msg_item["citations"] = citations_data
                # 计算可信度
                if citations_data:
                    high = sum(1 for c in citations_data if c.get("confidence") == "high")
                    med = sum(1 for c in citations_data if c.get("confidence") == "medium")
                    low = sum(1 for c in citations_data if c.get("confidence") == "low")
                    total = len(citations_data)
                    score = (high * 1 + med * 0.6 + low * 0.2) / total * 100 if total > 0 else 0
                    msg_item["confidence"] = {
                        "level": "high" if score >= 80 else "medium" if score >= 50 else "low",
                        "score": round(score, 1),
                        "total_citations": total
                    }
            except (json.JSONDecodeError, TypeError):
                pass
        items.append(msg_item)
    
    if not items:
        items = [{
            "id": 1,
            "role": "assistant",
            "content": "您好！我是审报通财务分析助手。请问有什么可以帮您的？",
            "timestamp": datetime.now().isoformat()
        }]
    
    return success_response(items)


def _save_assistant_message(db: Session, conversation_id: int, content: str, tool_calls_info: list = None, citations: list = None, confidence: dict = None):
    """
    保存助手消息到数据库（辅助函数，确保消息持久化）
    
    Args:
        db: 数据库会话
        conversation_id: 会话ID
        content: 消息内容
        tool_calls_info: 工具调用信息
        citations: 引用数据列表
        confidence: 可信度信息
    """
    if not content:
        return
    
    try:
        msg_metadata = json.dumps({"tool_calls": tool_calls_info}, ensure_ascii=False) if tool_calls_info else None
        msg_citations = json.dumps(citations, ensure_ascii=False) if citations else None
        ai_msg = ChatMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            message_type="text",
            msg_metadata=msg_metadata,
            msg_citations=msg_citations
        )
        db.add(ai_msg)
        
        # 更新会话最后消息时间
        conv = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        if conv:
            conv.last_message_at = datetime.now()
        
        db.commit()
        logger.debug(f"[Chat] 助手消息已保存，长度={len(content)}, 引用数={len(citations) if citations else 0}")
    except Exception as e:
        logger.error(f"[Chat] 保存助手消息失败: {e}")
        db.rollback()
        raise


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: int,
    request: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发送消息并获取流式回复
    
    使用 Agent 引擎处理用户消息，支持工具调用和流式输出。
    """
    # 保存用户消息
    user_msg = ChatMessage(
        conversation_id=conversation_id,
        role="user",
        content=request.content,
        message_type="text"
    )
    db.add(user_msg)
    db.commit()

    # 获取会话信息（包含关联的 task_id）
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.is_deleted == False
    ).first()
    
    # 确定最终使用的 task_id：优先使用请求传入的，其次使用会话已有的
    task_id = conv.task_id if conv and conv.task_id else None
    if request.task_id and request.task_id != task_id:
        # 请求中传了新的 task_id，更新会话
        if conv:
            conv.task_id = request.task_id
            db.commit()
            db.refresh(conv)
        task_id = request.task_id
        logger.info(f"[Chat] 会话 {conversation_id} 更新关联任务ID: {task_id}")
    elif task_id:
        logger.info(f"[Chat] 会话 {conversation_id} 关联任务ID: {task_id}")

    async def event_generator():
        """SSE 事件生成器"""
        full_response = ""
        tool_calls_info = []
        saved = False
        coze_failed = False  # 扣子模式是否失败（用于降级）

        async def _stream_local_engine(show_fallback_notice: bool = False):
            """本地引擎流式输出（内部复用）"""
            nonlocal full_response, tool_calls_info, saved
            agent_engine = get_agent_engine()
            async for event in agent_engine.chat_stream(
                conversation_id=str(conversation_id),
                user_input=request.content,
                user_id=current_user.id,
                db=db,
                task_id=task_id
            ):
                if not isinstance(event, dict):
                    continue

                event_type = event.get("type", "")
                data = event.get("data", {})

                if event_type == "message":
                    content = data.get("content", "")
                    full_response += content
                    yield {
                        "event": "message",
                        "data": json.dumps({
                            "role": "assistant",
                            "content": content,
                            "done": False
                        }, ensure_ascii=False)
                    }

                elif event_type == "thinking":
                    content = data.get("content", "")
                    yield {
                        "event": "thinking",
                        "data": json.dumps({
                            "content": content,
                            "done": False
                        }, ensure_ascii=False)
                    }

                elif event_type == "rag_result":
                    results = data.get("results", [])
                    yield {
                        "event": "rag_result",
                        "data": json.dumps({
                            "results": results
                        }, ensure_ascii=False)
                    }

                elif event_type == "tool_start":
                    tool_name = data.get("tool", "")
                    tool_calls_info.append({"name": tool_name, "status": "running"})
                    yield {
                        "event": "tool_start",
                        "data": json.dumps({
                            "tool": tool_name,
                            "status": "running"
                        }, ensure_ascii=False)
                    }

                elif event_type == "tool_running":
                    yield {
                        "event": "tool_running",
                        "data": json.dumps({
                            "tool": data.get("tool", ""),
                            "status": "running"
                        }, ensure_ascii=False)
                    }

                elif event_type == "tool_end":
                    tool_name = data.get("tool", "")
                    for tc in tool_calls_info:
                        if tc["name"] == tool_name:
                            tc["status"] = "success"
                            tc["result"] = data.get("result", "")
                            break
                    yield {
                        "event": "tool_end",
                        "data": json.dumps({
                            "tool": tool_name,
                            "status": "success",
                            "result": data.get("result", "")
                        }, ensure_ascii=False)
                    }

                elif event_type == "tool_error":
                    tool_name = data.get("tool", "")
                    for tc in tool_calls_info:
                        if tc["name"] == tool_name:
                            tc["status"] = "error"
                            tc["error"] = data.get("error", "")
                            break
                    yield {
                        "event": "tool_error",
                        "data": json.dumps({
                            "tool": tool_name,
                            "status": "error",
                            "error": data.get("error", "")
                        }, ensure_ascii=False)
                    }

                elif event_type == "done":
                    if "tool_calls" in data and data["tool_calls"]:
                        tool_calls_info = data["tool_calls"]
                    # 计算引用和可信度
                    citation_mgr = CitationManager()
                    for tc in tool_calls_info:
                        if tc.get("result") and tc.get("name"):
                            citation_mgr.add_from_tool_result(tc["name"], tc.get("result"), task_id=task_id)
                    citations = citation_mgr.to_list()
                    confidence = citation_mgr.calculate_confidence()
                    yield {
                        "event": "done",
                        "data": json.dumps({
                            "done": True,
                            "tool_calls": tool_calls_info,
                            "citations": citations,
                            "confidence": confidence
                        }, ensure_ascii=False)
                    }
                    if full_response and not saved:
                        _save_assistant_message(db, conversation_id, full_response, tool_calls_info, citations, confidence)
                        saved = True

                elif event_type == "error":
                    raw_error = data.get("message", "未知错误")
                    error_code = data.get("code", 5001)
                    logger.warning(f"[Chat SSE] Agent error: {raw_error}")
                    yield {
                        "event": "error",
                        "data": json.dumps({
                            "code": error_code,
                            "message": raw_error
                        }, ensure_ascii=False)
                    }

        try:
            # 判断使用哪个引擎
            use_coze = (
                request.engine == "coze"
                and settings.COZE_ENABLED
                and settings.COZE_API_KEY
                and settings.COZE_BOT_ID
            )

            if use_coze:
                # ========== 扣子智能体模式 ==========
                logger.info(
                    f"[Chat SSE] 使用扣子引擎: user_id={current_user.id}, "
                    f"conversation_id={conversation_id}, "
                    f"input_len={len(request.content)}"
                )
                try:
                    from app.services.coze_client import get_coze_client
                    coze_client = get_coze_client()

                    # ========== RAG 知识库检索（带5秒超时保护）==========
                    rag_context = ""
                    if settings.RAG_ENABLED:
                        try:
                            from app.services.rag_service import get_knowledge_base_async

                            async def _do_rag_search():
                                try:
                                    kb = await get_knowledge_base_async()
                                    if kb.is_ready:
                                        results = await kb.search(request.content, top_k=settings.RAG_TOP_K)
                                        return kb, results
                                    return kb, []
                                except Exception:
                                    return None, []

                            result = await asyncio.wait_for(_do_rag_search(), timeout=5.0)
                            kb, rag_results = result
                            if kb and rag_results:
                                rag_context = kb.format_context(rag_results)
                                logger.info(f"[Chat SSE] RAG检索完成，命中 {len(rag_results)} 条知识")
                                # 发送 rag_result 事件给前端
                                yield {
                                    "event": "rag_result",
                                    "data": json.dumps({
                                        "results": [
                                            {
                                                "title": r["title"],
                                                "content": r["content"],
                                                "source": r["source"],
                                                "similarity": r["similarity"],
                                                "category": r["category"],
                                            }
                                            for r in rag_results
                                        ]
                                    }, ensure_ascii=False)
                                }
                            else:
                                logger.debug(f"[Chat SSE] RAG无匹配结果或索引未就绪，跳过")
                        except asyncio.TimeoutError:
                            logger.warning(f"[Chat SSE] RAG检索超时（5秒），跳过知识库检索")
                        except Exception as e:
                            logger.warning(f"[Chat SSE] RAG检索异常: {e}")
                    # ====================================

                    # 从数据库加载历史消息
                    history_msgs = db.query(ChatMessage).filter(
                        ChatMessage.conversation_id == conversation_id,
                        ChatMessage.is_deleted == False
                    ).order_by(ChatMessage.created_at.asc()).all()

                    history_list = []
                    for m in history_msgs:
                        msg_dict = {
                            "role": m.role,
                            "content": m.content,
                        }
                        # 携带元数据（工具调用信息等）
                        if m.msg_metadata:
                            try:
                                msg_dict["metadata"] = json.loads(m.msg_metadata)
                            except json.JSONDecodeError:
                                pass
                        history_list.append(msg_dict)

                    # 如果有关联任务，在用户消息前注入任务上下文（用于扣子智能体）
                    coze_user_input = request.content
                    if task_id:
                        coze_user_input = (
                            f"【系统提示：当前对话关联的任务ID为 {task_id}。"
                            f"当用户询问财务数据、指标计算、勾稽校验、报表质量、生成报告、风险分析等问题时，"
                            f"默认使用此 task_id 调用相关工具。】\n\n"
                            f"{request.content}"
                        )
                        logger.info(f"[Chat SSE] 扣子模式已注入任务上下文，task_id={task_id}")

                    # 调用扣子 API 流式对话
                    async for event in coze_client.chat_stream(
                        user_input=coze_user_input,
                        user_id=f"user_{current_user.id}",
                        conversation_id=str(conversation_id),
                        history_messages=history_list,
                        rag_context=rag_context,
                    ):
                        if not isinstance(event, dict):
                            continue

                        event_type = event.get("type", "")
                        data = event.get("data", {})

                        if event_type == "message":
                            # 文本内容
                            content = data.get("content", "")
                            full_response += content
                            yield {
                                "event": "message",
                                "data": json.dumps({
                                    "role": "assistant",
                                    "content": content,
                                    "done": False
                                }, ensure_ascii=False)
                            }

                        elif event_type == "thinking":
                            # 思考内容
                            content = data.get("content", "")
                            yield {
                                "event": "thinking",
                                "data": json.dumps({
                                    "content": content,
                                    "done": False
                                }, ensure_ascii=False)
                            }

                        elif event_type == "tool_start":
                            # 工具开始调用
                            tool_name = data.get("tool", "")
                            tool_id = data.get("id", "")
                            tool_params = data.get("params", {})
                            # 先检查是否已存在同名工具
                            found = False
                            for tc in tool_calls_info:
                                if tool_id and tc.get("id") == tool_id:
                                    tc["status"] = "running"
                                    found = True
                                    break
                            if not found:
                                tool_calls_info.append({
                                    "name": tool_name,
                                    "id": tool_id,
                                    "status": "running",
                                    "params": tool_params,
                                })
                            yield {
                                "event": "tool_start",
                                "data": json.dumps({
                                    "tool": tool_name,
                                    "id": tool_id,
                                    "status": "running",
                                    "params": tool_params,
                                }, ensure_ascii=False)
                            }

                        elif event_type == "tool_end":
                            # 工具调用完成
                            tool_name = data.get("tool", "")
                            tool_id = data.get("id", "")
                            tool_result = data.get("result", "")
                            for tc in tool_calls_info:
                                if tool_id and tc.get("id") == tool_id:
                                    tc["status"] = "success"
                                    tc["result"] = tool_result
                                    break
                                elif tc["name"] == tool_name and tc.get("status") == "running":
                                    tc["status"] = "success"
                                    tc["result"] = tool_result
                                    break
                            yield {
                                "event": "tool_end",
                                "data": json.dumps({
                                    "tool": tool_name,
                                    "id": tool_id,
                                    "status": "success",
                                    "result": tool_result,
                                }, ensure_ascii=False)
                            }

                        elif event_type == "tool_error":
                            # 工具调用错误
                            tool_name = data.get("tool", "")
                            tool_id = data.get("id", "")
                            tool_error = data.get("error", "")
                            for tc in tool_calls_info:
                                if tool_id and tc.get("id") == tool_id:
                                    tc["status"] = "failed"
                                    tc["error"] = tool_error
                                    break
                                elif tc["name"] == tool_name and tc.get("status") == "running":
                                    tc["status"] = "failed"
                                    tc["error"] = tool_error
                                    break
                            yield {
                                "event": "tool_error",
                                "data": json.dumps({
                                    "tool": tool_name,
                                    "id": tool_id,
                                    "status": "failed",
                                    "error": tool_error,
                                }, ensure_ascii=False)
                            }

                        elif event_type == "done":
                            # 对话结束
                            if "tool_calls" in data and data["tool_calls"]:
                                tool_calls_info = data["tool_calls"]
                            # 计算引用和可信度
                            citation_mgr = CitationManager()
                            for tc in tool_calls_info:
                                if tc.get("result") and tc.get("name"):
                                    citation_mgr.add_from_tool_result(tc["name"], tc.get("result"), task_id=task_id)
                            citations = citation_mgr.to_list()
                            confidence = citation_mgr.calculate_confidence()
                            yield {
                                "event": "done",
                                "data": json.dumps({
                                    "done": True,
                                    "tool_calls": tool_calls_info,
                                    "citations": citations,
                                    "confidence": confidence
                                }, ensure_ascii=False)
                            }
                            # 正常结束时保存消息
                            if full_response and not saved:
                                _save_assistant_message(db, conversation_id, full_response, tool_calls_info, citations, confidence)
                                saved = True

                        elif event_type == "error":
                            # 错误事件：如果还没有内容输出，降级到本地引擎
                            raw_error = data.get("message", "未知错误")
                            error_code = data.get("code", 5102)
                            logger.warning(f"[Chat SSE] Coze error event: {raw_error}")
                            if not full_response and not tool_calls_info:
                                # 还没有输出任何内容，自动降级到本地引擎
                                logger.info("[Chat SSE] Coze返回错误且无内容输出，自动降级到本地引擎")
                                yield {
                                    "event": "message",
                                    "data": json.dumps({
                                        "role": "assistant",
                                        "content": "> ⚙️ 扣子智能体暂时不可用，已自动切换到本地 TRAE 智能体为您服务。\n\n",
                                        "done": False
                                    }, ensure_ascii=False)
                                }
                                # 重置状态并调用本地引擎
                                full_response = ""
                                tool_calls_info = []
                                async for evt in _stream_local_engine():
                                    yield evt
                                return
                            else:
                                # 已有内容输出，直接返回错误
                                yield {
                                    "event": "error",
                                    "data": json.dumps({
                                        "code": error_code,
                                        "message": raw_error
                                    }, ensure_ascii=False)
                                }

                except Exception as coze_err:
                    # 扣子模式异常：如果还没有内容，降级到本地引擎
                    import traceback
                    logger.warning(f"[Chat SSE] Coze模式异常，尝试降级: {coze_err}\n{traceback.format_exc()}")
                    if not full_response and not tool_calls_info:
                        logger.info("[Chat SSE] Coze模式异常且无内容输出，自动降级到本地引擎")
                        yield {
                            "event": "message",
                            "data": json.dumps({
                                "role": "assistant",
                                "content": "> ⚙️ 扣子智能体暂时不可用，已自动切换到本地 TRAE 智能体为您服务。\n\n",
                                "done": False
                            }, ensure_ascii=False)
                        }
                        # 重置状态并调用本地引擎
                        full_response = ""
                        tool_calls_info = []
                        async for evt in _stream_local_engine():
                            yield evt
                    else:
                        # 已有内容输出，抛出异常由外层处理
                        raise

            else:
                # ========== 本地 Agent 引擎模式 ==========
                # 如果用户选择了扣子但配置未启用，发送降级提示
                if request.engine == "coze":
                    yield {
                        "event": "message",
                        "data": json.dumps({
                            "role": "assistant",
                            "content": "> ⚙️ 扣子智能体暂未配置，已自动切换到本地 TRAE 智能体为您服务。\n\n",
                            "done": False
                        }, ensure_ascii=False)
                    }

                async for evt in _stream_local_engine():
                    yield evt

        except asyncio.CancelledError:
            # 客户端断开连接，保存已生成的内容
            logger.info(f"[Chat] 客户端断开连接，保存已生成内容（{len(full_response)}字）")
            if full_response and not saved:
                # 快速计算引用
                citation_mgr = CitationManager()
                for tc in tool_calls_info:
                    if tc.get("result") and tc.get("name"):
                        citation_mgr.add_from_tool_result(tc["name"], tc.get("result"), task_id=task_id)
                citations = citation_mgr.to_list()
                confidence = citation_mgr.calculate_confidence()
                _save_assistant_message(db, conversation_id, full_response, tool_calls_info, citations, confidence)
                saved = True
            raise
        except Exception as e:
            import traceback
            logger.error(f"SSE事件生成异常: {e}\n{traceback.format_exc()}")
            # 返回友好的错误信息，不暴露技术细节
            yield {
                "event": "error",
                "data": json.dumps({
                    "code": 5001,
                    "message": ERROR_CODES.get(5001, "AI服务暂时不可用，请稍后重试")
                }, ensure_ascii=False)
            }
        finally:
            # 最终确保：如果有内容且还没保存，就保存
            if full_response and not saved:
                try:
                    citation_mgr = CitationManager()
                    for tc in tool_calls_info:
                        if tc.get("result") and tc.get("name"):
                            citation_mgr.add_from_tool_result(tc["name"], tc.get("result"), task_id=task_id)
                    citations = citation_mgr.to_list()
                    confidence = citation_mgr.calculate_confidence()
                    _save_assistant_message(db, conversation_id, full_response, tool_calls_info, citations, confidence)
                except Exception as save_err:
                    logger.error(f"保存助手消息失败: {save_err}")

    return EventSourceResponse(event_generator())
