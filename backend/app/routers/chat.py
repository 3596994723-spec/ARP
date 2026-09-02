import asyncio
import json
import logging
import re
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# P2-6: 对话输出轻量清洗（在路由边界执行，不修改智能体引擎核心）
# 虚词集合：这些字几乎从不作为 AA 式叠词出现，若被引擎重复拼贴（如“的的”）视为异常
_FUNCTION_CHARS = set("的了么吧呢啊哦呀吗嘛哟啦呗吧些之其与或而则但却并且只是就连更最很都也不在于是为以而")
_CJK_REPEAT_RE = re.compile(r"([\u4e00-\u9fff])(\1+)")
_ROLE_LABEL_LINE_RE = re.compile(r"(?im)^[ \t]*(?:assistant|user|system)[ \t]*$")

# P2-6 增强 · 内部思维/工具规划泄漏兜底清洗（不改智能体引擎核心，在路由边界剥离）
# 1) <thinking>...</thinking> 整块
# 2) 游离的 <lying> </lying> 等非标准标记标签本体
# 3) 独立的“思考：”/“第一轮：”等规划前缀行 与 裸 **...** 类占位
_LEAK_STANDARD_BLOCK_RE = re.compile(r"<thinking>.*?</thinking>", re.S)
_LEAK_TAG_RUN_RE = re.compile(r"</?\s*(?:thinking|lying|assistant|user|system|reasoning)\s*/?>", re.I)
_LEAK_PLAN_LINE_RE = re.compile(r"(?im)^[ \t]*(?:思考|第一轮|第二轮|接下来|然后|先调用|调用[^。\n]{0,20}工具)[：:][^\n]*\n?")
_LEAK_PHONE_STAR_RE = re.compile(r"^\s*\*{2,}\s*(?:\n|$)", re.M)

# P1-5 增强 · 剥离【裸 thinking/思维】泄漏：模型未用 <thinking> 标签，
# 而把内部规划直接以 "1thinking"、"thinking："、"思维：" 等裸标记形态写进正文，
# 后面往往跟到 "-正式回答："/"-最终回答：" 分界。策略：命中裸标记后，
# 从分界（或文本末尾）整体丢弃规划段，只保留"正式回答"之后的真实内容。
_BARE_THINK_RE = re.compile(
    r"(?i)(?:^|[^A-Za-z<0-9])\d{0,2}\s*(?P<mark>thinking|内部思考|内部规划|思维过程|思考过程|reasoning)\s*[:：]?\s*\d{0,2}"
)
_LEAK_ANSWER_DIVIDER_RE = re.compile(
    r"[\-—>\s]*(?:正式回答|正式回复|最终回答|最终答案|以下为(?:我方|本次|.).{0,10}回答|下面.{0,4}回答|我的回答|回答)[：:]"
)
# P1-5 增强 · 硬性"正式回答"分界 + 分界前的工具规划痕迹判定
# 模型常把规划文本直接写进正文并以 "-正式回答："/"最终回答：" 收尾，但前方没有 thinking 标记。
# 此时只要存在硬性分界，且分界前的文本带有明显的规划痕迹（需要调用/工具名/计算指标等），
# 就把分界前的规划整体剥掉，只保留分界之后的真实回答。
_HARD_DIVIDER_RE = re.compile(
    r"(?:正式回答|正式回复|最终回答|最终答案|以下是正式回答|以下是我的回答)[：:]"
)
_PLAN_SIGNAL_RE = re.compile(
    r"(?:需要调用|调用{0,8}工具|calculate_metrics|check_articulation|generate_report|"
    r"get_financial_metrics|get_conflict_list|get_report_preview|parse_statement|get_task_progress|"
    r"calls-|(?:计算|分析)[\u4e00-\u9fff]{0,10}(?:指标|数据|情况)|(?:用户|客户)[\u4e00-\u9fff]{0,6}(?:想|问|要)(?:了解|分析|查看))"
)
# P1-5 形态三 · 工具回放泄漏：模型真调了工具，却把工具调用轨迹、原始 result 回放、
# "思考过程：" 等直接写进正文，且常无"正式回答"分界（以分析数据直接收尾）。
# 检测到回放特征后，只保留最后一个"分析正文头"（根据计算结果/综上/…）之后的内容。
_TOOL_TRACE_RE = re.compile(
    r"\d{0,3}[\s_]\s*calls\s*(?:=|：)?\s*[A-Za-z_]{3,40}\s*\([^)]{0,120}\)|"
    r"`{1,8}\s*\w*?(?:calculate_metrics|check_articulation|generate_report|get_financial_metrics|"
    r"get_conflict_list|get_report_preview|parse_statement|get_task_progress)\s*\([^)]{0,120}\)`{1,8}|"
    r"(?<=[\s(（，,：:；])(?:calculate_metrics|check_articulation|generate_report|get_financial_metrics|"
    r"get_conflict_list|get_report_preview|parse_statement|get_task_progress)\s*\([^)]{0,120}\)",
    re.I,
)
# 正文裸露的"工具名"（与提示词"正文禁止出现工具名/参数"规则对齐）：剥掉工具名 token，
# 顺带清理残留反引号/调用痕迹，避免"将调用calculate_metrics工具"这类 stub 泄漏工具内部名。
_TOOL_NAME_RE = re.compile(
    r"`?(?:calculate_metrics|check_articulation|generate_report|get_financial_metrics|"
    r"get_conflict_list|get_report_preview|parse_statement|get_task_progress)`?(?=[^a-zA-Z0-9_年%：:：]|$)",
    re.I,
)
_REPLAY_EVIDENCE_RE = re.compile(r"(?:calls\s*[A-Za-z_]*\(|[A-Za-z_]{2,40}_result[\s：:]|思考过程|内部思考|计算过程|观察[:：])", re.I)
_ANALYZE_HEADER_RE = re.compile(r"(?m)^[ \t]*(?:根据计算|通过以上|综合以上|综上|基于以上|由以上|以上(?:分析|可知)?|分析结论|结论|最终(?:分析|结论|结果)?|因此|所以|可以看到|可以看出|总体)[^:：\n]{0,8}[:：]?")


