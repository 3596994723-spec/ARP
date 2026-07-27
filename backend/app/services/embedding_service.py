"""
审报通 Embedding 服务

调用硅基流动（SiliconFlow）Embedding API，生成文本向量。
与 OpenAI API 兼容，支持批量调用和自动重试。
可靠性特性：
- httpx连接池复用
- 批量调用（减少请求次数）
- 指数退避重试
- 错误处理和降级
"""

import asyncio
import logging
from typing import List, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# 单次批量最大文本数（受API限制）
MAX_BATCH_SIZE = 100

# Embedding 请求超时秒数
EMBEDDING_TIMEOUT = 30

# 最大重试次数
MAX_RETRIES = 3

# bge-large-zh-v1.5 模型最大 512 tokens，中文约 1-2 tokens/字符
# 安全上限设为 500 字符，超出部分截断并记录警告
MAX_EMBEDDING_CHARS = 500


class EmbeddingService:
    """
    Embedding 服务

    调用硅基流动 Embedding API 生成文本向量。
    支持单条和批量文本的向量化。
    """

    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._client_lock = asyncio.Lock()

    async def _get_client(self) -> httpx.AsyncClient:
        """获取或创建httpx客户端（连接池复用）"""
        if self._client is None or self._client.is_closed:
            async with self._client_lock:
                if self._client is None or self._client.is_closed:
                    self._client = httpx.AsyncClient(
                        timeout=EMBEDDING_TIMEOUT,
                        limits=httpx.Limits(
                            max_connections=20,
                            max_keepalive_connections=5,
                            keepalive_expiry=30
                        )
                    )
        return self._client

    async def close(self):
        """关闭客户端，释放资源"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        获取文本的 Embedding 向量（批量）

        Args:
            texts: 文本列表

        Returns:
            向量列表，顺序与输入文本一致

        Raises:
            Exception: 调用失败时抛出异常
        """
        if not texts:
            return []

        # 过滤空文本，记录原始索引以便还原顺序
        non_empty_indices = []
        non_empty_texts = []
        for i, text in enumerate(texts):
            if text and text.strip():
                non_empty_indices.append(i)
                non_empty_texts.append(text)

        if not non_empty_texts:
            # 所有文本都是空的，返回空向量
            # 假设向量维度为1024（bge-large-zh-v1.5）
            return [[] for _ in texts]

        # 安全截断：bge-large-zh-v1.5 最大 512 tokens，超长文本截断并记录警告
        truncated_texts = []
        for i, text in enumerate(non_empty_texts):
            if len(text) > MAX_EMBEDDING_CHARS:
                truncated_texts.append(text[:MAX_EMBEDDING_CHARS])
                logger.warning(
                    f"[Embedding] 文本过长被截断: {len(text)} → {MAX_EMBEDDING_CHARS} 字符 "
                    f"(索引 {non_empty_indices[i]})"
                )
            else:
                truncated_texts.append(text)

        # 分批处理（每批不超过 MAX_BATCH_SIZE）
        all_embeddings: List[List[float]] = []
        for i in range(0, len(truncated_texts), MAX_BATCH_SIZE):
            batch = truncated_texts[i:i + MAX_BATCH_SIZE]
            batch_embeddings = await self._call_embedding_api(batch)
            all_embeddings.extend(batch_embeddings)

        # 还原顺序，空文本用空向量占位
        result: List[List[float]] = [[] for _ in texts]
        for idx, emb in zip(non_empty_indices, all_embeddings):
            result[idx] = emb

        return result

    async def get_embedding(self, text: str) -> List[float]:
        """
        获取单条文本的 Embedding 向量

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        embeddings = await self.get_embeddings([text])
        return embeddings[0] if embeddings else []

    async def _call_embedding_api(self, texts: List[str]) -> List[List[float]]:
        """
        调用 Embedding API（带重试）

        Args:
            texts: 批量文本

        Returns:
            向量列表

        Raises:
            Exception: 调用失败时抛出
        """
        client = await self._get_client()
        last_exception = None

        url = f"{settings.embedding_base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {settings.embedding_api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": settings.EMBEDDING_MODEL,
            "input": texts
        }

        for attempt in range(MAX_RETRIES + 1):
            try:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload
                )

                if response.status_code == 200:
                    data = response.json()
                    # 按索引排序，确保顺序正确
                    embeddings_data = sorted(
                        data.get("data", []),
                        key=lambda x: x.get("index", 0)
                    )
                    embeddings = [item.get("embedding", []) for item in embeddings_data]
                    logger.debug(f"[Embedding] 成功获取 {len(embeddings)} 条向量")
                    return embeddings

                # 4xx 错误（除了429）不重试
                if 400 <= response.status_code < 500 and response.status_code != 429:
                    error_text = response.text[:500]
                    raise Exception(f"Embedding API 返回错误: HTTP {response.status_code}, {error_text}")

                # 5xx 或 429 重试
                last_exception = Exception(f"Embedding API 错误: HTTP {response.status_code}")
                if attempt < MAX_RETRIES:
                    delay = 1.0 * (2 ** attempt)
                    if response.status_code == 429:
                        retry_after = response.headers.get("Retry-After")
                        if retry_after:
                            delay = float(retry_after)
                    logger.warning(f"[Embedding] 调用失败 (尝试 {attempt + 1}/{MAX_RETRIES + 1}), {delay}秒后重试: HTTP {response.status_code}")
                    await asyncio.sleep(delay)
                    continue

                raise last_exception

            except (httpx.TransportError, asyncio.TimeoutError) as e:
                last_exception = e
                if attempt < MAX_RETRIES:
                    delay = 1.0 * (2 ** attempt)
                    logger.warning(f"[Embedding] 网络错误 (尝试 {attempt + 1}/{MAX_RETRIES + 1}), {delay}秒后重试: {e}")
                    await asyncio.sleep(delay)
                    continue
                raise

        raise last_exception or Exception("Embedding 调用失败")


# 全局单例
_embedding_service: Optional[EmbeddingService] = None
_embedding_service_lock = asyncio.Lock()


async def get_embedding_service_async() -> EmbeddingService:
    """获取 Embedding 服务单例（异步版本）"""
    global _embedding_service

    if _embedding_service is None:
        async with _embedding_service_lock:
            if _embedding_service is None:
                _embedding_service = EmbeddingService()

    return _embedding_service


def get_embedding_service() -> EmbeddingService:
    """
    获取 Embedding 服务单例（同步版本，不保证初始化）
    注意：首次使用前建议调用 get_embedding_service_async()
    """
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


async def cleanup_embedding_service():
    """清理 Embedding 服务资源"""
    global _embedding_service
    if _embedding_service is not None:
        await _embedding_service.close()
        _embedding_service = None
