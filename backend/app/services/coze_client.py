"""
扣子 Coze API 客户端

封装扣子（Coze）智能体的 API 调用，支持流式 SSE 输出。
将扣子的事件格式转换为内部统一事件格式，与本地 Agent 引擎的事件保持一致。

内部统一事件格式：
- message:    {"type": "message",    "data": {"content": "..."}}
- thinking:   {"type": "thinking",   "data": {"content": "..."}}
- tool_start: {"type": "tool_start", "data": {"tool": "..."}}
- tool_end:   {"type": "tool_end",   "data": {"tool": "...", "result": "..."}}
- tool_error: {"type": "tool_error", "data": {"tool": "...", "error": "..."}}
- done:       {"type": "done",       "data": {"tool_calls": [...]}}
- error:      {"type": "error",      "data": {"message": "..."}}
"""

import asyncio
import json
import logging
from typing import AsyncGenerator, Dict, Any, List, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class CozeClient:
    """
    扣子 Coze API 客户端
    
    负责与扣子平台 API 通信，将扣子的 SSE 事件流转换为内部统一格式。
    使用 httpx 连接池复用，支持流式响应。
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        bot_id: Optional[str] = None,
        api_base: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        self.api_key = api_key or settings.COZE_API_KEY
        self.bot_id = bot_id or settings.COZE_BOT_ID
        self.api_base = api_base or settings.COZE_API_BASE
        self.timeout = timeout or settings.COZE_TIMEOUT
        self._http_client: Optional[httpx.AsyncClient] = None

    async def _get_http_client(self) -> httpx.AsyncClient:
        """获取或创建 httpx 客户端（连接池复用）"""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                timeout=self.timeout,
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
            )
        return self._http_client

    async def chat_stream(
        self,
        user_input: str,
        user_id: str = "user_001",
        conversation_id: Optional[str] = None,
        history_messages: Optional[List[Dict[str, Any]]] = None,
        rag_context: Optional[str] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式对话
        
        Args:
            user_input: 用户输入内容
            user_id: 用户标识
            conversation_id: 会话ID（可选，不传则自动创建）
            history_messages: 历史消息列表（内部格式）
            rag_context: RAG 知识库上下文（可选，注入到用户消息前）
        
        Yields:
            内部统一格式的事件字典
        """
        if not self.api_key:
            yield {
                "type": "error",
                "data": {"message": "扣子API密钥未配置，请联系管理员", "code": 5101}
            }
            return

        if not self.bot_id:
            yield {
                "type": "error",
                "data": {"message": "扣子智能体未配置，请联系管理员", "code": 5103}
            }
            return

        # 构造 additional_messages（转换历史消息为扣子格式）
        additional_messages = []
        if history_messages:
            # 最多取最近 20 条，避免 token 过多
            recent = history_messages[-20:]
            for msg in recent:
                role = msg.get("role", "")
                content = msg.get("content", "")
                metadata = msg.get("metadata", {}) or {}

                if role == "assistant" and content:
                    # 数据安全：截断过长内容
                    if len(content) > 2000:
                        content = content[:2000] + "\n...[内容已截断]"

                    msg_dict = {
                        "role": "assistant",
                        "content": content,
                        "content_type": "text",
                    }

                    # 如果有工具调用记录，添加 tool_calls 字段
                    tool_calls = metadata.get("tool_calls", [])
                    if tool_calls:
                        coze_tool_calls = []
                        for tc in tool_calls:
                            tc_id = tc.get("id", "")
                            tc_name = tc.get("name", tc.get("tool", ""))
                            tc_params = tc.get("params", "{}")
                            if tc_name:
                                coze_tool_calls.append({
                                    "id": tc_id,
                                    "type": "function",
                                    "function": {
                                        "name": tc_name,
                                        "arguments": tc_params if isinstance(tc_params, str) else json.dumps(tc_params, ensure_ascii=False),
                                    }
                                })
                        if coze_tool_calls:
                            msg_dict["tool_calls"] = coze_tool_calls

                    additional_messages.append(msg_dict)

                elif role == "user" and content:
                    # 数据安全：截断过长内容
                    if len(content) > 2000:
                        content = content[:2000] + "\n...[内容已截断]"
                    additional_messages.append({
                        "role": "user",
                        "content": content,
                        "content_type": "text",
                    })

        # 构造最终的用户消息（如有 RAG 上下文则注入）
        final_user_input = user_input
        if rag_context:
            final_user_input = (
                "以下是从财务知识库中检索到的参考资料：\n"
                "---\n"
                f"{rag_context}\n"
                "---\n"
                "请根据以上参考资料回答用户的问题。如果参考资料中没有相关信息，请根据你的知识回答，但请说明。\n\n"
                f"用户问题：{user_input}"
            )

        # 添加当前用户消息
        additional_messages.append({
            "role": "user",
            "content": final_user_input,
            "content_type": "text",
        })

        # 构造请求体
        body = {
            "bot_id": self.bot_id,
            "user_id": str(user_id),
            "additional_messages": additional_messages,
            "stream": True,
            "auto_save_history": False,  # 以本地数据库为准
        }

        if conversation_id:
            body["conversation_id"] = str(conversation_id)

        url = f"{self.api_base.rstrip('/')}/v3/chat"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }

        logger.info(f"[Coze] 发送请求: bot_id={self.bot_id}, user_id={user_id}, content_len={len(final_user_input)}")

        max_retries = settings.COZE_MAX_RETRIES
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                client = await self._get_http_client()

                async with client.stream(
                    "POST",
                    url,
                    json=body,
                    headers=headers,
                ) as response:
                    # 处理可重试的 HTTP 状态码
                    if response.status_code in (429, 500, 502, 503, 504):
                        error_text = await response.aread()
                        if attempt < max_retries:
                            # 计算延迟
                            delay = min(2 ** attempt, 10)  # 指数退避，最大10秒
                            if response.status_code == 429:
                                retry_after = response.headers.get("Retry-After")
                                if retry_after:
                                    try:
                                        delay = float(retry_after)
                                    except ValueError:
                                        pass

                            logger.warning(
                                f"[Coze] 请求失败 (status={response.status_code}), "
                                f"第 {attempt + 1}/{max_retries} 次重试, "
                                f"延迟 {delay}s"
                            )
                            await asyncio.sleep(delay)
                            continue
                        else:
                            logger.error(f"[Coze] API请求失败: status={response.status_code}, body={error_text}")
                            yield {
                                "type": "error",
                                "data": {
                                    "message": "扣子智能体服务异常，请稍后重试",
                                    "code": 5102,
                                    "detail": f"HTTP {response.status_code}"
                                }
                            }
                            return

                    if response.status_code != 200:
                        error_text = await response.aread()
                        logger.error(f"[Coze] API请求失败: status={response.status_code}, body={error_text}")
                        yield {
                            "type": "error",
                            "data": {
                                "message": "扣子智能体服务异常，请稍后重试",
                                "code": 5102,
                                "detail": f"HTTP {response.status_code}"
                            }
                        }
                        return

                    # 逐行解析 SSE 事件流
                    emitted = False
                    async for raw_event in self._parse_sse_stream(response.aiter_lines()):
                        event_type = raw_event.get("event", "")
                        event_data = raw_event.get("data", "")

                        async for internal_event in self._convert_coze_event(event_type, event_data):
                            if internal_event:
                                emitted = True
                                yield internal_event

                    if not emitted:
                        # 上游未产出任何事件（空流/未知错误体），视为失败以便上层降级
                        logger.error("[Coze] 事件流为空，无可用事件，判定为失败以便降级")
                        yield {
                            "type": "error",
                            "data": {"message": "扣子服务返回了无法识别的响应，已切换本地智能", "code": 5102},
                        }
                    return  # 成功后退出重试循环

            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
                if attempt < max_retries:
                    delay = min(2 ** attempt, 10)
                    logger.warning(
                        f"[Coze] 网络错误 ({type(e).__name__}), "
                        f"第 {attempt + 1}/{max_retries} 次重试, 延迟 {delay}s"
                    )
                    await asyncio.sleep(delay)
                    continue
                # 最后一次重试失败，继续抛出
                break

        # 所有重试耗尽
        if last_error:
            if isinstance(last_error, httpx.TimeoutException):
                logger.error("[Coze] 请求超时（重试耗尽）")
                yield {
                    "type": "error",
                    "data": {"message": "扣子智能体响应超时，请稍后重试", "code": 5102}
                }
            elif isinstance(last_error, httpx.ConnectError):
                logger.error(f"[Coze] 连接失败（重试耗尽）: {last_error}")
                yield {
                    "type": "error",
                    "data": {"message": "无法连接扣子服务，请检查网络设置", "code": 5102}
                }
        else:
            yield {
                "type": "error",
                "data": {"message": "扣子智能体服务异常，请稍后重试", "code": 5102}
            }

    async def _parse_sse_stream(
        self,
        line_iterator: AsyncGenerator[str, None],
    ) -> AsyncGenerator[Dict[str, str], None]:
        """
        解析 SSE 流
        
        SSE 格式：
            event: xxx\n
            data: xxx\n
            \n
        """
        current_event = ""
        current_data = ""

        async for line in line_iterator:
            # 去掉换行符
            line = line.rstrip("\r")

            if line == "":
                # 空行表示一个事件结束
                if current_event or current_data:
                    yield {"event": current_event, "data": current_data}
                current_event = ""
                current_data = ""
            elif line.startswith("event:"):
                current_event = line[6:].strip()
            elif line.startswith("data:"):
                data_part = line[5:].strip()
                if current_data:
                    current_data += "\n" + data_part
                else:
                    current_data = data_part
            elif line.startswith("#"):
                # 注释行，忽略
                pass
            else:
                # 非 SSE 格式行：可能是扣子 API 直接返回的 JSON 错误体
                # （例如 token 无效时返回 {"code":4101,"msg":"..."}，HTTP 200 但并非 SSE）
                stripped = line.strip()
                if stripped.startswith("{"):
                    try:
                        error_body = json.loads(stripped)
                        if isinstance(error_body, dict) and "code" in error_body:
                            logger.error(f"[Coze] API 返回错误体: {stripped}")
                            yield {"event": "api_error", "data": stripped}
                            return
                    except json.JSONDecodeError:
                        logger.debug(f"[Coze] 忽略非 SSE 非 JSON 行: {line[:120]}")
                else:
                    logger.debug(f"[Coze] 忽略非 SSE 行: {line[:120]}")

        # 处理最后一个事件（如果有的话）
        if current_event or current_data:
            yield {"event": current_event, "data": current_data}

    async def _convert_coze_event(self, event_type: str, event_data: str) -> AsyncGenerator[Dict[str, Any], None]:
        """
        将扣子事件转换为内部统一格式（异步生成器，支持一次输入产出多个事件）
        
        扣子事件类型：
        - conversation.message.delta        → message（增量内容）+ thinking（推理内容）
        - conversation.message.completed    → （累积最终内容，不单独产出事件）
        - conversation.chat.created         → （内部记录，不产出）
        - conversation.chat.in_progress     → thinking（首字提示）
        - conversation.chat.completed       → done
        - conversation.chat.failed          → error
        - conversation.message.requires_action → 多个 tool_start（工具调用）
        - done                             → （流结束标记，不产出）
        
        Yields:
            内部格式事件字典
        """
        if not event_type:
            return

        try:
            data = json.loads(event_data) if event_data else {}
        except json.JSONDecodeError:
            data = {"content": event_data}

        # ========== 扣子API层错误（如 token 无效 4101）==========
        if event_type == "api_error":
            code = data.get("code", "unknown")
            msg = data.get("msg") or data.get("message") or "扣子API返回错误"
            logger.error(f"[Coze] API错误: code={code}, msg={msg}")
            yield {
                "type": "error",
                "data": {"message": msg, "code": code, "_api_error": True},
            }
            return

        # ========== 消息增量 ==========
        if event_type == "conversation.message.delta":
            content = data.get("content", "")
            reasoning = data.get("reasoning_content", "")

            # 先产出 thinking 事件（推理内容）
            if reasoning:
                yield {
                    "type": "thinking",
                    "data": {
                        "content": reasoning,
                        "done": False,
                    }
                }

            # 再产出 message 事件（正文内容）
            if content:
                yield {
                    "type": "message",
                    "data": {
                        "content": content,
                        "done": False,
                    }
                }

        # ========== 消息完成 ==========
        elif event_type == "conversation.message.completed":
            # 检查是否是 tool 类型的消息（工具调用结果）
            msg_type = data.get("type", "")
            if msg_type == "tool":
                tool_call_id = data.get("tool_call_id", "")
                tool_name = data.get("name", "")
                content = data.get("content", "")
                yield {
                    "type": "tool_end",
                    "data": {
                        "tool": tool_name,
                        "id": tool_call_id,
                        "status": "success",
                        "result": content[:1000] if content else "",
                    }
                }
            # 其他类型消息不单独产出事件，由 done 统一处理

        # ========== 对话创建 ==========
        elif event_type == "conversation.chat.created":
            logger.info(f"[Coze] 对话已创建: chat_id={data.get('id', '')}")

        # ========== 对话进行中 ==========
        elif event_type == "conversation.chat.in_progress":
            # 产出一个 thinking 事件作为首字提示
            yield {"type": "thinking", "data": {"content": "", "done": False}}

        # ========== 对话完成 ==========
        elif event_type == "conversation.chat.completed":
            logger.info(f"[Coze] 对话完成: usage={data.get('usage', {})}")
            yield {
                "type": "done",
                "data": {
                    "tool_calls": [],
                    "usage": data.get("usage", {}),
                }
            }

        # ========== 对话失败 ==========
        elif event_type == "conversation.chat.failed":
            error_msg = data.get("last_error", {}).get("msg", "对话失败")
            logger.error(f"[Coze] 对话失败: {error_msg}")
            yield {
                "type": "error",
                "data": {"message": error_msg, "code": 5102}
            }

        # ========== 需要动作（工具调用）==========
        elif event_type == "conversation.message.requires_action":
            # 遍历所有工具调用，为每个工具产出 tool_start 事件
            tool_calls = data.get("tool_calls", [])
            if tool_calls:
                logger.info(f"[Coze] 工具调用请求: {len(tool_calls)} 个工具")
                for tc in tool_calls:
                    tc_id = tc.get("id", "")
                    tc_name = tc.get("function", {}).get("name", "tool_call")
                    tc_args = tc.get("function", {}).get("arguments", "{}")
                    yield {
                        "type": "tool_start",
                        "data": {
                            "tool": tc_name,
                            "id": tc_id,
                            "status": "running",
                            "params": tc_args,
                        }
                    }

        # ========== 流结束 ==========
        elif event_type == "done":
            pass

        # ========== 其他事件（忽略）==========
        else:
            logger.debug(f"[Coze] 忽略未知事件: {event_type}")

    async def aclose(self):
        """关闭 httpx 客户端"""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()


# 单例实例
_coze_client: Optional[CozeClient] = None


def get_coze_client() -> CozeClient:
    """获取扣子客户端单例"""
    global _coze_client
    if _coze_client is None:
        _coze_client = CozeClient()
    return _coze_client
