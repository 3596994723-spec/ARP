import asyncio
import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from app.database import get_db
from app.models import Conversation, ChatMessage
from app.utils.response import success_response

router = APIRouter(prefix="/chat", tags=["聊天"])

@router.get("/conversations")
async def list_conversations(db: Session = Depends(get_db)):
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
async def create_conversation(title: str = "新对话", task_id: int = None, db: Session = Depends(get_db)):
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
async def get_messages(conversation_id: int, db: Session = Depends(get_db)):
    messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.is_deleted == False
    ).order_by(ChatMessage.created_at.asc()).all()
    
    items = []
    for m in messages:
        items.append({
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "timestamp": m.created_at.isoformat() if m.created_at else ""
        })
    
    if not items:
        items = [{
            "id": 1,
            "role": "assistant",
            "content": "您好！我是审报通财务分析助手。请问有什么可以帮您的？",
            "timestamp": datetime.now().isoformat()
        }]
    
    return success_response(items)

@router.post("/conversations/{conversation_id}/messages")
async def send_message(conversation_id: int, content: str, db: Session = Depends(get_db)):
    user_msg = ChatMessage(
        conversation_id=conversation_id,
        role="user",
        content=content,
        message_type="text"
    )
    db.add(user_msg)
    db.commit()
    
    async def event_generator():
        responses = [
            "您好！我正在分析您的问题...",
            "根据您上传的财务报表数据，",
            f"关于\"{content}\"，我的分析如下：",
            "该公司2025年度整体财务状况良好。",
            "主要优势：盈利能力突出，ROE达18.5%；现金流健康。",
            "关注点：存货周转率略低于行业平均，建议关注库存管理。"
        ]
        
        for text in responses:
            yield {
                "event": "message",
                "data": json.dumps({"role": "assistant", "content": text, "done": False}, ensure_ascii=False)
            }
            await asyncio.sleep(0.3)
        
        yield {
            "event": "done",
            "data": json.dumps({"done": True}, ensure_ascii=False)
        }
        
        full_response = " ".join(responses)
        ai_msg = ChatMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=full_response,
            message_type="text"
        )
        db.add(ai_msg)
        
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv:
            conv.last_message_at = datetime.now()
        
        db.commit()
    
    return EventSourceResponse(event_generator())
