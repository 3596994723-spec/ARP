"""
审报通 Agent 引擎

核心对话引擎，负责：
1. 管理对话上下文（LRU缓存+数据库持久化，并发安全）
2. 调用 LLM 生成回复（带重试和超时）
3. 调度 MCP 工具（带熔断和降级）
4. SSE 流式输出
5. httpx连接池复用
"""

import json
import asyncio
import logging
import re
from typing import AsyncGenerator, Dict, Any, List, Optional, TYPE_CHECKING
from collections import OrderedDict
from datetime import datetime

import httpx

from app.config import settings
from app.agents.prompts import get_system_prompt
from app.agents.citation_manager import CitationManager
from app.services.mcp_client import call_mcp_tool, get_mcp_client_async, cleanup_mcp_client, CircuitBreakerOpenError
from app.services.rag_service import get_knowledge_base_async

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import ChatMessage

logger = logging.getLogger(__name__)

# 最大工具调用次数（防止无限循环）
MAX_TOOL_CALLS = 5

# 对话历史最大消息数
MAX_HISTORY_MESSAGES = 20

# LRU 缓存最大会话数
MAX_CACHED_CONVERSATIONS = 100

# P1-5：最终回复中的内部思维/工具规划标记剥离（兜底，不依赖路由层）
# 模型可能未正确闭合 <thinking>、或输出 <lying>/<reasoning> 等非标准标记、或裸 ** 占位
_LEAK_BLOCK_RE = re.compile(r"<thinking>.*?</thinking>", re.S)
_LEAK_TAG_RE = re.compile(r"</?\s*(?:thinking|lying|assistant|user|system|reasoning)\s*/?>", re.I)
# P1-5：裸 thinking/思维 泄漏（无 <thinking> 标签的直接内文规划）剥离到"正式回答"分界
_BARE_THINK_E_RE = re.compile(
    r"(?i)(?:^|[^A-Za-z<0-9])\d{0,2}\s*(?:thinking|内部思考|内部规划|思维过程|思考过程|reasoning)\s*[:：]?\s*\d{0,2}"
)
_ANSWER_DIVIDER_E_RE = re.compile(
    r"[\-—>\s]*(?:正式回答|正式回复|最终回答|最终答案|我的回答|回答)[：:]"
)
_HARD_DIVIDER_E_RE = re.compile(r"(?:正式回答|正式回复|最终回答|最终答案|以下是正式回答|以下是我的回答)[：:]")
_PLAN_SIGNAL_E_RE = re.compile(
    r"(?:需要调用|调用{0,8}工具|calculate_metrics|check_articulation|generate_report|"
    r"get_financial_metrics|get_conflict_list|get_report_preview|parse_statement|get_task_progress|"
    r"calls-|(?:计算|分析)[\u4e00-\u9fff]{0,10}(?:指标|数据|情况))"
)
# P1-5 形态三 · 工具回放泄漏（模型真调工具却把轨迹/result回放/思考过程写进正文）
_TOOL_TRACE_E_RE = re.compile(
    r"\d{0,3}[\s_]\s*calls\s*(?:=|：)?\s*[A-Za-z_]{3,40}\s*\([^)]{0,120}\)|"
    r"`{1,8}\s*\w*?(?:calculate_metrics|check_articulation|generate_report|get_financial_metrics|"
    r"get_conflict_list|get_report_preview|parse_statement|get_task_progress)\s*\([^)]{0,120}\)`{1,8}|"
    r"(?<=[\s(（，,：:；])(?:calculate_metrics|check_articulation|generate_report|get_financial_metrics|"
    r"get_conflict_list|get_report_preview|parse_statement|get_task_progress)\s*\([^)]{0,120}\)",
    re.I,
)
_REPLAY_EVIDENCE_E_RE = re.compile(r"(?:calls\s*[A-Za-z_]*\(|[A-Za-z_]{2,40}_result[\s：:]|思考过程|内部思考|计算过程|观察[:：])", re.I)
_ANALYZE_HEADER_E_RE = re.compile(r"(?m)^[ \t]*(?:根据计算|通过以上|综合以上|综上|基于以上|由以上|以上(?:分析|可知)?|分析结论|结论|最终(?:分析|结论|结果)?|因此|所以|可以看到|可以看出|总体)[^:：\n]{0,8}[:：]?")


def _sanitize_engine_content(text: str) -> str:
    """剥离最终回复中残留的内部思维/工具规划标记。仅在保存与回传前执行，不改变流式分片。"""
    if not text:
        return text
    text = _LEAK_BLOCK_RE.sub("", text)
    text = _LEAK_TAG_RE.sub("", text)
    tm = _BARE_THINK_E_RE.search(text)
    if tm and text.lower().count("thinking") + text.lower().count("reasoning") <= 2:
        div = _ANSWER_DIVIDER_E_RE.search(text, tm.start())
        if div:
            text = text[div.end():]
        else:
            text = text[:tm.start()].rstrip("：:，, \n-")
    elif _PLAN_SIGNAL_E_RE.search(text[:240]):
        hd = _HARD_DIVIDER_E_RE.search(text, text.find("正式") if "正式" in text else 0)
        if hd:
            text = text[hd.end():]
    # 工具回放：只保留最后一个"分析正文头"之后的内容
    text = _TOOL_TRACE_E_RE.sub("", text)
    if _REPLAY_EVIDENCE_E_RE.search(text):
        headings = list(_ANALYZE_HEADER_E_RE.finditer(text))
        if headings:
            text = text[headings[-1].start():]
        else:
            lines = [ln for ln in text.splitlines()
                     if re.search(r"[\u4e00-\u9fff]{2,}[:：][\-\d.]+%?", ln)]
            text = "\n".join(lines) if lines else ""
    return re.sub(r"\n{3,}", "\n\n", text).strip()