def _scrub_tool_replay(text: str) -> str:
    """剥离工具调用轨迹与原始结果/思考回放，只保留最后一个"分析正文头"之后的真实分析。"""
    text = _TOOL_TRACE_RE.sub("", text)
    if not _REPLAY_EVIDENCE_RE.search(text):
        return text
    headings = list(_ANALYZE_HEADER_RE.finditer(text))
    if headings:
        return text[headings[-1].start():].strip()
    # 无正文头：仅保留含指标数值的行
    lines = [ln for ln in text.splitlines()
             if re.search(r"[\u4e00-\u9fff]{2,}[:：][\-\d.]+%?", ln)]
    return "\n".join(lines).strip() if lines else ""


def _normalize_lead_trim(s: str) -> str:
    """清理被剥离规划段后残留的引导句碎片（去除尾部序号/标点/引导词）。"""
    s = re.sub(r"[\d\s\-—.:：，,]+$", "", s).rstrip()
    s = re.sub(r"(?:我将)?采取以下(?:步骤|方法)[：:]$", "", s).rstrip()
    return s


def _condense_repeat(m: re.Match) -> str:
    """合并异常叠字：虚词任意次数重复、或任意汉字 3 连及以上 → 单字；合法 AA 叠词（谢谢/慢慢/爸爸）保留。"""
    ch = m.group(1)
    if ch in _FUNCTION_CHARS or len(m.group(0)) >= 3:
        return ch
    return ch + ch


