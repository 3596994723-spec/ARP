import asyncio
import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel, Field

from app.database import get_db
from app.models import Conversation, ChatMessage, User
from app.utils.response import success_response
from app.routers.auth import get_current_user
from app.agents.engine import get_agent_engine

router = APIRouter(prefix="/chat", tags=["聊天"])


class SendMessageRequest(BaseModel):
    """发送消息请求体"""
    content: str = Field(..., description="消息内容", min_length=1)
    task_id: int | None = Field(None, description="关联的任务ID")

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
        items.append(msg_item)
    
    if not items:
        items = [{
            "id": 1,
            "role": "assistant",
            "content": "您好！我是审报通财务分析助手。请问有什么可以帮您的？",
            "timestamp": datetime.now().isoformat()
        }]
    
    return success_response(items)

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

    async def event_generator():
        """SSE 事件生成器"""
        full_response = ""
        tool_calls_info = []

        try:
            agent_engine = get_agent_engine()
            
            # 调用 Agent 流式对话（传入db用于加载历史）
            async for event in agent_engine.chat_stream(
                conversation_id=str(conversation_id),
                user_input=request.content,
                user_id=current_user.id,
                db=db
            ):
                # 解析事件
                lines = event.strip().split("\n")
                event_type = ""
                event_data = ""
                
                for line in lines:
                    if line.startswith("event: "):
                        event_type = line[7:]
                    elif line.startswith("data: "):
                        event_data = line[6:]
                
                if not event_type:
                    continue

                try:
                    data = json.loads(event_data) if event_data else {}
                except json.JSONDecodeError:
                    data = {"raw": event_data}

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

                elif event_type == "tool_start":
                    # 工具开始调用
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
                    # 工具执行中
                    yield {
                        "event": "tool_running",
                        "data": json.dumps({
                            "tool": data.get("tool", ""),
                            "status": "running"
                        }, ensure_ascii=False)
                    }

                elif event_type == "tool_end":
                    # 工具调用完成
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
                    # 工具调用错误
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
                    # 对话结束
                    yield {
                        "event": "done",
                        "data": json.dumps({
                            "done": True,
                            "tool_calls": tool_calls_info
                        }, ensure_ascii=False)
                    }

                elif event_type == "error":
                    # 错误
                    yield {
                        "event": "error",
                        "data": json.dumps({
                            "message": data.get("message", "未知错误")
                        }, ensure_ascii=False)
                    }

            # 保存助手消息到数据库
            if full_response:
                msg_metadata = json.dumps({"tool_calls": tool_calls_info}, ensure_ascii=False) if tool_calls_info else None
                ai_msg = ChatMessage(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=full_response,
                    message_type="text",
                    msg_metadata=msg_metadata
                )
                db.add(ai_msg)

                # 更新会话最后消息时间
                conv = db.query(Conversation).filter(
                    Conversation.id == conversation_id
                ).first()
                if conv:
                    conv.last_message_at = datetime.now()

                db.commit()
                
                # Agent完成后，可以选择失效缓存（保持一致性，这里不失效，因为刚写入缓存是最新的）

        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"message": f"处理消息时发生错误: {str(e)}"}, ensure_ascii=False)
            }

    return EventSourceResponse(event_generator())
