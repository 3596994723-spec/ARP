"""
审报通 RAG 知识库服务

基于 FAISS 的本地向量检索服务，实现财务知识库的语义搜索。
功能特性：
- 从 JSON 文件加载知识库
- 构建/加载 FAISS 向量索引
- 语义相似度搜索
- 检索结果格式化（供 LLM 使用）
- 索引自动持久化和增量更新
"""

import json
import logging
import os
import time
from typing import List, Dict, Any, Optional

from app.config import settings

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """
    知识库 RAG 服务

    管理财务知识库的加载、索引构建和语义搜索。
    使用 FAISS 进行向量存储和相似度检索。
    """

    def __init__(self):
        self._knowledge_items: List[Dict[str, Any]] = []
        self._index = None  # FAISS 索引对象
        self._index_built = False
        self._index_lock = None  # 延迟创建 asyncio.Lock
        self._last_modified_time: float = 0
        self._dimension: int = 0

    @property
    def knowledge_items(self) -> List[Dict[str, Any]]:
        """获取所有知识条目"""
        return self._knowledge_items

    @property
    def is_ready(self) -> bool:
        """索引是否已构建并可用"""
        return self._index_built and self._index is not None

    async def load_knowledge_base(self) -> List[Dict[str, Any]]:
        """
        从 JSON 文件加载知识库

        Returns:
            知识条目列表
        """
        kb_path = settings.knowledge_base_path_abs

        if not kb_path.exists():
            logger.warning(f"[RAG] 知识库文件不存在: {kb_path}")
            self._knowledge_items = []
            return []

        try:
            mtime = os.path.getmtime(kb_path)
            with open(kb_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, list):
                logger.error(f"[RAG] 知识库文件格式错误，应为数组: {kb_path}")
                self._knowledge_items = []
                return []

            self._knowledge_items = data
            self._last_modified_time = mtime
            logger.info(f"[RAG] 知识库加载成功，共 {len(data)} 条知识")
            return data

        except Exception as e:
            logger.error(f"[RAG] 知识库加载失败: {e}")
            self._knowledge_items = []
            return []

    def _check_kb_changed(self) -> bool:
        """检查知识库文件是否有更新"""
        kb_path = settings.knowledge_base_path_abs
        if not kb_path.exists():
            return False
        try:
            mtime = os.path.getmtime(kb_path)
            return mtime > self._last_modified_time
        except OSError:
            return False

    async def build_index(self, force: bool = False) -> bool:
        """
        构建 FAISS 向量索引

        Args:
            force: 是否强制重建索引

        Returns:
            是否成功构建
        """
        # 延迟导入 faiss 和 embedding_service，避免未安装时导入错误
        try:
            import faiss
            import numpy as np
        except ImportError:
            logger.error("[RAG] 未安装 faiss-cpu 或 faiss-gpu，无法构建索引")
            return False

        from app.services.embedding_service import get_embedding_service_async

        index_path = settings.faiss_index_path_abs

        # 如果索引已存在且不强制重建，且知识库未变更，则加载现有索引
        if not force and index_path.exists() and not self._check_kb_changed():
            try:
                self._index = faiss.read_index(str(index_path))
                self._dimension = self._index.d
                self._index_built = True
                # 同时加载知识库（用于返回原文）
                await self.load_knowledge_base()
                logger.info(f"[RAG] FAISS 索引加载成功，维度={self._dimension}, 条数={self._index.ntotal}")
                return True
            except Exception as e:
                logger.warning(f"[RAG] FAISS 索引加载失败，将重新构建: {e}")

        # 加载知识库
        if not self._knowledge_items:
            await self.load_knowledge_base()

        if not self._knowledge_items:
            logger.warning("[RAG] 知识库为空，无法构建索引")
            return False

        # 生成向量
        try:
            logger.info(f"[RAG] 开始构建 FAISS 索引，共 {len(self._knowledge_items)} 条知识")
            start_time = time.time()

            # 构造 embedding 文本：标题 + 分类 + 内容
            texts_to_embed = []
            for item in self._knowledge_items:
                title = item.get("title", "")
                category = item.get("category", "")
                content = item.get("content", "")
                # 拼接标题和内容用于 embedding，提升检索准确性
                embed_text = f"【{category}】{title}\n{content}"
                texts_to_embed.append(embed_text)

            # 批量获取 embedding
            embedding_service = await get_embedding_service_async()
            embeddings = await embedding_service.get_embeddings(texts_to_embed)

            # 检查向量有效性
            valid_embeddings = [emb for emb in embeddings if emb and len(emb) > 0]
            if len(valid_embeddings) != len(embeddings):
                logger.warning(f"[RAG] 部分向量生成失败，有效向量 {len(valid_embeddings)}/{len(embeddings)}")

            if not valid_embeddings:
                logger.error("[RAG] 所有向量生成失败，无法构建索引")
                return False

            self._dimension = len(valid_embeddings[0])
            vectors = np.array(valid_embeddings, dtype=np.float32)

            # 构建 FAISS 索引（使用 IndexFlatL2 精确搜索，数据量小时性能足够）
            # 归一化向量后使用内积等价于余弦相似度
            faiss.normalize_L2(vectors)
            self._index = faiss.IndexFlatIP(self._dimension)  # 内积索引
            self._index.add(vectors)

            # 保存索引到文件
            index_path.parent.mkdir(parents=True, exist_ok=True)
            faiss.write_index(self._index, str(index_path))

            elapsed = time.time() - start_time
            self._index_built = True
            logger.info(f"[RAG] FAISS 索引构建完成，维度={self._dimension}, 条数={self._index.ntotal}, 耗时={elapsed:.2f}s")
            return True

        except Exception as e:
            logger.error(f"[RAG] FAISS 索引构建失败: {e}", exc_info=True)
            self._index = None
            self._index_built = False
            return False

    async def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """
        语义搜索，返回最相关的知识条目

        Args:
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            相关知识条目列表，按相似度从高到低排序，
            每条包含: id, title, content, category, source, similarity
        """
        if not self._index_built or self._index is None:
            # 尝试构建索引
            success = await self.build_index()
            if not success:
                logger.warning("[RAG] 索引不可用，返回空结果")
                return []

        if not query or not query.strip():
            return []

        try:
            import numpy as np
            import faiss
            from app.services.embedding_service import get_embedding_service_async

            # 生成查询向量
            embedding_service = await get_embedding_service_async()
            query_embedding = await embedding_service.get_embedding(query)

            if not query_embedding or len(query_embedding) != self._dimension:
                logger.warning(f"[RAG] 查询向量维度不匹配，期望 {self._dimension}, 实际 {len(query_embedding) if query_embedding else 0}")
                return []

            # 归一化查询向量
            query_vector = np.array([query_embedding], dtype=np.float32)
            faiss.normalize_L2(query_vector)

            # 搜索
            actual_k = min(top_k, self._index.ntotal)
            if actual_k <= 0:
                return []

            scores, indices = self._index.search(query_vector, actual_k)

            # 构造结果
            results = []
            for i in range(actual_k):
                idx = indices[0][i]
                if idx < 0 or idx >= len(self._knowledge_items):
                    continue
                similarity = float(scores[0][i])  # 内积值，归一化后等价于余弦相似度
                item = self._knowledge_items[idx]
                results.append({
                    "id": item.get("id", ""),
                    "title": item.get("title", ""),
                    "content": item.get("content", ""),
                    "category": item.get("category", ""),
                    "source": item.get("source", ""),
                    "similarity": round(similarity, 4)
                })

            logger.debug(f"[RAG] 搜索完成，查询: {query[:30]}..., 结果数: {len(results)}")
            return results

        except Exception as e:
            logger.error(f"[RAG] 搜索失败: {e}", exc_info=True)
            return []

    def format_context(self, results: List[Dict[str, Any]]) -> str:
        """
        将检索结果格式化为 LLM 可用的上下文文本

        Args:
            results: 搜索结果列表

        Returns:
            格式化的上下文字符串
        """
        if not results:
            return ""

        context_parts = ["以下是检索到的相关财务知识，请结合这些知识回答用户问题：\n"]

        for i, result in enumerate(results, 1):
            title = result.get("title", "")
            content = result.get("content", "")
            source = result.get("source", "")
            category = result.get("category", "")

            context_parts.append(f"[{i}] 【{category}】{title}")
            context_parts.append(f"    来源：{source}")
            context_parts.append(f"    内容：{content}")
            context_parts.append("")

        context_parts.append("请基于以上知识回答用户问题，如知识不足请明确说明。")

        return "\n".join(context_parts)

    async def add_texts(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        save_index: bool = True,
    ) -> bool:
        """
        动态添加文本到 FAISS 索引（用于用户上传文档的实时索引）

        Args:
            texts: 文本列表（每个元素是一个文档块）
            metadatas: 元数据列表，每个元素对应一个文本块
            save_index: 是否保存索引到磁盘

        Returns:
            是否成功添加
        """
        if not texts:
            return False

        try:
            import faiss
            import numpy as np
        except ImportError:
            logger.error("[RAG] 未安装 faiss-cpu，无法添加文本")
            return False

        from app.services.embedding_service import get_embedding_service_async

        try:
            if metadatas is None:
                metadatas = [{} for _ in texts]

            # 生成 embedding
            embedding_service = await get_embedding_service_async()
            embeddings = await embedding_service.get_embeddings(texts)

            valid_embeddings = [emb for emb in embeddings if emb and len(emb) > 0]
            if len(valid_embeddings) != len(embeddings):
                logger.warning(f"[RAG] add_texts: 部分向量生成失败，有效 {len(valid_embeddings)}/{len(embeddings)}")

            if not valid_embeddings:
                logger.error("[RAG] add_texts: 所有向量生成失败")
                return False

            dim = len(valid_embeddings[0])
            vectors = np.array(valid_embeddings, dtype=np.float32)

            # 归一化（与 build_index 保持一致，使用内积等价余弦相似度）
            faiss.normalize_L2(vectors)

            if self._index is None or not self._index_built:
                # 首次构建索引
                self._dimension = dim
                self._index = faiss.IndexFlatIP(dim)
                self._index.add(vectors)
                self._index_built = True
                logger.info(f"[RAG] 创建新索引，维度={dim}，添加 {len(vectors)} 条文本")
            else:
                # 维度检查
                if dim != self._dimension:
                    logger.error(
                        f"[RAG] add_texts: 向量维度不匹配，期望 {self._dimension}，实际 {dim}"
                    )
                    return False
                self._index.add(vectors)
                logger.info(f"[RAG] 向现有索引添加 {len(vectors)} 条文本，总数 {self._index.ntotal}")

            # 构造知识条目存入 _knowledge_items
            start_idx = len(self._knowledge_items)
            for i, (text, meta) in enumerate(zip(texts, metadatas)):
                item = {
                    "id": f"doc_{start_idx + i}",
                    "title": meta.get("title", f"文档块 {start_idx + i + 1}"),
                    "content": text,
                    "category": meta.get("category", "上传文档"),
                    "source": meta.get("source", "uploaded_file"),
                    "task_id": meta.get("task_id"),
                    "page_number": meta.get("page"),
                    "file_name": meta.get("file_name", ""),
                }
                self._knowledge_items.append(item)

            # 保存索引
            if save_index:
                index_path = settings.faiss_index_path_abs
                index_path.parent.mkdir(parents=True, exist_ok=True)
                faiss.write_index(self._index, str(index_path))
                logger.info(f"[RAG] 索引已保存到 {index_path}")

            return True

        except Exception as e:
            logger.error(f"[RAG] add_texts 失败: {e}", exc_info=True)
            return False

    async def search_by_task(
        self, query: str, task_id: int, top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        在指定任务的文档中搜索

        先进行语义搜索，再按 task_id 过滤结果。

        Args:
            query: 查询文本
            task_id: 任务ID
            top_k: 返回结果数量

        Returns:
            过滤后的相关文档块列表
        """
        # 先执行普通搜索，取更多结果供过滤
        all_results = await self.search(query, top_k=top_k * 3)

        # 按 task_id 过滤
        filtered = [r for r in all_results if r.get("task_id") == task_id]

        # 如果过滤后不够，返回所有过滤结果
        result = filtered[:top_k]

        if result:
            logger.info(
                f"[RAG] search_by_task: task_id={task_id}, "
                f"query_len={len(query)}, 命中 {len(result)} 条"
            )
        else:
            logger.debug(
                f"[RAG] search_by_task: task_id={task_id}, 无匹配结果"
            )

        return result

    def format_document_context(self, results: List[Dict[str, Any]]) -> str:
        """
        将文档检索结果格式化为 LLM 可用的上下文文本

        Args:
            results: 文档块搜索结果列表

        Returns:
            格式化的上下文字符串
        """
        if not results:
            return ""

        context_parts = ["以下是用户上传文档中的相关内容，请结合这些内容回答用户问题：\n"]

        for i, result in enumerate(results, 1):
            content = result.get("content", "")
            page = result.get("page_number", "")
            similarity = result.get("similarity", 0)

            page_info = f"（第{page}页）" if page else ""
            context_parts.append(f"[文档片段 {i}] {page_info} 相关度: {similarity:.2f}")
            context_parts.append(content)
            context_parts.append("")

        context_parts.append("请基于以上文档内容回答用户问题，如信息不足请明确说明。")

        return "\n".join(context_parts)

    def remove_by_task(self, task_id: int) -> int:
        """
        移除指定任务的所有文档块

        Args:
            task_id: 任务ID

        Returns:
            移除的条目数
        """
        if not self._knowledge_items:
            return 0

        before = len(self._knowledge_items)
        self._knowledge_items = [
            item for item in self._knowledge_items
            if item.get("task_id") != task_id
        ]
        removed = before - len(self._knowledge_items)

        if removed > 0:
            logger.info(f"[RAG] 移除 task_id={task_id} 的 {removed} 条文档")
            # 标记索引需要重建（FAISS 不支持删除单条）
            self._index_built = False
            self._index = None
            # 异步重建索引
            import asyncio
            asyncio.create_task(self.build_index(force=True))

        return removed

    def get_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        # 统计文档块数量
        doc_count = sum(
            1 for item in self._knowledge_items
            if item.get("source") == "uploaded_file"
        )
        return {
            "total_items": len(self._knowledge_items),
            "document_chunks": doc_count,
            "knowledge_items": len(self._knowledge_items) - doc_count,
            "index_built": self._index_built,
            "dimension": self._dimension,
            "index_path": str(settings.faiss_index_path_abs),
            "kb_path": str(settings.knowledge_base_path_abs),
            "last_modified": self._last_modified_time,
        }


# 全局单例
_knowledge_base: Optional[KnowledgeBase] = None
import asyncio
_kb_lock = asyncio.Lock()


async def get_knowledge_base_async() -> KnowledgeBase:
    """
    获取知识库单例（异步版本）

    首次调用时会尝试加载知识库并构建索引。
    """
    global _knowledge_base

    if _knowledge_base is None:
        async with _kb_lock:
            if _knowledge_base is None:
                _knowledge_base = KnowledgeBase()
                # 启动时异步构建索引（不阻塞）
                if settings.RAG_ENABLED:
                    asyncio.create_task(_knowledge_base.build_index())

    return _knowledge_base


def get_knowledge_base() -> KnowledgeBase:
    """
    获取知识库单例（同步版本，不保证索引已构建）

    注意：首次使用前建议调用 get_knowledge_base_async() 确保初始化
    """
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = KnowledgeBase()
    return _knowledge_base


async def cleanup_knowledge_base():
    """清理知识库资源"""
    global _knowledge_base
    if _knowledge_base is not None:
        _knowledge_base = None