def _clean_assistant_text(text: str) -> str:
    """合并异常叠字、剥离内部思维/工具规划泄漏标记、压缩游离星号、去除角色标签泄漏。不改引擎核心。"""
    if not text:
        return text
    # 1) 剥离 <thinking>...</thinking> 思维块与游离非标准标记（<lying> 等）
    text = _LEAK_STANDARD_BLOCK_RE.sub("", text)
    text = _LEAK_TAG_RUN_RE.sub("", text)
    # 2) 剥离独立的思考/规划前缀行
    text = _LEAK_PLAN_LINE_RE.sub("", text)
    # 2.5) 剥离【裸 thinking/思维】规划泄漏段（保留"正式回答"之后的真实内容）
    tm = _BARE_THINK_RE.search(text)
    if tm and tm.group("mark") in ("thinking", "reasoning"):
        # thinking 标记最大出现次数兜底，避免误伤正文正常出现的英文词
        low = text.lower()
        if low.count("thinking") + low.count("reasoning") <= 2:
            seg_start = tm.start()
            div = _LEAK_ANSWER_DIVIDER_RE.search(text, seg_start)
            if div:
                text = text[div.end():]
            else:
                # 没有"正式回答"分界：丢弃 thinking 之前的引导句及其后全部规划正文
                text = _normalize_lead_trim(text[:seg_start])
    # 2.6) 兜底：无 thinking 标记但存在"正式回答"硬分界 + 前方规划痕迹 → 只保留分界后内容
    elif _PLAN_SIGNAL_RE.search(text[:240]):
        hd = _HARD_DIVIDER_RE.search(text, text.find("正式") if "正式" in text else 0)
        if hd:
            text = text[hd.end():]
    # 2.7) 工具回放泄漏：模型真调了工具却把调用轨迹/result回放/思考过程写进正文 → 只留最后分析正文头之后
    text = _scrub_tool_replay(text)
    # 2.8) 正文工具名剥离：去除裸露的工具名及反引号包装，与提示词"正文禁止出现工具名/参数"规则对齐
    text = _TOOL_NAME_RE.sub("", text)
    # 清理工具名剥离后可能残留的"调用 工具"这类碎片
    text = re.sub(r"(?:调用|使用|执行|运行)[\s，,。.、]+(?:工具|函数|接口)?", "", text)
    # 3) 去除出现在行首的"游离星号行首"与统一 markdown 星号（保留 **加粗**）
    text = _LEAK_PHONE_STAR_RE.sub("", text)
    # 4) 叠字合并（保留合法 AA 叠词）
    text = _CJK_REPEAT_RE.sub(_condense_repeat, text)
    # 5) 游离的 3+ 星号压缩为 **
    text = re.sub(r"\*{3,}", "**", text)
    # 6) 独立成行的 assistant/user 泄漏
    text = _ROLE_LABEL_LINE_RE.sub("", text)
    # 7) 清理剥离产生的多余空行
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


from app.database import get_db
from app.models import Conversation, ChatMessage, User, UploadFile, UploadTask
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
    stream_mode: str = Field("standard", description="流式输出模式: standard（标准增量）或 delta（精细逐字）")
    regenerate: bool = Field(False, description="是否为重新生成：基于最后一条用户问题重跑，不新增用户消息")

@router.get("/conversations")
async def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(Conversation).filter(
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).order_by(
        Conversation.is_pinned.desc(),
        Conversation.updated_at.desc()
    ).all()
    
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
            "created_at": c.created_at.isoformat() if c.created_at else "",
            "is_pinned": c.is_pinned
        })
    
    return success_response(items)

@router.get("/conversations/search")
async def search_conversations(
    keyword: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """搜索对话（按标题和消息内容搜索）"""
    keyword = keyword.strip()
    if not keyword:
        return success_response([])
    
    # 获取用户所有对话
    convs = db.query(Conversation).filter(
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).all()
    
    if not convs:
        return success_response([])
    
    conv_ids = [c.id for c in convs]
    
    # 搜索消息内容
    search_pattern = f"%{keyword}%"
    matched_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id.in_(conv_ids),
        ChatMessage.is_deleted == False,
        ChatMessage.content.ilike(search_pattern)
    ).all()
    
    # 按对话分组匹配的消息
    msg_by_conv = {}
    for msg in matched_messages:
        if msg.conversation_id not in msg_by_conv:
            msg_by_conv[msg.conversation_id] = []
        msg_by_conv[msg.conversation_id].append(msg)
    
    # 构建结果
    results = []
    for conv in convs:
        title_match = keyword.lower() in conv.title.lower()
        matched_msgs = msg_by_conv.get(conv.id, [])
        
        match_count = len(matched_msgs) + (1 if title_match else 0)
        if match_count == 0:
            continue
        
        last_msg = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == conv.id,
            ChatMessage.role == "assistant"
        ).order_by(ChatMessage.created_at.desc()).first()
        
        results.append({
            "id": conv.id,
            "title": conv.title,
            "last_message": last_msg.content[:50] + "..." if last_msg and len(last_msg.content) > 50 else (last_msg.content if last_msg else ""),
            "last_message_time": conv.last_message_at.isoformat() if conv.last_message_at else "",
            "message_count": len(matched_msgs),
            "task_id": conv.task_id,
            "created_at": conv.created_at.isoformat() if conv.created_at else "",
            "match_count": match_count,
            "matched_messages": [
                {
                    "id": m.id,
                    "content": m.content,
                    "role": m.role,
                    "created_at": m.created_at.isoformat() if m.created_at else ""
                }
                for m in matched_msgs[:5]
            ]
        })
    
    # 按匹配数排序
    results.sort(key=lambda x: x["match_count"], reverse=True)
    
    return success_response(results)