class AgentEngine:
    """
    Agent 核心引擎
    
    处理用户消息，调用 LLM 和工具，生成流式回复。
    采用 LRU 内存缓存 + 数据库持久化架构。
    可靠性增强：
    - 缓存并发安全（asyncio.Lock正确使用）
    - LLM调用自动重试
    - 工具调用失败降级（不中断对话，错误信息返回给LLM）
    - 全局httpx连接池复用
    - 工具熔断保护
    """

    def __init__(self):
        # LRU 缓存：最近访问的会话在末尾，OrderedDict 实现
        self._conversations: OrderedDict[str, List[Dict[str, Any]]] = OrderedDict()
        # 缓存锁，防止并发问题（正确使用async with）
        self._cache_lock = asyncio.Lock()
        # 工具 schema 缓存
        self._tools_schema_cache: Optional[List[Dict[str, Any]]] = None
        self._tools_cache_time: float = 0
        self._tools_cache_ttl: float = 300  # 工具列表缓存 5 分钟
        self._tools_cache_lock = asyncio.Lock()
        # 当前模型模式（可运行时切换）
        self._model_mode: str = settings.LLM_MODEL_MODE
        # 提示词版本（None 表示自动选择）
        self._prompt_version: Optional[str] = None
        # httpx 客户端连接池
        self._http_client: Optional[httpx.AsyncClient] = None
        self._http_client_lock = asyncio.Lock()

    async def _get_http_client(self) -> httpx.AsyncClient:
        """获取或创建httpx客户端（连接池复用）"""
        if self._http_client is None or self._http_client.is_closed:
            async with self._http_client_lock:
                if self._http_client is None or self._http_client.is_closed:
                    self._http_client = httpx.AsyncClient(
                        timeout=settings.LLM_TIMEOUT,
                        limits=httpx.Limits(
                            max_connections=50,
                            max_keepalive_connections=10,
                            keepalive_expiry=30
                        )
                    )
        return self._http_client

    async def close(self):
        """关闭引擎，释放资源"""
        logger.info("[AgentEngine] 关闭Agent引擎")
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
        await cleanup_mcp_client()

    def switch_model(self, mode: str) -> dict:
        """
        切换模型模式
        
        Args:
            mode: 模型模式 - primary / v32 / dev
        
        Returns:
            切换后的模型配置
        """
        self._model_mode = mode.lower()
        return self.get_model_config()

    def get_model_config(self) -> dict:
        """
        获取当前模型配置
        
        Returns:
            包含 model, name, temperature, max_tokens 的字典
        """
        mode = self._model_mode
        
        if mode == "primary":
            return {
                "model": settings.LLM_MODEL_PRIMARY,
                "name": settings.LLM_MODEL_PRIMARY_NAME,
                "temperature": settings.LLM_MODEL_PRIMARY_TEMPERATURE,
                "max_tokens": settings.LLM_MODEL_PRIMARY_MAX_TOKENS,
            }
        elif mode == "v32":
            return {
                "model": settings.LLM_MODEL_V32,
                "name": settings.LLM_MODEL_V32_NAME,
                "temperature": settings.LLM_MODEL_V32_TEMPERATURE,
                "max_tokens": settings.LLM_MODEL_V32_MAX_TOKENS,
            }
        else:  # dev
            return {
                "model": settings.LLM_MODEL_DEV,
                "name": settings.LLM_MODEL_DEV_NAME,
                "temperature": settings.LLM_MODEL_DEV_TEMPERATURE,
                "max_tokens": settings.LLM_MODEL_DEV_MAX_TOKENS,
            }

    def _get_default_prompt_version(self) -> str:
        """
        根据当前模型模式自动选择默认的提示词版本
        
        Returns:
            提示词版本标识 - full / compact / tool_only / teaching
        """
        # 如果手动指定了版本，优先使用
        if self._prompt_version:
            return self._prompt_version

        # 根据配置文件选择
        if hasattr(settings, 'PROMPT_VERSION') and settings.PROMPT_VERSION:
            return settings.PROMPT_VERSION

        # 根据模型模式自动选择
        mode = self._model_mode.lower()
        if mode in ("primary", "v32"):
            # 主力/高端模型用完整版
            return "full"
        else:
            # 开发/小模型用精简版，节省token
            return "compact"

    def set_prompt_version(self, version: Optional[str] = None):
        """
        手动设置提示词版本
        
        Args:
            version: 版本标识 - full / compact / tool_only / teaching
                    None 表示恢复自动选择
        """
        self._prompt_version = version

    def get_prompt_version(self) -> str:
        """获取当前使用的提示词版本"""
        return self._get_default_prompt_version()

    async def _load_conversation_from_db(self, conversation_id: str, db: "Session") -> List[Dict[str, Any]]:
        """
        从数据库加载会话历史到缓存（并发安全）
        
        Args:
            conversation_id: 会话ID（字符串格式）
            db: 数据库会话
            
        Returns:
            完整的消息历史列表（包含system prompt）
        """
        from app.models import ChatMessage
        import time
        
        start_time = time.time()
        
        async with self._cache_lock:
            # 双重检查：缓存中已有则直接返回
            if conversation_id in self._conversations:
                self._conversations.move_to_end(conversation_id)
                return self._conversations[conversation_id]
            
            prompt_version = self._get_default_prompt_version()
            history = [{"role": "system", "content": get_system_prompt(prompt_version)}]
            
            # 查询数据库消息
            db_messages = (
                db.query(ChatMessage)
                .filter(
                    ChatMessage.conversation_id == int(conversation_id),
                    ChatMessage.is_deleted == False
                )
                .order_by(ChatMessage.created_at.asc())
                .all()
            )
            
            for msg in db_messages:
                msg_dict = {"role": msg.role, "content": msg.content or ""}
                
                # 解析元数据（工具调用信息）
                if msg.msg_metadata:
                    try:
                        meta = json.loads(msg.msg_metadata)
                        if "tool_calls" in meta and msg.role == "assistant":
                            msg_dict["tool_calls"] = meta["tool_calls"]
                        if "tool_call_id" in meta and msg.role == "tool":
                            msg_dict["tool_call_id"] = meta["tool_call_id"]
                            msg_dict["name"] = meta.get("tool_name", "")
                    except (json.JSONDecodeError, TypeError):
                        pass
                
                history.append(msg_dict)
            
            # 限制历史消息数量
            if len(history) > MAX_HISTORY_MESSAGES + 1:
                system_msg = history[0]
                recent_messages = history[-(MAX_HISTORY_MESSAGES):]
                
                # 确保截断后消息格式完整：如果第一条是tool role，说明被截断了对应的assistant消息
                # 需要跳过这个不完整的tool消息
                while recent_messages and recent_messages[0]["role"] == "tool":
                    recent_messages = recent_messages[1:]
                
                # 同样检查：如果最后一条是assistant with tool_calls但没有对应的tool消息
                # 也需要移除（因为可能还没完成工具调用）
                while recent_messages and recent_messages[-1]["role"] == "assistant" and "tool_calls" in recent_messages[-1]:
                    recent_messages = recent_messages[:-1]
                
                history = [system_msg] + recent_messages
            
            self._conversations[conversation_id] = history
            
            # LRU 淘汰：超出最大缓存数时移除最久未使用的
            while len(self._conversations) > MAX_CACHED_CONVERSATIONS:
                removed_id, _ = self._conversations.popitem(last=False)
                logger.debug(f"[AgentEngine] LRU 淘汰会话: {removed_id}")
            
            logger.debug(f"[AgentEngine] 从数据库加载会话 {conversation_id}，共 {len(history)-1} 条消息，耗时 {(time.time()-start_time)*1000:.1f}ms")
            return history

    async def _get_messages_from_cache(self, conversation_id: str) -> List[Dict[str, Any]]:
        """仅从缓存获取消息（不访问数据库，初始化空会话），并发安全"""
        async with self._cache_lock:
            if conversation_id not in self._conversations:
                prompt_version = self._get_default_prompt_version()
                self._conversations[conversation_id] = [
                    {"role": "system", "content": get_system_prompt(prompt_version)}
                ]
            else:
                self._conversations.move_to_end(conversation_id)
            return self._conversations[conversation_id]

    async def _add_message_to_cache(self, conversation_id: str, role: str, content: str, **kwargs):
        """添加消息到缓存（并发安全，仅内存）"""
        async with self._cache_lock:
            if conversation_id not in self._conversations:
                prompt_version = self._get_default_prompt_version()
                self._conversations[conversation_id] = [
                    {"role": "system", "content": get_system_prompt(prompt_version)}
                ]
            
            messages = self._conversations[conversation_id]
            message: Dict[str, Any] = {"role": role, "content": content}
            
            # 提取需要持久化的元数据
            persist_meta = {}
            if role == "assistant" and "tool_calls" in kwargs:
                message["tool_calls"] = kwargs["tool_calls"]
                persist_meta["tool_calls"] = kwargs["tool_calls"]
            if role == "tool" and "tool_call_id" in kwargs:
                message["tool_call_id"] = kwargs["tool_call_id"]
                message["name"] = kwargs.get("name", "")
                persist_meta["tool_call_id"] = kwargs["tool_call_id"]
                persist_meta["tool_name"] = kwargs.get("name", "")
            
            # 保存元数据用于后续持久化
            if persist_meta:
                message["_persist_meta"] = persist_meta
            
            # 添加其他kwargs
            for k, v in kwargs.items():
                if k not in ("tool_calls", "tool_call_id", "name"):
                    message[k] = v
            
            messages.append(message)

            # 限制历史消息数量（保留 system + 最近 N 条）
            if len(messages) > MAX_HISTORY_MESSAGES + 1:
                system_msg = messages[0]
                recent_messages = messages[-(MAX_HISTORY_MESSAGES):]
                
                # 确保截断后消息格式完整
                while recent_messages and recent_messages[0]["role"] == "tool":
                    recent_messages = recent_messages[1:]
                while recent_messages and recent_messages[-1]["role"] == "assistant" and "tool_calls" in recent_messages[-1]:
                    recent_messages = recent_messages[:-1]
                
                self._conversations[conversation_id] = [system_msg] + recent_messages

    async def invalidate_cache(self, conversation_id: Optional[str] = None):
        """
        失效缓存（并发安全）
        
        Args:
            conversation_id: 指定会话ID，None 表示清空所有缓存
        """
        async with self._cache_lock:
            if conversation_id:
                if conversation_id in self._conversations:
                    del self._conversations[conversation_id]
            else:
                self._conversations.clear()
                self._tools_schema_cache = None

    async def _get_tools_schema(self, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """
        获取工具定义 schema（供 LLM function calling 使用）
        带缓存机制，默认5分钟刷新一次，并发安全
        """
        import time
        
        async with self._tools_cache_lock:
            # 检查缓存
            now = time.time()
            if (not force_refresh 
                and self._tools_schema_cache is not None 
                and now - self._tools_cache_time < self._tools_cache_ttl):
                return self._tools_schema_cache
            
            try:
                if settings.MCP_DISABLED:
                    logger.info("[AgentEngine] MCP已禁用，使用无工具模式")
                    return []
                client = await get_mcp_client_async()
                tools = await client.list_tools()

                # 转换为 OpenAI function calling 格式
                function_tools = []
                for tool in tools:
                    function_tools.append({
                        "type": "function",
                        "function": {
                            "name": tool.get("name", ""),
                            "description": tool.get("description", ""),
                            "parameters": tool.get("inputSchema", {
                                "type": "object",
                                "properties": {}
                            })
                        }
                    })

                self._tools_schema_cache = function_tools
                self._tools_cache_time = now
                logger.debug(f"[AgentEngine] 刷新工具schema缓存，共 {len(function_tools)} 个工具")
                return function_tools
            except Exception as e:
                logger.warning(f"[AgentEngine] 获取工具列表失败: {e}")
                # 如果有缓存，失败时返回缓存
                if self._tools_schema_cache is not None:
                    logger.info("[AgentEngine] 使用缓存的工具schema")
                    return self._tools_schema_cache
                return []

    async def chat_stream(
        self,
        conversation_id: str,
        user_input: str,
        user_id: Optional[int] = None,
        db: Optional["Session"] = None,
        task_id: Optional[int] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式对话
        
        Args:
            conversation_id: 会话ID
            user_input: 用户输入
            user_id: 用户ID（可选）
            db: 数据库会话（可选，提供则自动从数据库加载历史）
        
        Yields:
            SSE 事件流字符串
        """
        request_id = f"chat_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(asyncio.current_task())}"
        logger.info(f"[{request_id}] 开始处理用户消息，conversation_id={conversation_id}, 输入长度={len(user_input)}")
        
        # 如果提供了db，先从数据库加载会话
        if db is not None:
            try:
                await self._load_conversation_from_db(conversation_id, db)
                # 如果没有显式传入 task_id，尝试从 conversation 表中读取
                if task_id is None:
                    from app.models import Conversation
                    conv = db.query(Conversation).filter(
                        Conversation.id == int(conversation_id),
                        Conversation.is_deleted == False
                    ).first()
                    if conv and conv.task_id:
                        task_id = conv.task_id
                        logger.info(f"[{request_id}] 从会话中读取到关联任务ID: {task_id}")
            except Exception as e:
                logger.error(f"[{request_id}] 从数据库加载会话失败: {e}")
                yield {
                    "type": "error",
                    "data": {"message": f"加载会话历史失败: {str(e)}"}
                }
                return

        # 添加用户消息到缓存
        await self._add_message_to_cache(conversation_id, "user", user_input)

        # 立即发送思考开始事件，给用户快速反馈
        yield {
            "type": "thinking",
            "data": {"content": "正在思考..."}
        }

        # ========== RAG 知识库检索（带5秒超时保护）==========
        rag_results = []
        rag_context = ""
        if settings.RAG_ENABLED:
            try:
                async def _do_rag_search():
                    try:
                        kb = await get_knowledge_base_async()
                        if kb.is_ready:
                            results = await kb.search(user_input, top_k=settings.RAG_TOP_K)
                            return kb, results
                        return kb, []
                    except Exception:
                        return None, []

                result = await asyncio.wait_for(_do_rag_search(), timeout=5.0)
                kb, rag_results = result
                if kb and rag_results:
                    rag_context = kb.format_context(rag_results)
                    logger.info(f"[{request_id}] RAG检索完成，命中 {len(rag_results)} 条知识")
                    yield {
                        "type": "rag_result",
                        "data": {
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
                        }
                    }
                else:
                    logger.debug(f"[{request_id}] RAG无匹配结果或索引未就绪，跳过")
            except asyncio.TimeoutError:
                logger.warning(f"[{request_id}] RAG检索超时（5秒），跳过知识库检索")
            except Exception as e:
                logger.warning(f"[{request_id}] RAG检索异常: {e}")
        # ====================================

        # 获取当前消息列表（从缓存）
        messages = (await self._get_messages_from_cache(conversation_id)).copy()

        # ========== 长期记忆 + 用户画像注入 ==========
        memory_context = ""
        if user_id and db is not None:
            try:
                from app.services.memory_service import get_memory_service
                memory_service = get_memory_service()
                
                profile = memory_service.get_or_create_profile(db, user_id)
                memories = memory_service.search_memories(
                    db, user_id, user_input, top_k=5, min_importance=0.3
                )
                
                memory_context = memory_service.build_memory_context(memories, profile)
                if memory_context:
                    logger.info(f"[{request_id}] 已注入用户记忆上下文，记忆数: {len(memories)}")
            except Exception as e:
                logger.warning(f"[{request_id}] 注入记忆上下文失败: {e}")

        # 如果有RAG上下文，注入到system prompt中
        if rag_context:
            # 找到system消息，在其后追加RAG上下文
            for i, msg in enumerate(messages):
                if msg.get("role") == "system":
                    original_system = msg["content"]
                    messages[i] = {
                        "role": "system",
                        "content": original_system + "\n\n" + rag_context
                    }
                    break

        # 如果有记忆上下文，注入到system prompt中
        if memory_context:
            for i, msg in enumerate(messages):
                if msg.get("role") == "system":
                    original_system = msg["content"]
                    messages[i] = {
                        "role": "system",
                        "content": original_system + "\n\n" + memory_context
                    }
                    break

        # 如果有关联的任务ID，注入到system prompt中
        if task_id and db is not None:
            # 查询关联文件，注入文件路径到 system prompt
            from app.models import UploadFile as UploadFileModel
            task_files = db.query(UploadFileModel).filter(
                UploadFileModel.task_id == task_id,
                UploadFileModel.is_deleted == False
            ).all()
            
            file_info = ""
            if task_files:
                file_list = []
                for f in task_files:
                    file_list.append(f"- {f.original_filename} (文件路径: {f.file_path}, 解析状态: {f.parse_status})")
                file_info = "\n\n【可用文件】\n" + "\n".join(file_list) + "\n"
                logger.info(f"[{request_id}] 已注入 {len(task_files)} 个文件路径，task_id={task_id}")
            
            task_context = (
                f"\n\n【当前任务上下文】\n"
                f"当前对话关联的任务ID：{task_id}\n"
                f"当用户询问财务数据、指标计算、勾稽校验、报表质量、生成报告、风险分析等问题时，"
                f"默认使用此 task_id 调用相关工具。\n"
                f"如果用户明确指定了其他任务ID，则以用户指定的为准。\n"
                f"注意：调用工具时必须传入正确的 task_id 参数。"
            )
            task_context += file_info
            
            for i, msg in enumerate(messages):
                if msg.get("role") == "system":
                    original_system = msg["content"]
                    messages[i] = {
                        "role": "system",
                        "content": original_system + task_context
                    }
                    break
            logger.info(f"[{request_id}] 已注入任务上下文，task_id={task_id}")

        tool_calls_count = 0
        full_assistant_content = ""
        tool_calls_info: List[Dict[str, Any]] = []
        citation_manager = CitationManager()

        while tool_calls_count < MAX_TOOL_CALLS:
            try:
                model_config = self.get_model_config()
                logger.info(f"[{request_id}] 开始调用LLM，模型: {model_config['name']}, 工具调用次数: {tool_calls_count}/{MAX_TOOL_CALLS}")

                request_body = {
                    "model": model_config["model"],
                    "messages": messages,
                    "stream": True,
                    "temperature": model_config["temperature"],
                    "max_tokens": model_config["max_tokens"],
                }

                tools_schema = []
                try:
                    tools_schema = await asyncio.wait_for(self._get_tools_schema(), timeout=8.0)
                    logger.debug(f"[{request_id}] 获取工具schema完成，共 {len(tools_schema)} 个工具")
                except asyncio.TimeoutError:
                    logger.warning(f"[{request_id}] 获取工具schema超时（8秒），使用无工具模式")
                    tools_schema = []
                except Exception as e:
                    logger.warning(f"[{request_id}] 获取工具schema失败: {e}，使用无工具模式")
                    tools_schema = []

                if tools_schema:
                    request_body["tools"] = tools_schema
                    request_body["tool_choice"] = "auto"

                client = await self._get_http_client()
                llm_error = None
                response_context = None
                
                for attempt in range(settings.LLM_MAX_RETRIES + 1):
                    try:
                        response_context = client.stream(
                            "POST",
                            f"{settings.LLM_BASE_URL}/chat/completions",
                            headers={
                                "Authorization": f"Bearer {settings.LLM_API_KEY}",
                                "Content-Type": "application/json"
                            },
                            json=request_body
                        )
                        response = await response_context.__aenter__()
                        
                        if response.status_code >= 500 or response.status_code == 429:
                            error_text = await response.aread()
                            await response_context.__aexit__(None, None, None)
                            response_context = None
                            if attempt < settings.LLM_MAX_RETRIES:
                                delay = 1.0 * (2 ** attempt)
                                if response.status_code == 429:
                                    retry_after = response.headers.get("Retry-After")
                                    if retry_after:
                                        delay = float(retry_after)
                                logger.warning(f"[{request_id}] LLM返回错误 (尝试 {attempt+1}), {delay}秒后重试: HTTP {response.status_code}")
                                await asyncio.sleep(delay)
                                continue
                            llm_error = f"LLM调用失败: HTTP {response.status_code}"
                            break
                        
                        if 400 <= response.status_code < 500:
                            error_text = await response.aread()
                            error_msg = error_text.decode("utf-8", errors="replace")[:500]
                            await response_context.__aexit__(None, None, None)
                            llm_error = f"LLM调用失败: {error_msg}"
                            response_context = None
                            break
                        
                        break
                        
                    except (httpx.TransportError, asyncio.TimeoutError) as e:
                        if response_context:
                            await response_context.__aexit__(type(e), e, e.__traceback__)
                            response_context = None
                        if attempt < settings.LLM_MAX_RETRIES:
                            delay = 1.0 * (2 ** attempt)
                            logger.warning(f"[{request_id}] LLM网络错误 (尝试 {attempt+1}), {delay}秒后重试: {e}")
                            await asyncio.sleep(delay)
                            continue
                        llm_error = f"LLM网络错误: {str(e)}"
                        break
                
                if llm_error:
                    logger.error(f"[{request_id}] {llm_error}")
                    yield {
                        "type": "error",
                        "data": {"message": llm_error}
                    }
                    return
                
                if not response_context:
                    yield {
                        "type": "error",
                        "data": {"message": "LLM调用失败: 未知错误"}
                    }
                    return

                try:
                    current_content = ""
                    current_thinking = ""
                    tool_call_arguments = ""
                    tool_call_name = ""
                    tool_call_id = ""
                    tool_start_emitted = False

                    in_thinking = False
                    thinking_buffer = ""
                    message_buffer = ""

                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data: "):
                            continue

                        data = line[6:]
                        if data == "[DONE]":
                            break

                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0].get("delta", {})

                            if "content" in delta and delta["content"]:
                                content_piece = delta["content"]

                                if in_thinking:
                                    thinking_buffer += content_piece
                                else:
                                    message_buffer += content_piece

                                while True:
                                    if in_thinking:
                                        end_idx = thinking_buffer.find("</thinking>")
                                        if end_idx != -1:
                                            thinking_before_end = thinking_buffer[:end_idx]
                                            if thinking_before_end:
                                                current_thinking += thinking_before_end
                                                yield {
                                                    "type": "thinking",
                                                    "data": {"content": thinking_before_end}
                                                }
                                            in_thinking = False
                                            message_buffer = thinking_buffer[end_idx + len("</thinking>"):]
                                            thinking_buffer = ""
                                        else:
                                            partial_end = ""
                                            for i in range(min(len(thinking_buffer), len("</thinking>") - 1), 0, -1):
                                                if "</thinking>".startswith(thinking_buffer[-i:]):
                                                    partial_end = thinking_buffer[-i:]
                                                    break
                                            if partial_end and len(partial_end) < len("</thinking>"):
                                                send_part = thinking_buffer[:-len(partial_end)]
                                                if send_part:
                                                    current_thinking += send_part
                                                    yield {
                                                        "type": "thinking",
                                                        "data": {"content": send_part}
                                                    }
                                                thinking_buffer = partial_end
                                            else:
                                                if thinking_buffer:
                                                    current_thinking += thinking_buffer
                                                    yield {
                                                        "type": "thinking",
                                                        "data": {"content": thinking_buffer}
                                                    }
                                                    thinking_buffer = ""
                                            break
                                    else:
                                        start_idx = message_buffer.find("<thinking>")
                                        if start_idx != -1:
                                            msg_before_start = message_buffer[:start_idx]
                                            if msg_before_start:
                                                current_content += msg_before_start
                                                yield {
                                                    "type": "message",
                                                    "data": {"content": msg_before_start}
                                                }
                                            in_thinking = True
                                            thinking_buffer = message_buffer[start_idx + len("<thinking>"):]
                                            message_buffer = ""
                                        else:
                                            partial_start = ""
                                            for i in range(min(len(message_buffer), len("<thinking>") - 1), 0, -1):
                                                if "<thinking>".startswith(message_buffer[-i:]):
                                                    partial_start = message_buffer[-i:]
                                                    break
                                            if partial_start and len(partial_start) < len("<thinking>"):
                                                send_part = message_buffer[:-len(partial_start)]
                                                if send_part:
                                                    current_content += send_part
                                                    yield {
                                                        "type": "message",
                                                        "data": {"content": send_part}
                                                    }
                                                message_buffer = partial_start
                                            else:
                                                if message_buffer:
                                                    current_content += message_buffer
                                                    yield {
                                                        "type": "message",
                                                        "data": {"content": message_buffer}
                                                    }
                                                    message_buffer = ""
                                            break

                            if "tool_calls" in delta and delta["tool_calls"]:
                                tool_call_delta = delta["tool_calls"][0]
                                if "id" in tool_call_delta and tool_call_delta["id"]:
                                    tool_call_id = tool_call_delta["id"]
                                if "function" in tool_call_delta:
                                    func = tool_call_delta["function"]
                                    if "name" in func and func["name"]:
                                        if not tool_start_emitted:
                                            tool_call_name = func["name"]
                                            yield {
                                                "type": "tool_start",
                                                "data": {"tool": tool_call_name}
                                            }
                                            tool_start_emitted = True
                                        elif not tool_call_name:
                                            tool_call_name = func["name"]
                                    if "arguments" in func:
                                        tool_call_arguments += func["arguments"]

                        except json.JSONDecodeError:
                            continue
                finally:
                    await response_context.__aexit__(None, None, None)

                # 流结束，flush残留的缓冲区
                if in_thinking and thinking_buffer:
                    current_thinking += thinking_buffer
                    yield {
                        "type": "thinking",
                        "data": {"content": thinking_buffer}
                    }
                elif not in_thinking and message_buffer:
                    current_content += message_buffer
                    yield {
                        "type": "message",
                        "data": {"content": message_buffer}
                    }

                full_assistant_content += current_content

                if tool_call_name:
                    tool_calls_count += 1
                    if not tool_call_id:
                        tool_call_id = f"call_{tool_calls_count}"

                    try:
                        tool_args = json.loads(tool_call_arguments) if tool_call_arguments else {}
                    except json.JSONDecodeError:
                        logger.warning(f"[{request_id}] 工具参数解析失败，使用空参数: {tool_call_arguments[:200]}")
                        tool_args = {}

                    try:
                        yield {
                            "type": "tool_running",
                            "data": {"tool": tool_call_name}
                        }

                        logger.debug(f"[{request_id}] 调用工具: {tool_call_name}, 参数: {json.dumps(tool_args, ensure_ascii=False)[:200]}")
                        tool_result = await call_mcp_tool(tool_call_name, tool_args)
                        tool_result_str = json.dumps(tool_result, ensure_ascii=False)

                        yield {
                            "type": "tool_end",
                            "data": {"tool": tool_call_name, "result": tool_result_str[:2000]}
                        }
                        
                        tool_calls_info.append({
                            "id": tool_call_id,
                            "name": tool_call_name,
                            "arguments": tool_args,
                            "status": "success"
                        })
                        logger.debug(f"[{request_id}] 工具 {tool_call_name} 调用成功")

                        # 将工具结果添加到引用管理器，用于可信度评估
                        try:
                            citation_manager.add_from_tool_result(
                                tool_call_name, tool_result, task_id
                            )
                        except Exception as e:
                            logger.warning(f"[{request_id}] 添加引用失败: {e}")

                    except CircuitBreakerOpenError as e:
                        logger.warning(f"[{request_id}] 工具熔断器打开: {e}")
                        error_msg = "工具服务暂时不可用，请稍后重试"
                        tool_result_str = json.dumps({"error": error_msg}, ensure_ascii=False)
                        yield {
                            "type": "tool_error",
                            "data": {"tool": tool_call_name, "error": error_msg}
                        }
                        tool_calls_info.append({
                            "id": tool_call_id,
                            "name": tool_call_name,
                            "arguments": tool_args,
                            "status": "circuit_open",
                            "error": error_msg
                        })
                    except Exception as e:
                        logger.error(f"[{request_id}] 工具 {tool_call_name} 调用失败: {e}", exc_info=True)
                        error_msg = str(e)[:300]
                        tool_result_str = json.dumps({"error": error_msg}, ensure_ascii=False)
                        yield {
                            "type": "tool_error",
                            "data": {"tool": tool_call_name, "error": error_msg}
                        }
                        tool_calls_info.append({
                            "id": tool_call_id,
                            "name": tool_call_name,
                            "arguments": tool_args,
                            "status": "failed",
                            "error": error_msg
                        })

                    tool_calls_for_msg = [
                        {
                            "id": tool_call_id,
                            "type": "function",
                            "function": {
                                "name": tool_call_name,
                                "arguments": tool_call_arguments
                            }
                        }
                    ]
                    
                    # 添加到本地messages列表用于下一轮LLM调用（即使失败也继续，让LLM知道失败）
                    messages.append({
                        "role": "assistant",
                        "content": current_content if current_content else None,
                        "tool_calls": tool_calls_for_msg
                    })
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": tool_result_str,
                        "name": tool_call_name
                    })
                    
                    # 添加到缓存（带元数据）
                    await self._add_message_to_cache(
                        conversation_id, "assistant",
                        _sanitize_engine_content(current_content) if current_content else "",
                        tool_calls=tool_calls_for_msg
                    )
                    await self._add_message_to_cache(
                        conversation_id, "tool",
                        tool_result_str,
                        tool_call_id=tool_call_id,
                        name=tool_call_name
                    )

                    continue

                # 没有工具调用，添加最终助手消息到缓存
                if current_content:
                    await self._add_message_to_cache(conversation_id, "assistant", _sanitize_engine_content(current_content))

                # 计算可信度和引用信息
                confidence_info = citation_manager.calculate_confidence()
                citations_list = citation_manager.to_list()

                # 检测未经验证的声明
                unverified = citation_manager.detect_unverified_claims(full_assistant_content)

                done_data = {
                    "message_id": datetime.now().isoformat(),
                    "tool_calls": tool_calls_info,
                    "citations": citations_list,
                    "confidence": confidence_info,
                    "unverified_claims": unverified,
                    "request_id": request_id
                }
                yield {
                    "type": "done",
                    "data": done_data
                }
                logger.info(f"[{request_id}] 对话处理完成，回复长度={len(current_content)}, 工具调用次数={tool_calls_count}, 引用数={len(citations_list)}, 可信度={confidence_info.get('level')}")
                
                # 异步触发记忆学习（不阻塞响应）
                if user_id and db is not None:
                    try:
                        conv_id_int = int(conversation_id) if conversation_id.isdigit() else None
                        if conv_id_int:
                            asyncio.create_task(self._learn_from_conversation_async(conv_id_int, user_id))
                    except Exception as e:
                        logger.warning(f"[{request_id}] 触发记忆学习失败: {e}")
                
                return

            except Exception as e:
                import traceback
                logger.error(f"[{request_id}] 对话异常: {e}\n{traceback.format_exc()}")
                yield {
                    "type": "error",
                    "data": {"message": f'对话处理异常: {str(e)}', "request_id": request_id}
                }
                return

        # 达到最大工具调用次数
        logger.warning(f"[{request_id}] 达到最大工具调用次数 {MAX_TOOL_CALLS}")
        confidence_info = citation_manager.calculate_confidence()
        citations_list = citation_manager.to_list()
        yield {
            "type": "done",
            "data": {
                "message": "已达到最大工具调用次数",
                "tool_calls": tool_calls_info,
                "citations": citations_list,
                "confidence": confidence_info,
                "request_id": request_id
            }
        }

    async def chat(
        self,
        conversation_id: str,
        user_input: str,
        user_id: Optional[int] = None,
        db: Optional["Session"] = None
    ) -> str:
        """
        非流式对话（便捷方法）
        
        Args:
            conversation_id: 会话ID
            user_input: 用户输入
            user_id: 用户ID
            db: 数据库会话（可选）
        
        Returns:
            助手回复文本
        """
        full_response = ""
        async for event in self.chat_stream(conversation_id, user_input, user_id, db):
            if isinstance(event, dict) and event.get("type") == "message":
                full_response += event.get("data", {}).get("content", "")

        return full_response

    async def clear_conversation(self, conversation_id: str):
        """清空会话缓存"""
        await self.invalidate_cache(conversation_id)

    async def get_conversation_history(self, conversation_id: str, db: Optional["Session"] = None) -> List[Dict[str, Any]]:
        """获取会话历史"""
        if db is not None:
            return await self._load_conversation_from_db(conversation_id, db)
        return await self._get_messages_from_cache(conversation_id)
    
    def get_cached_conversation_ids(self) -> List[str]:
        """获取当前缓存中的所有会话ID"""
        return list(self._conversations.keys())
    
    async def _learn_from_conversation_async(self, conversation_id: int, user_id: int):
        """
        异步从对话中学习，提取记忆和用户画像
        """
        try:
            from app.database import SessionLocal
            from app.services.memory_service import get_memory_service
            
            db = SessionLocal()
            try:
                memory_service = get_memory_service()
                await memory_service.learn_from_conversation(db, conversation_id, user_id)
            finally:
                db.close()
        except Exception as e:
            logger.error(f"[AgentEngine] 异步记忆学习失败: {e}", exc_info=True)
    
    async def analyze_dialogue_repair(self, user_input: str, conversation_id: str,
                                       user_id: Optional[int] = None,
                                       db: Optional["Session"] = None) -> Dict[str, Any]:
        """
        分析对话是否需要修复/澄清
        
        Args:
            user_input: 用户输入
            conversation_id: 会话ID
            user_id: 用户ID
            db: 数据库会话
            
        Returns:
            对话修复分析结果
        """
        try:
            from app.services.intent_service import get_dialogue_repair_service
            
            repair_service = get_dialogue_repair_service()
            
            context = None
            if db is not None:
                context = await self._load_conversation_from_db(conversation_id, db)
            
            has_task = False
            if db is not None and conversation_id.isdigit():
                from app.models import Conversation as ConversationModel
                conv = db.query(ConversationModel).filter(
                    ConversationModel.id == int(conversation_id)
                ).first()
                if conv and conv.task_id:
                    has_task = True
            
            result = repair_service.analyze_and_repair(user_input, context, has_task)
            return result
            
        except Exception as e:
            logger.error(f"[AgentEngine] 对话修复分析失败: {e}", exc_info=True)
            return {
                "needs_repair": False,
                "repair_type": "none",
                "clarification_question": "",
                "intent_result": {"intent": "unknown", "confidence": 0.0}
            }
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        import time
        return {
            "cached_count": len(self._conversations),
            "max_cached": MAX_CACHED_CONVERSATIONS,
            "tools_cached": self._tools_schema_cache is not None,
            "tools_cache_age_seconds": (
                time.time() - self._tools_cache_time 
                if self._tools_cache_time else 0
            ),
            "http_client_initialized": self._http_client is not None and not self._http_client.is_closed
        }


# 全局 Agent 引擎实例
_agent_engine: Optional[AgentEngine] = None
_agent_engine_lock = asyncio.Lock()


async def get_agent_engine_async() -> AgentEngine:
    """获取 Agent 引擎单例（异步版本）"""
    global _agent_engine
    
    if _agent_engine is None:
        async with _agent_engine_lock:
            if _agent_engine is None:
                _agent_engine = AgentEngine()
    
    return _agent_engine


def get_agent_engine() -> AgentEngine:
    """
    获取 Agent 引擎单例（同步版本，不保证初始化HTTP客户端）
    注意：首次使用前建议调用 get_agent_engine_async() 确保完整初始化
    """
    global _agent_engine
    if _agent_engine is None:
        # 同步创建（在异步上下文中实际会由get_agent_engine_async处理）
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 在事件循环中，直接创建，异步方法会处理初始化
                _agent_engine = AgentEngine()
            else:
                _agent_engine = loop.run_until_complete(get_agent_engine_async())
        except RuntimeError:
            _agent_engine = AgentEngine()
    return _agent_engine


async def cleanup_agent_engine():
    """清理Agent引擎资源（应用关闭时调用）"""
    global _agent_engine
    if _agent_engine is not None:
        await _agent_engine.close()
        _agent_engine = None
