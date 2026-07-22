"""
审报通 Agent 引擎

核心对话引擎，负责：
1. 管理对话上下文
2. 调用 LLM 生成回复
3. 调度 MCP 工具
4. SSE 流式输出
"""

import json
import asyncio
from typing import AsyncGenerator, Dict, Any, List, Optional, TYPE_CHECKING
from collections import OrderedDict
from datetime import datetime

from app.config import settings
from app.agents.prompts import get_system_prompt
from app.services.mcp_client import call_mcp_tool, get_mcp_client

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.models import ChatMessage

# 最大工具调用次数（防止无限循环）
MAX_TOOL_CALLS = 5

# 对话历史最大消息数
MAX_HISTORY_MESSAGES = 20

# LRU 缓存最大会话数
MAX_CACHED_CONVERSATIONS = 100


class AgentEngine:
    """
    Agent 核心引擎
    
    处理用户消息，调用 LLM 和工具，生成流式回复。
    采用 LRU 内存缓存 + 数据库持久化架构。
    """

    def __init__(self):
        # LRU 缓存：最近访问的会话在末尾，OrderedDict 实现
        self._conversations: OrderedDict[str, List[Dict[str, Any]]] = OrderedDict()
        # 缓存锁，防止并发问题
        self._cache_lock = asyncio.Lock()
        # 工具 schema 缓存
        self._tools_schema_cache: Optional[List[Dict[str, Any]]] = None
        self._tools_cache_time: float = 0
        self._tools_cache_ttl: float = 300  # 工具列表缓存 5 分钟
        # 当前模型模式（可运行时切换）
        self._model_mode: str = settings.LLM_MODEL_MODE
        # 提示词版本（None 表示自动选择）
        self._prompt_version: Optional[str] = None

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
        从数据库加载会话历史到缓存
        
        Args:
            conversation_id: 会话ID（字符串格式）
            db: 数据库会话
            
        Returns:
            完整的消息历史列表（包含system prompt）
        """
        from app.models import ChatMessage
        
        async with self._cache_lock:
            # 如果已在缓存中，移到末尾（LRU热点访问）
            if conversation_id in self._conversations:
                self._conversations.move_to_end(conversation_id)
                return self._conversations[conversation_id]
            
            try:
                conv_id_int = int(conversation_id)
                messages = db.query(ChatMessage).filter(
                    ChatMessage.conversation_id == conv_id_int
                ).order_by(ChatMessage.created_at.asc()).all()
            except (ValueError, Exception) as e:
                print(f"[AgentEngine] 加载会话 {conversation_id} 失败: {e}")
                messages = []
            
            # 根据模型模式自动选择提示词版本
            prompt_version = self._get_default_prompt_version()
            history = [{"role": "system", "content": get_system_prompt(prompt_version)}]
            
            for msg in messages:
                if msg.is_deleted:
                    continue
                    
                msg_dict: Dict[str, Any] = {"role": msg.role, "content": msg.content or ""}
                
                # 解析元数据（工具调用信息等）
                if msg.msg_metadata:
                    try:
                        meta = json.loads(msg.msg_metadata)
                        if msg.role == "assistant" and "tool_calls" in meta:
                            msg_dict["tool_calls"] = meta["tool_calls"]
                        if msg.role == "tool":
                            if "tool_call_id" in meta:
                                msg_dict["tool_call_id"] = meta["tool_call_id"]
                            if "tool_name" in meta:
                                msg_dict["name"] = meta["tool_name"]
                    except (json.JSONDecodeError, TypeError):
                        pass
                
                history.append(msg_dict)
            
            # 加入缓存
            self._conversations[conversation_id] = history
            
            # LRU 淘汰：超过最大缓存数时移除最久未使用的
            while len(self._conversations) > MAX_CACHED_CONVERSATIONS:
                removed_id, _ = self._conversations.popitem(last=False)
                print(f"[AgentEngine] LRU 淘汰会话: {removed_id}")
            
            return history

    def _get_messages_from_cache(self, conversation_id: str) -> List[Dict[str, Any]]:
        """仅从缓存获取消息（不访问数据库，初始化空会话）"""
        if conversation_id not in self._conversations:
            prompt_version = self._get_default_prompt_version()
            self._conversations[conversation_id] = [
                {"role": "system", "content": get_system_prompt(prompt_version)}
            ]
        else:
            self._conversations.move_to_end(conversation_id)
        return self._conversations[conversation_id]

    def _add_message_to_cache(self, conversation_id: str, role: str, content: str, **kwargs):
        """添加消息到缓存（仅内存，不直接持久化）"""
        messages = self._get_messages_from_cache(conversation_id)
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
            self._conversations[conversation_id] = [system_msg] + recent_messages

    def invalidate_cache(self, conversation_id: Optional[str] = None):
        """
        失效缓存
        
        Args:
            conversation_id: 指定会话ID，None 表示清空所有缓存
        """
        if conversation_id:
            if conversation_id in self._conversations:
                del self._conversations[conversation_id]
        else:
            self._conversations.clear()
            self._tools_schema_cache = None

    async def _get_tools_schema(self, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """
        获取工具定义 schema（供 LLM function calling 使用）
        带缓存机制，默认5分钟刷新一次
        
        Args:
            force_refresh: 是否强制刷新缓存
        """
        import time
        
        # 检查缓存
        now = time.time()
        if (not force_refresh 
            and self._tools_schema_cache is not None 
            and now - self._tools_cache_time < self._tools_cache_ttl):
            return self._tools_schema_cache
        
        try:
            client = get_mcp_client()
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
            return function_tools
        except Exception as e:
            print(f"获取工具列表失败: {e}")
            # 如果有缓存，失败时返回缓存
            if self._tools_schema_cache is not None:
                return self._tools_schema_cache
            return []

    async def chat_stream(
        self,
        conversation_id: str,
        user_input: str,
        user_id: Optional[int] = None,
        db: Optional["Session"] = None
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
        # 如果提供了db，先从数据库加载会话
        if db is not None:
            await self._load_conversation_from_db(conversation_id, db)

        # 添加用户消息到缓存
        self._add_message_to_cache(conversation_id, "user", user_input)

        # 获取当前消息列表（从缓存）
        messages = self._get_messages_from_cache(conversation_id).copy()

        tool_calls_count = 0
        full_assistant_content = ""
        tool_calls_info: List[Dict[str, Any]] = []

        while tool_calls_count < MAX_TOOL_CALLS:
            try:
                import httpx

                model_config = self.get_model_config()

                async with httpx.AsyncClient(timeout=120.0) as client:
                    request_body = {
                        "model": model_config["model"],
                        "messages": messages,
                        "stream": True,
                        "temperature": model_config["temperature"],
                        "max_tokens": model_config["max_tokens"],
                    }

                    tools_schema = await self._get_tools_schema()
                    if tools_schema:
                        request_body["tools"] = tools_schema
                        request_body["tool_choice"] = "auto"

                    async with client.stream(
                        "POST",
                        f"{settings.LLM_BASE_URL}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {settings.LLM_API_KEY}",
                            "Content-Type": "application/json"
                        },
                        json=request_body
                    ) as response:
                        if response.status_code != 200:
                            error_text = await response.aread()
                            yield f"event: error\ndata: {json.dumps({'message': f'LLM调用失败: {error_text}'}, ensure_ascii=False)}\n\n"
                            return

                        current_content = ""
                        tool_call_arguments = ""
                        tool_call_name = ""
                        tool_start_emitted = False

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
                                    current_content += content_piece
                                    yield f"event: message\ndata: {json.dumps({'content': content_piece}, ensure_ascii=False)}\n\n"

                                if "tool_calls" in delta and delta["tool_calls"]:
                                    tool_call_delta = delta["tool_calls"][0]
                                    if "function" in tool_call_delta:
                                        func = tool_call_delta["function"]
                                        if "name" in func and func["name"]:
                                            if not tool_start_emitted:
                                                tool_call_name = func["name"]
                                                yield f"event: tool_start\ndata: {json.dumps({'tool': tool_call_name}, ensure_ascii=False)}\n\n"
                                                tool_start_emitted = True
                                            elif not tool_call_name:
                                                tool_call_name = func["name"]
                                        if "arguments" in func:
                                            tool_call_arguments += func["arguments"]

                            except json.JSONDecodeError:
                                continue

                        full_assistant_content += current_content

                        if tool_call_name:
                            tool_calls_count += 1

                            try:
                                tool_args = json.loads(tool_call_arguments) if tool_call_arguments else {}
                            except json.JSONDecodeError:
                                tool_args = {}

                            try:
                                yield f"event: tool_running\ndata: {json.dumps({'tool': tool_call_name}, ensure_ascii=False)}\n\n"

                                tool_result = await call_mcp_tool(tool_call_name, tool_args)
                                tool_result_str = json.dumps(tool_result, ensure_ascii=False)

                                yield f"event: tool_end\ndata: {json.dumps({'tool': tool_call_name, 'result': tool_result_str}, ensure_ascii=False)}\n\n"
                                
                                tool_calls_info.append({
                                    "id": f"call_{tool_calls_count}",
                                    "name": tool_call_name,
                                    "arguments": tool_args,
                                    "status": "success"
                                })

                            except Exception as e:
                                tool_result_str = json.dumps({"error": str(e)}, ensure_ascii=False)
                                yield f"event: tool_error\ndata: {json.dumps({'tool': tool_call_name, 'error': str(e)}, ensure_ascii=False)}\n\n"
                                tool_calls_info.append({
                                    "id": f"call_{tool_calls_count}",
                                    "name": tool_call_name,
                                    "arguments": tool_args,
                                    "status": "failed",
                                    "error": str(e)
                                })

                            tool_calls_for_msg = [
                                {
                                    "id": f"call_{tool_calls_count}",
                                    "type": "function",
                                    "function": {
                                        "name": tool_call_name,
                                        "arguments": tool_call_arguments
                                    }
                                }
                            ]
                            
                            # 添加到本地messages列表用于下一轮LLM调用
                            messages.append({
                                "role": "assistant",
                                "content": current_content if current_content else None,
                                "tool_calls": tool_calls_for_msg
                            })
                            messages.append({
                                "role": "tool",
                                "tool_call_id": f"call_{tool_calls_count}",
                                "content": tool_result_str,
                                "name": tool_call_name
                            })
                            
                            # 添加到缓存（带元数据）
                            self._add_message_to_cache(
                                conversation_id, "assistant",
                                current_content if current_content else "",
                                tool_calls=tool_calls_for_msg
                            )
                            self._add_message_to_cache(
                                conversation_id, "tool",
                                tool_result_str,
                                tool_call_id=f"call_{tool_calls_count}",
                                name=tool_call_name
                            )

                            continue

                        # 没有工具调用，添加最终助手消息到缓存
                        if current_content:
                            self._add_message_to_cache(conversation_id, "assistant", current_content)

                        done_data = {
                            "message_id": datetime.now().isoformat(),
                            "tool_calls": tool_calls_info
                        }
                        yield f"event: done\ndata: {json.dumps(done_data, ensure_ascii=False)}\n\n"
                        return

            except Exception as e:
                import traceback
                print(f"[AgentEngine] 对话异常: {e}\n{traceback.format_exc()}")
                yield f"event: error\ndata: {json.dumps({'message': f'对话处理异常: {str(e)}'}, ensure_ascii=False)}\n\n"
                return

        # 达到最大工具调用次数
        yield f"event: done\ndata: {json.dumps({'message': '已达到最大工具调用次数', 'tool_calls': tool_calls_info}, ensure_ascii=False)}\n\n"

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
            if event.startswith("event: message"):
                data_str = event.split("data: ", 1)[1].strip()
                try:
                    data = json.loads(data_str)
                    full_response += data.get("content", "")
                except json.JSONDecodeError:
                    pass

        return full_response

    def clear_conversation(self, conversation_id: str):
        """清空会话缓存"""
        self.invalidate_cache(conversation_id)

    def get_conversation_history(self, conversation_id: str) -> List[Dict[str, Any]]:
        """获取会话历史（仅从缓存）"""
        return self._get_messages_from_cache(conversation_id)
    
    def get_cached_conversation_ids(self) -> List[str]:
        """获取当前缓存中的所有会话ID"""
        return list(self._conversations.keys())
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return {
            "cached_count": len(self._conversations),
            "max_cached": MAX_CACHED_CONVERSATIONS,
            "tools_cached": self._tools_schema_cache is not None,
            "tools_cache_age_seconds": (
                datetime.now().timestamp() - self._tools_cache_time 
                if self._tools_cache_time else 0
            )
        }


# 全局 Agent 引擎实例
_agent_engine: Optional[AgentEngine] = None


def get_agent_engine() -> AgentEngine:
    """获取 Agent 引擎单例"""
    global _agent_engine
    if _agent_engine is None:
        _agent_engine = AgentEngine()
    return _agent_engine