@router.post("/conversations")
async def create_conversation(title: str = "新对话", task_id: int = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = Conversation(
        title=title,
        user_id=current_user.id,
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

@router.put("/conversations/{conversation_id}")
async def update_conversation(
    conversation_id: int,
    title: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新对话信息（目前支持修改标题）"""
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).first()
    
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    if title is not None:
        title = title.strip()
        if not title:
            raise HTTPException(status_code=400, detail="标题不能为空")
        if len(title) > 200:
            raise HTTPException(status_code=400, detail="标题长度不能超过200字符")
        conv.title = title
    
    conv.updated_at = datetime.now()
    db.commit()
    db.refresh(conv)
    
    return success_response({
        "id": conv.id,
        "title": conv.title,
        "is_pinned": conv.is_pinned,
        "updated_at": conv.updated_at.isoformat() if conv.updated_at else ""
    })


@router.put("/conversations/{conversation_id}/pin")
async def pin_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """置顶对话"""
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).first()
    
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    conv.is_pinned = True
    conv.updated_at = datetime.now()
    db.commit()
    db.refresh(conv)
    
    return success_response({
        "id": conv.id,
        "is_pinned": True,
        "updated_at": conv.updated_at.isoformat() if conv.updated_at else ""
    })


@router.put("/conversations/{conversation_id}/unpin")
async def unpin_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """取消置顶对话"""
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).first()
    
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    conv.is_pinned = False
    conv.updated_at = datetime.now()
    db.commit()
    db.refresh(conv)
    
    return success_response({
        "id": conv.id,
        "is_pinned": False,
        "updated_at": conv.updated_at.isoformat() if conv.updated_at else ""
    })


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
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
    # 保存用户消息；重新生成时复用原问题，不新增用户消息
    if request.regenerate:
        last_user_msg = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == conversation_id,
            ChatMessage.role == "user"
        ).order_by(ChatMessage.id.desc()).first()
        if last_user_msg:
            # 清理最后一条用户问题之后残留的（旧/错误）回答，保证数据库与界面一致
            db.query(ChatMessage).filter(
                ChatMessage.conversation_id == conversation_id,
                ChatMessage.id > last_user_msg.id
            ).delete(synchronize_session=False)
            db.commit()
        else:
            # 没有历史用户消息，回退为普通新增
            user_msg = ChatMessage(
                conversation_id=conversation_id,
                role="user",
                content=request.content,
                message_type="text"
            )
            db.add(user_msg)
            db.commit()
    else:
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
    
    # 流式输出模式
    use_delta_mode = request.stream_mode == "delta"
    
    async def _yield_delta_content(content: str, delay: float = 0.01):
        """精细Delta模式：逐字输出内容，模拟打字机效果"""
        for i, char in enumerate(content):
            yield {
                "event": "message",
                "data": json.dumps({
                    "role": "assistant",
                    "delta": char,
                    "content": "",  # delta模式下delta字段存储增量
                    "done": False,
                    "mode": "delta"
                }, ensure_ascii=False)
            }
            # 短暂延迟模拟打字效果（仅在内容较长时添加延迟避免太慢）
            if i % 3 == 0:
                await asyncio.sleep(delay)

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
                    content = _clean_assistant_text(data.get("content", ""))
                    full_response += content
                    if use_delta_mode and content:
                        # Delta模式：逐字输出
                        async for delta_event in _yield_delta_content(content):
                            yield delta_event
                    else:
                        # 标准模式：增量输出
                        yield {
                            "event": "message",
                            "data": json.dumps({
                                "role": "assistant",
                                "content": content,
                                "done": False,
                                "mode": "standard"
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
                    # 对完整回复再做一次整体清洗（覆盖跨 chunk 被切碎的思维块/标记）
                    full_response = _clean_assistant_text(full_response)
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
                            "mode": "delta" if use_delta_mode else "standard",
                            "content": full_response,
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
                                        # 用户隔离：仅检索当前用户可见的知识与任务文档
                                        owned = {row[0] for row in db.query(UploadTask.id).filter(
                                            UploadTask.user_id == current_user.id
                                        ).all()}
                                        results = await kb.search_with_rerank(
                                            request.content, 
                                            top_k=settings.RAG_TOP_K,
                                            use_hybrid=True,
                                            user_id=current_user.id,
                                            allowed_task_ids=owned,
                                        )
                                        return kb, results
                                    return kb, []
                                except Exception:
                                    return None, []

                            result = await asyncio.wait_for(_do_rag_search(), timeout=5.0)
                            kb, rag_results = result
                            if kb and rag_results:
                                rag_context = kb.format_context(rag_results)
                                logger.info(f"[Chat SSE] RAG混合检索完成，命中 {len(rag_results)} 条知识")
                                # 发送 rag_result 事件给前端
                                yield {
                                    "event": "rag_result",
                                    "data": json.dumps({
                                        "results": [
                                            {
                                                "title": r["title"],
                                                "content": r["content"],
                                                "source": r["source"],
                                                "similarity": r.get("rerank_score", r["similarity"]),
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

                    # ========== 文档 RAG 检索：搜索用户上传文档中的相关内容 ==========
                    doc_context = ""
                    if task_id and settings.RAG_ENABLED:
                        try:
                            from app.services.rag_service import get_knowledge_base_async

                            async def _do_doc_search():
                                try:
                                    # 用户隔离：任务归属校验，防止跨用户检索他人文档
                                    task_owner = db.query(UploadTask).filter(
                                        UploadTask.id == task_id
                                    ).first()
                                    if not task_owner or task_owner.user_id != current_user.id:
                                        logger.warning(
                                            f"[Chat SSE] 文档RAG拒绝：task_id={task_id} "
                                            f"不属于 user_id={current_user.id}"
                                        )
                                        return None, []
                                    kb = await get_knowledge_base_async()
                                    if kb.is_ready:
                                        results = await kb.search_by_task(
                                            request.content, task_id=task_id, top_k=3
                                        )
                                        return kb, results
                                    return None, []
                                except Exception:
                                    return None, []

                            result = await asyncio.wait_for(_do_doc_search(), timeout=5.0)
                            kb, doc_results = result
                            if kb and doc_results:
                                doc_context = kb.format_document_context(doc_results)
                                logger.info(
                                    f"[Chat SSE] 文档RAG检索完成，task_id={task_id}, "
                                    f"命中 {len(doc_results)} 个文档块"
                                )
                                # 发送文档检索结果给前端
                                yield {
                                    "event": "rag_result",
                                    "data": json.dumps({
                                        "results": [
                                            {
                                                "title": r.get("title", f"文档片段"),
                                                "content": r.get("content", "")[:200] + "...",
                                                "source": "上传文档",
                                                "similarity": r.get("similarity", 0),
                                                "category": "document",
                                            }
                                            for r in doc_results
                                        ]
                                    }, ensure_ascii=False)
                                }
                            else:
                                logger.debug(f"[Chat SSE] 文档RAG无匹配结果，task_id={task_id}")
                        except asyncio.TimeoutError:
                            logger.warning(f"[Chat SSE] 文档RAG检索超时（5秒），跳过")
                        except Exception as e:
                            logger.warning(f"[Chat SSE] 文档RAG检索异常: {e}")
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
                        from app.models import Statement, MetricsResult
                        
                        # 检查任务是否已完成处理
                        statements = db.query(Statement).filter(
                            Statement.task_id == task_id
                        ).all()
                        
                        if not statements:
                            # 任务未处理，触发完整分析管道
                            logger.info(f"[Chat SSE] 扣子模式检测到任务 {task_id} 未处理，触发分析管道...")
                            try:
                                from app.services.analysis_service import AnalysisService
                                import os as _os
                                service = AnalysisService(db=db)
                                task_files = db.query(UploadFile).filter(
                                    UploadFile.task_id == task_id,
                                    UploadFile.is_deleted == False
                                ).all()
                                if task_files:
                                    excel_files = [f for f in task_files if f.file_type in ("xlsx", "xls")]
                                    target_file = excel_files[0] if excel_files else task_files[0]
                                    if _os.path.exists(target_file.file_path):
                                        result = await asyncio.to_thread(
                                            service.start_analysis,
                                            task_id=task_id,
                                            file_path=target_file.file_path,
                                        )
                                        if result.get("success"):
                                            logger.info(f"[Chat SSE] 扣子模式自动分析完成，task_id={task_id}")
                                        else:
                                            logger.warning(f"[Chat SSE] 扣子模式自动分析失败: {result.get('error_message')}")
                                    else:
                                        logger.warning(f"[Chat SSE] 文件不存在: {target_file.file_path}")
                                else:
                                    logger.warning(f"[Chat SSE] 任务 {task_id} 没有关联文件")
                            except Exception as e:
                                logger.error(f"[Chat SSE] 扣子模式自动分析异常: {e}", exc_info=True)
                            
                            # 确保分析结果可见
                            db.commit()
                            # 重新查询
                            statements = db.query(Statement).filter(
                                Statement.task_id == task_id
                            ).all()
                        
                        # 构建简洁的上下文摘要
                        data_context = f"\n\n【当前任务：{task_id}】\n"
                        
                        if statements:
                            data_context += f"已解析 {len(statements)} 张报表：\n"
                            for stmt in statements:
                                data_context += f"  - {stmt.statement_name} ({stmt.statement_type}), {stmt.total_items} 个科目\n"
                        
                        key_metrics = db.query(MetricsResult).filter(
                            MetricsResult.task_id == task_id,
                            MetricsResult.is_key_metric == True
                        ).limit(15).all()
                        if key_metrics:
                            data_context += "\n关键指标：\n"
                            for m in key_metrics:
                                data_context += f"  - {m.metric_name}: {m.display_value or m.metric_value} (评价: {m.evaluation_level})\n"
                        
                        data_context += "\n你可以使用 MCP 工具（如 get_financial_metrics、calculate_metrics、check_articulation）获取更详细的数据。"

                        # 构建最终用户输入（文档上下文 + 任务上下文）
                        coze_user_input_parts = []
                        if doc_context:
                            coze_user_input_parts.append(doc_context)
                        coze_user_input_parts.append(f"【系统提示】{data_context}")
                        coze_user_input_parts.append(f"【用户问题】\n{request.content}")
                        coze_user_input = "\n\n".join(coze_user_input_parts)
                        logger.info(f"[Chat SSE] 扣子模式已注入任务上下文，task_id={task_id}, 报表数={len(statements)}, 指标数={len(key_metrics)}")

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
                            content = _clean_assistant_text(data.get("content", ""))
                            full_response += content
                            if use_delta_mode and content:
                                # Delta模式：逐字输出
                                async for delta_event in _yield_delta_content(content):
                                    yield delta_event
                            else:
                                # 标准模式：增量输出
                                yield {
                                    "event": "message",
                                    "data": json.dumps({
                                        "role": "assistant",
                                        "content": content,
                                        "done": False,
                                        "mode": "standard"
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
                                    "mode": "delta" if use_delta_mode else "standard",
                                    "content": full_response,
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
                    fallback_notice = "> ⚙️ 扣子智能体暂未配置，已自动切换到本地 TRAE 智能体为您服务。\n\n"
                    if use_delta_mode:
                        async for delta_event in _yield_delta_content(fallback_notice):
                            yield delta_event
                    else:
                        yield {
                            "event": "message",
                            "data": json.dumps({
                                "role": "assistant",
                                "content": fallback_notice,
                                "done": False,
                                "mode": "standard"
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


@router.get("/quick-questions")
async def get_quick_questions(
    task_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取智能推荐的快捷问题"""
    
    # 默认通用问题
    default_questions = [
        {"id": "q1", "text": "支持哪些格式的报表？", "category": "使用指南"},
        {"id": "q2", "text": "怎么使用审报通？", "category": "使用指南"},
        {"id": "q3", "text": "什么是勾稽校验？", "category": "功能说明"},
        {"id": "q4", "text": "可以分析哪些财务指标？", "category": "功能说明"},
        {"id": "q5", "text": "如何查看数据来源？", "category": "使用指南"},
        {"id": "q6", "text": "报告可以导出吗？", "category": "功能说明"},
    ]
    
    # 如果有关联任务，生成任务相关的推荐问题
    if task_id:
        from app.models import Statement, MetricsResult, ConflictItem
        
        statements = db.query(Statement).filter(
            Statement.task_id == task_id,
            Statement.is_deleted == False
        ).all()
        
        metrics = db.query(MetricsResult).filter(
            MetricsResult.task_id == task_id,
            MetricsResult.is_deleted == False,
            MetricsResult.is_key_metric == True
        ).limit(5).all()
        
        conflicts = db.query(ConflictItem).filter(
            ConflictItem.task_id == task_id,
            ConflictItem.is_deleted == False,
            ConflictItem.is_resolved == False
        ).all()
        
        task_questions = []
        
        if statements:
            task_questions.append({
                "id": f"tq1",
                "text": "分析一下这份报表的财务状况",
                "category": "报表分析"
            })
            task_questions.append({
                "id": "tq2",
                "text": "这份报表有什么风险点？",
                "category": "风险分析"
            })
        
        if metrics:
            metric_names = [m.metric_name for m in metrics[:3]]
            task_questions.append({
                "id": "tq3",
                "text": f"解释一下{'、'.join(metric_names)}这些指标的含义",
                "category": "指标解释"
            })
        
        if conflicts:
            high_risk_count = sum(1 for c in conflicts if c.severity_level == "high")
            if high_risk_count > 0:
                task_questions.append({
                    "id": "tq4",
                    "text": f"发现了{high_risk_count}个高风险冲突，详细说明一下",
                    "category": "冲突检测"
                })
            task_questions.append({
                "id": "tq5",
                "text": "帮我生成一份完整的审计报告",
                "category": "报告生成"
            })
        
        # 合并任务相关问题 + 默认问题，最多返回8个
        all_questions = task_questions + default_questions
        questions = all_questions[:8]
        
        return success_response({
            "questions": questions,
            "has_task_context": True,
            "task_id": task_id
        })
    
    return success_response({
        "questions": default_questions,
        "has_task_context": False,
        "task_id": None
    })


@router.post("/conversations/{conversation_id}/analyze-clarification")
async def analyze_clarification_needed(
    conversation_id: int,
    content: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    分析用户输入是否需要澄清/追问
    
    在用户输入消息前预先分析，如果信息不足则主动追问。
    """
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).first()
    
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    try:
        agent_engine = get_agent_engine()
        result = await agent_engine.analyze_dialogue_repair(
            user_input=content,
            conversation_id=str(conversation_id),
            user_id=current_user.id,
            db=db
        )
        
        return success_response(result)
    except Exception as e:
        logger.error(f"[Chat] 分析澄清需求失败: {e}", exc_info=True)
        return success_response({
            "needs_repair": False,
            "repair_type": "none",
            "clarification_question": "",
            "intent_result": {"intent": "unknown", "confidence": 0.0}
        })


@router.get("/profile")
async def get_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户画像信息"""
    from app.services.memory_service import get_memory_service
    from app.models import UserProfile
    
    memory_service = get_memory_service()
    profile = memory_service.get_or_create_profile(db, current_user.id)
    
    profile_dict = {
        "user_id": profile.user_id,
        "industry": profile.industry,
        "role": profile.role,
        "company_size": profile.company_size,
        "communication_style": profile.communication_style,
        "detail_level": profile.detail_level,
        "analysis_preferences": json.loads(profile.analysis_preferences) if profile.analysis_preferences else {},
        "frequently_used_metrics": json.loads(profile.frequently_used_metrics) if profile.frequently_used_metrics else [],
        "stats": {
            "total_conversations": profile.total_conversations,
            "total_reports_generated": profile.total_reports_generated,
            "total_tools_called": profile.total_tools_called,
        },
        "last_active_at": profile.last_active_at,
        "preferences_updated_at": profile.preferences_updated_at,
        "created_at": profile.created_at.isoformat() if profile.created_at else "",
        "updated_at": profile.updated_at.isoformat() if profile.updated_at else ""
    }
    
    return success_response(profile_dict)


@router.put("/profile")
async def update_user_profile(
    industry: str | None = None,
    role: str | None = None,
    company_size: str | None = None,
    communication_style: str | None = None,
    detail_level: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新用户画像偏好"""
    from app.services.memory_service import get_memory_service
    
    memory_service = get_memory_service()
    
    update_data = {}
    if industry is not None:
        update_data["industry"] = industry
    if role is not None:
        update_data["role"] = role
    if company_size is not None:
        update_data["company_size"] = company_size
    if communication_style is not None:
        update_data["communication_style"] = communication_style
    if detail_level is not None:
        update_data["detail_level"] = detail_level
    
    if not update_data:
        raise HTTPException(status_code=400, detail="没有提供需要更新的字段")
    
    profile = memory_service.update_profile_preferences(db, current_user.id, **update_data)
    
    return success_response({
        "message": "用户画像已更新",
        "user_id": profile.user_id
    })


@router.get("/memories")
async def list_user_memories(
    memory_type: str | None = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户记忆列表"""
    from app.services.memory_service import get_memory_service
    
    memory_service = get_memory_service()
    memories, total = memory_service.get_all_memories(
        db, current_user.id,
        memory_type=memory_type,
        page=page,
        page_size=page_size
    )
    
    return success_response({
        "items": memories,
        "total": total,
        "page": page,
        "page_size": page_size
    })


@router.post("/memories")
async def add_user_memory(
    memory_type: str,
    title: str,
    content: str,
    importance: float = 0.5,
    tags: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """手动添加用户记忆"""
    from app.services.memory_service import get_memory_service
    
    valid_types = ["preference", "fact", "insight", "interaction"]
    if memory_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"记忆类型必须是: {', '.join(valid_types)}")
    
    if not title.strip():
        raise HTTPException(status_code=400, detail="标题不能为空")
    if not content.strip():
        raise HTTPException(status_code=400, detail="内容不能为空")
    
    tag_list = tags.split(",") if tags else None
    
    memory_service = get_memory_service()
    memory = memory_service.add_memory(
        db, current_user.id,
        memory_type=memory_type,
        title=title.strip(),
        content=content.strip(),
        importance=min(max(importance, 0.0), 1.0),
        tags=tag_list
    )
    
    return success_response({
        "id": memory.id,
        "message": "记忆添加成功"
    })


@router.delete("/memories/{memory_id}")
async def delete_user_memory(
    memory_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除用户记忆"""
    from app.services.memory_service import get_memory_service
    
    memory_service = get_memory_service()
    success = memory_service.delete_memory(db, memory_id, current_user.id)
    
    if not success:
        raise HTTPException(status_code=404, detail="记忆不存在")
    
    return success_response({"message": "记忆已删除"})


@router.get("/memories/search")
async def search_user_memories(
    q: str,
    top_k: int = 5,
    memory_type: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """搜索用户记忆"""
    from app.services.memory_service import get_memory_service
    
    if not q.strip():
        return success_response([])
    
    memory_service = get_memory_service()
    
    memory_types = [memory_type] if memory_type else None
    memories = memory_service.search_memories(
        db, current_user.id, q,
        top_k=top_k,
        memory_types=memory_types
    )
    
    return success_response(memories)


@router.get("/conversations/{conversation_id}/summary")
async def get_conversation_summary(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取会话摘要"""
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
        Conversation.is_deleted == False
    ).first()
    
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    from app.models import UserConversationSummary
    
    summary = db.query(UserConversationSummary).filter(
        UserConversationSummary.conversation_id == conversation_id,
        UserConversationSummary.user_id == current_user.id,
        UserConversationSummary.is_deleted == False
    ).first()
    
    if summary:
        return success_response({
            "id": summary.id,
            "conversation_id": summary.conversation_id,
            "summary": summary.summary,
            "key_topics": json.loads(summary.key_topics) if summary.key_topics else [],
            "key_findings": json.loads(summary.key_findings) if summary.key_findings else [],
            "user_intent": summary.user_intent,
            "message_count": summary.message_count,
            "duration_seconds": summary.duration_seconds,
            "created_at": summary.created_at.isoformat() if summary.created_at else "",
            "updated_at": summary.updated_at.isoformat() if summary.updated_at else ""
        })
    else:
        from app.services.memory_service import get_memory_service
        memory_service = get_memory_service()
        result = await memory_service.generate_conversation_summary(
            db, conversation_id, current_user.id
        )
        return success_response(result or {})


@router.get("/conversation-summaries")
async def list_conversation_summaries(
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户的会话摘要列表"""
    from app.services.memory_service import get_memory_service
    
    memory_service = get_memory_service()
    summaries = memory_service.get_conversation_summaries(
        db, current_user.id, limit=limit
    )
    
    return success_response(summaries)
