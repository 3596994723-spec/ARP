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

    def _get_seed_knowledge(self) -> List[Dict[str, Any]]:
        """获取初始种子知识库（财务专业知识）"""
        import uuid
        seed_items = [
            {
                "title": "流动比率",
                "category": "财务指标",
                "content": "流动比率=流动资产/流动负债，衡量企业短期偿债能力。一般认为流动比率在2左右较为合适，表明企业有足够的流动资产偿还短期债务。比率过高可能说明资金使用效率不高，过低则可能存在偿债风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "速动比率",
                "category": "财务指标",
                "content": "速动比率=（流动资产-存货）/流动负债，又称酸性测试比率。衡量企业立即偿还到期债务的能力。一般认为速动比率在1左右较为合适。剔除存货是因为存货变现速度较慢且可能存在跌价风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "资产负债率",
                "category": "财务指标",
                "content": "资产负债率=负债总额/资产总额×100%，反映企业总资产中有多大比例是通过负债筹集的。该指标是评价企业负债水平和偿债能力的综合指标。一般认为资产负债率在40%-60%之间较为合理。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "净资产收益率（ROE）",
                "category": "财务指标",
                "content": "净资产收益率=净利润/平均净资产×100%，反映股东权益的收益水平，用以衡量公司运用自有资本的效率。ROE是衡量企业盈利能力最核心的指标，数值越高说明投资带来的收益越高。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "总资产报酬率（ROA）",
                "category": "财务指标",
                "content": "总资产报酬率=净利润/平均资产总额×100%，衡量企业运用全部资产获取利润的能力。该指标反映了企业资产利用的综合效果，比率越高表明资产的利用效率越高，说明企业在增加收入和节约资金使用等方面取得了良好效果。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "销售毛利率",
                "category": "财务指标",
                "content": "销售毛利率=（销售收入-销售成本）/销售收入×100%，反映企业产品销售的初始获利能力。毛利率是企业利润的基础，没有足够大的毛利率便不能盈利。不同行业毛利率差异较大，需要同行业对比。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "销售净利率",
                "category": "财务指标",
                "content": "销售净利率=净利润/销售收入×100%，反映企业销售收入最终能带来多少净利润。该指标是评价企业盈利能力的重要指标，比率越高说明企业盈利能力越强。需要结合毛利率和期间费用综合分析。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "应收账款周转率",
                "category": "营运能力",
                "content": "应收账款周转率=营业收入/平均应收账款余额，反映企业应收账款的回收速度。周转率越高说明收款速度越快，资金占用越少，坏账风险越低。反之则说明资金回笼慢，管理效率低。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "存货周转率",
                "category": "营运能力",
                "content": "存货周转率=营业成本/平均存货余额，衡量企业存货的变现速度和管理效率。周转率越高说明存货变现越快，资金占用越少，库存管理效率越高。过低可能存在库存积压问题，过高可能存在缺货风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "总资产周转率",
                "category": "营运能力",
                "content": "总资产周转率=营业收入/平均资产总额，衡量企业总资产的运营效率。该指标反映企业对全部资产的管理质量和利用效率，数值越高说明资产周转越快，销售能力越强，资产利用效率越高。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "营业收入增长率",
                "category": "成长能力",
                "content": "营业收入增长率=（本期营业收入-上期营业收入）/上期营业收入×100%，反映企业营业收入的增长速度。该指标是衡量企业市场拓展能力和成长趋势的重要指标，增长率越高说明企业成长性越好。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "净利润增长率",
                "category": "成长能力",
                "content": "净利润增长率=（本期净利润-上期净利润）/上期净利润×100%，反映企业净利润的增长速度。该指标是衡量企业盈利能力增长趋势的核心指标，需要结合收入增长率综合判断增长质量。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "经营活动现金流净额",
                "category": "现金流分析",
                "content": "经营活动现金流量净额是指企业投资活动和筹资活动以外的所有交易和事项产生的现金流量净额。该指标反映企业主营业务创造现金的能力，是评价企业盈利质量和财务健康程度的核心指标。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "勾稽关系",
                "category": "财务概念",
                "content": "勾稽关系是指会计报表中有关指标之间存在的相互对应、相互校验的内在逻辑关系。例如：资产负债表中资产=负债+所有者权益；利润表中净利润会结转到资产负债表的未分配利润；现金流量表期末现金余额应等于资产负债表货币资金期末数等。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "三大财务报表",
                "category": "财务概念",
                "content": "企业三大财务报表包括：资产负债表（反映企业某一特定日期财务状况）、利润表（反映企业一定会计期间经营成果）、现金流量表（反映企业一定会计期间现金和现金等价物流入流出）。三张表相互关联、互为补充，共同构成企业财务状况的完整图景。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "杜邦分析体系",
                "category": "分析方法",
                "content": "杜邦分析法是一种综合分析企业财务状况的方法，将净资产收益率（ROE）分解为销售净利率×资产周转率×权益乘数。通过层层分解，可以找到企业盈利能力的驱动因素和薄弱环节，为经营决策提供依据。",
                "source": "system",
                "created_by": "system",
            },
        ]
        for item in seed_items:
            item["id"] = f"kb_seed_{uuid.uuid4().hex[:12]}"
        return seed_items

    async def load_knowledge_base(self) -> List[Dict[str, Any]]:
        """
        从 JSON 文件加载知识库

        Returns:
            知识条目列表
        """
        kb_path = settings.knowledge_base_path_abs

        if not kb_path.exists():
            logger.warning(f"[RAG] 知识库文件不存在，将初始化种子语料: {kb_path}")
            self._knowledge_items = self._get_seed_knowledge()
            self.save_to_file()
            logger.info(f"[RAG] 种子语料初始化完成，共 {len(self._knowledge_items)} 条")
            return self._knowledge_items

        try:
            mtime = os.path.getmtime(kb_path)
            with open(kb_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, list):
                logger.error(f"[RAG] 知识库文件格式错误，应为数组: {kb_path}")
                self._knowledge_items = []
                return []

            if len(data) == 0:
                logger.info(f"[RAG] 知识库为空，初始化种子语料")
                self._knowledge_items = self._get_seed_knowledge()
                self.save_to_file()
                return self._knowledge_items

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

    def _is_visible_to(
        self,
        item: Dict[str, Any],
        user_id: Optional[int] = None,
        allowed_task_ids: Optional[set] = None,
    ) -> bool:
        """
        判断知识条目对指定用户是否可见（用户隔离）。

        规则：
        - 上传文档块（source=uploaded_file）：仅当 task_id 属于该用户的任务集合时可见。
        - 手动/系统条目：created_by 为空或 "system"（内置共享）全局可见；
          否则仅对其创建者（created_by == user_id）可见。
        """
        src = item.get("source")
        if src == "uploaded_file":
            tid = item.get("task_id")
            if tid is None or not allowed_task_ids:
                return False
            return tid in allowed_task_ids
        cb = item.get("created_by")
        if cb is None or cb == "system":
            return True
        if user_id is not None and (cb == user_id or str(cb) == str(user_id)):
            return True
        return False

    async def search(
        self,
        query: str,
        top_k: int = 3,
        user_id: Optional[int] = None,
        allowed_task_ids: Optional[set] = None,
    ) -> List[Dict[str, Any]]:
        """
        语义搜索，返回最相关的知识条目

        Args:
            query: 查询文本
            top_k: 返回结果数量
            user_id: 当前用户ID（用于用户隔离过滤）
            allowed_task_ids: 当前用户可访问的任务ID集合（用于过滤上传文档块）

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
                if not self._is_visible_to(item, user_id, allowed_task_ids):
                    continue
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

    def _tokenize(self, text: str) -> List[str]:
        """简单中文分词（按字符和常见词分割）"""
        import re
        text = text.lower()
        tokens = re.findall(r'[\u4e00-\u9fa5]+|[a-zA-Z0-9]+', text)
        result = []
        for token in tokens:
            if re.match(r'^[\u4e00-\u9fa5]+$', token):
                for i in range(len(token)):
                    for j in range(i + 1, min(i + 4, len(token)) + 1):
                        result.append(token[i:j])
            else:
                result.append(token)
        return list(set(result))

    def _bm25_score(self, query: str, item: Dict[str, Any]) -> float:
        """简化版 BM25 关键词匹配得分"""
        query_tokens = set(self._tokenize(query))
        if not query_tokens:
            return 0.0

        title = item.get("title", "").lower()
        content = item.get("content", "").lower()
        category = item.get("category", "").lower()

        title_tokens = set(self._tokenize(title))
        content_tokens = set(self._tokenize(content))
        category_tokens = set(self._tokenize(category))

        score = 0.0
        for q_token in query_tokens:
            if len(q_token) < 2:
                continue
            weight = 1.0
            if q_token in title_tokens:
                score += 3.0 * weight
            if q_token in category_tokens:
                score += 2.0 * weight
            if q_token in content_tokens:
                score += 1.0 * weight

        return score

    def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        user_id: Optional[int] = None,
        allowed_task_ids: Optional[set] = None,
    ) -> List[Dict[str, Any]]:
        """
        关键词搜索（BM25 简化版）

        Args:
            query: 查询文本
            top_k: 返回数量
            user_id: 当前用户ID（用于用户隔离过滤）
            allowed_task_ids: 当前用户可访问的任务ID集合

        Returns:
            按关键词匹配度排序的结果列表
        """
        if not query or not query.strip():
            return []

        scored_items = []
        for item in self._knowledge_items:
            if not self._is_visible_to(item, user_id, allowed_task_ids):
                continue
            score = self._bm25_score(query, item)
            if score > 0:
                scored_items.append((score, item))

        scored_items.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, item in scored_items[:top_k]:
            results.append({
                "id": item.get("id", ""),
                "title": item.get("title", ""),
                "content": item.get("content", ""),
                "category": item.get("category", ""),
                "source": item.get("source", ""),
                "keyword_score": round(score, 4),
                "similarity": 0.0,
            })

        return results

    async def hybrid_search(
        self,
        query: str,
        top_k: int = 3,
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
        user_id: Optional[int] = None,
        allowed_task_ids: Optional[set] = None,
    ) -> List[Dict[str, Any]]:
        """
        混合检索：向量相似度 + 关键词匹配，加权融合

        Args:
            query: 查询文本
            top_k: 返回结果数量
            vector_weight: 向量相似度权重
            keyword_weight: 关键词匹配权重
            user_id: 当前用户ID（用于用户隔离过滤）
            allowed_task_ids: 当前用户可访问的任务ID集合

        Returns:
            融合排序后的结果列表
        """
        if not query or not query.strip():
            return []

        vector_results = await self.search(
            query, top_k=top_k * 3, user_id=user_id, allowed_task_ids=allowed_task_ids
        )
        keyword_results = self.keyword_search(
            query, top_k=top_k * 3, user_id=user_id, allowed_task_ids=allowed_task_ids
        )

        merged = {}

        for r in vector_results:
            doc_id = r["id"]
            merged[doc_id] = {
                **r,
                "vector_score": r.get("similarity", 0.0),
                "keyword_score": 0.0,
                "hybrid_score": r.get("similarity", 0.0) * vector_weight,
            }

        for r in keyword_results:
            doc_id = r["id"]
            kw_score = r.get("keyword_score", 0.0)
            normalized_kw = min(kw_score / 10.0, 1.0) if kw_score > 0 else 0.0

            if doc_id in merged:
                merged[doc_id]["keyword_score"] = kw_score
                merged[doc_id]["hybrid_score"] += normalized_kw * keyword_weight
            else:
                merged[doc_id] = {
                    **r,
                    "vector_score": 0.0,
                    "keyword_score": kw_score,
                    "hybrid_score": normalized_kw * keyword_weight,
                    "similarity": 0.0,
                }

        sorted_results = sorted(
            merged.values(),
            key=lambda x: x["hybrid_score"],
            reverse=True,
        )

        for r in sorted_results:
            r["hybrid_score"] = round(r["hybrid_score"], 4)
            r["similarity"] = round(r.get("vector_score", 0.0), 4)

        return sorted_results[:top_k]

    async def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_k: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        检索重排序：基于交叉编码器的精排（简化实现：基于关键词重叠度 + 语义相似度加权）

        Args:
            query: 查询文本
            results: 初排结果列表
            top_k: 返回数量

        Returns:
            重排序后的结果列表
        """
        if not results:
            return []

        query_tokens = set(self._tokenize(query))
        query_lower = query.lower()

        reranked = []
        for r in results:
            title = r.get("title", "").lower()
            content = r.get("content", "").lower()

            title_tokens = set(self._tokenize(title))
            content_tokens = set(self._tokenize(content))

            overlap_title = len(query_tokens & title_tokens)
            overlap_content = len(query_tokens & content_tokens)

            query_words = set(query_lower.split())
            exact_title = sum(1 for w in query_words if w and w in title)
            exact_content = sum(1 for w in query_words if w and w in content)

            vector_score = r.get("similarity", r.get("hybrid_score", 0.0))
            rerank_score = (
                vector_score * 0.5
                + min(overlap_title * 0.15, 0.3)
                + min(overlap_content * 0.05, 0.2)
                + min(exact_title * 0.1, 0.2)
                + min(exact_content * 0.05, 0.1)
            )

            r_copy = dict(r)
            r_copy["rerank_score"] = round(rerank_score, 4)
            reranked.append(r_copy)

        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)

        return reranked[:top_k]

    async def search_with_rerank(
        self,
        query: str,
        top_k: int = 3,
        use_hybrid: bool = True,
        user_id: Optional[int] = None,
        allowed_task_ids: Optional[set] = None,
    ) -> List[Dict[str, Any]]:
        """
        带重排序的搜索（推荐使用）

        流程：混合检索(召回) -> 重排序(精排)

        Args:
            query: 查询文本
            top_k: 返回数量
            use_hybrid: 是否使用混合检索
            user_id: 当前用户ID（用于用户隔离过滤）
            allowed_task_ids: 当前用户可访问的任务ID集合

        Returns:
            重排序后的结果列表
        """
        if use_hybrid:
            results = await self.hybrid_search(
                query,
                top_k=top_k * 3,
                user_id=user_id,
                allowed_task_ids=allowed_task_ids,
            )
        else:
            results = await self.search(
                query,
                top_k=top_k * 3,
                user_id=user_id,
                allowed_task_ids=allowed_task_ids,
            )

        reranked = await self.rerank(query, results, top_k=top_k)
        return reranked

    async def multi_turn_search(
        self,
        current_query: str,
        conversation_history: List[Dict[str, str]],
        top_k: int = 3,
        use_hybrid: bool = True,
        max_rewrite_attempts: int = 2,
    ) -> Dict[str, Any]:
        """
        多轮检索策略
        
        基于对话历史进行智能检索：
        1. 查询改写（Query Rewriting）：结合上下文补全用户意图
        2. 多视角检索：用改写后的多个查询进行检索
        3. 结果去重和融合：合并多轮检索结果，避免重复
        4. 动态阈值调整：根据历史检索效果调整相似度阈值

        Args:
            current_query: 当前用户查询
            conversation_history: 对话历史列表，每条包含 role 和 content
            top_k: 返回结果数量
            use_hybrid: 是否使用混合检索
            max_rewrite_attempts: 最大查询改写次数

        Returns:
            {
                "results": 最终检索结果列表,
                "rewritten_queries": 改写后的查询列表,
                "search_strategy": 使用的检索策略,
                "total_retrieved": 总检索到的条目数
            }
        """
        if not current_query or not current_query.strip():
            return {
                "results": [],
                "rewritten_queries": [],
                "search_strategy": "empty_query",
                "total_retrieved": 0
            }

        # 提取历史用户问题
        user_questions = [
            msg["content"] for msg in conversation_history[-6:]
            if msg.get("role") == "user" and msg.get("content")
        ]

        # 策略1：简单查询（短查询或单轮对话）
        if len(user_questions) <= 1 or len(current_query) > 50:
            results = await self.search_with_rerank(current_query, top_k=top_k, use_hybrid=use_hybrid)
            return {
                "results": results,
                "rewritten_queries": [current_query],
                "search_strategy": "direct_search",
                "total_retrieved": len(results)
            }

        # 策略2：多轮查询改写
        rewritten_queries = self._rewrite_query(current_query, conversation_history)
        
        all_results = []
        seen_ids = set()

        # 用原始查询检索
        original_results = await self.search_with_rerank(current_query, top_k=top_k * 2, use_hybrid=use_hybrid)
        for r in original_results:
            rid = r.get("id") or r.get("title")
            if rid not in seen_ids:
                seen_ids.add(rid)
                r_copy = dict(r)
                r_copy["query_source"] = "original"
                all_results.append(r_copy)

        # 用改写后的查询检索
        for i, rewritten_query in enumerate(rewritten_queries[:max_rewrite_attempts]):
            if rewritten_query == current_query:
                continue
            
            extra_results = await self.search_with_rerank(
                rewritten_query, 
                top_k=top_k, 
                use_hybrid=use_hybrid
            )
            
            for r in extra_results:
                rid = r.get("id") or r.get("title")
                if rid not in seen_ids:
                    seen_ids.add(rid)
                    r_copy = dict(r)
                    r_copy["query_source"] = f"rewritten_{i+1}"
                    all_results.append(r_copy)

        # 对合并结果进行二次重排序
        if len(all_results) > top_k:
            final_results = await self.rerank(current_query, all_results, top_k=top_k)
        else:
            final_results = all_results[:top_k]

        strategy = "multi_turn_rewrite" if rewritten_queries else "direct_search"

        logger.info(
            f"[RAG] 多轮检索完成，原始查询: {current_query[:30]}..., "
            f"改写次数: {len(rewritten_queries)}, 总召回: {len(all_results)}, "
            f"最终返回: {len(final_results)}, 策略: {strategy}"
        )

        return {
            "results": final_results,
            "rewritten_queries": rewritten_queries,
            "search_strategy": strategy,
            "total_retrieved": len(all_results)
        }

    def _rewrite_query(
        self,
        current_query: str,
        conversation_history: List[Dict[str, str]]
    ) -> List[str]:
        """
        查询改写（基于规则的轻量级实现）
        
        结合对话历史对当前查询进行扩展和补全，生成多个检索视角。

        Args:
            current_query: 当前查询
            conversation_history: 对话历史

        Returns:
            改写后的查询列表
        """
        rewritten = []
        
        # 提取最近的用户问题
        recent_user_msgs = [
            msg["content"] for msg in conversation_history[-4:]
            if msg.get("role") == "user" and msg.get("content")
        ]

        if not recent_user_msgs:
            return [current_query]

        # 改写策略1：主题延续 - 用上一个问题的主题词扩展当前查询
        if len(recent_user_msgs) >= 2:
            prev_query = recent_user_msgs[-2]
            # 提取关键词（简单的基于停用词的方法）
            prev_keywords = self._extract_keywords(prev_query)
            curr_keywords = self._extract_keywords(current_query)
            
            # 如果当前查询关键词较少，补充上一轮的关键词
            if len(curr_keywords) <= 2 and len(prev_keywords) > 0:
                new_keywords = list(set(prev_keywords[:3] + curr_keywords))
                expanded_query = " ".join(new_keywords) + " " + current_query
                rewritten.append(expanded_query)

        # 改写策略2：具体化查询 - 如果当前查询太短太泛，添加上下文
        if len(current_query) < 10 and recent_user_msgs:
            # 从最近的问题中提取主题
            context_query = recent_user_msgs[-1] + " " + current_query
            rewritten.append(context_query)

        # 改写策略3：不同角度 - 添加财务审计相关的通用术语
        audit_terms = ["财务报表", "审计", "会计准则", "财务分析"]
        has_audit_term = any(term in current_query for term in audit_terms)
        if not has_audit_term and len(current_query) > 5:
            for term in audit_terms[:2]:
                rewritten.append(f"{term} {current_query}")

        # 去重并限制数量
        unique_rewritten = []
        seen = set()
        for q in rewritten:
            q = q.strip()
            if q and q not in seen and q != current_query:
                seen.add(q)
                unique_rewritten.append(q)
                if len(unique_rewritten) >= 3:
                    break

        return unique_rewritten

    def _extract_keywords(self, text: str) -> List[str]:
        """
        简单的关键词提取（基于停用词过滤）
        
        Args:
            text: 输入文本

        Returns:
            关键词列表
        """
        # 中文停用词（简化版）
        stop_words = {
            "的", "了", "是", "我", "你", "他", "她", "它", "们", "这", "那",
            "有", "在", "和", "与", "及", "或", "等", "也", "都", "就", "要",
            "会", "能", "可以", "什么", "怎么", "如何", "为什么", "哪里",
            "吗", "呢", "啊", "吧", "哦", "嗯", "请", "请问", "帮我",
            "一下", "一个", "一些", "多少", "几", "多", "少", "很", "非常"
        }
        
        # 简单的分词：按常见分隔符和空格
        words = []
        current = ""
        for char in text:
            if char in " ，。！？、；：\"'（）【】《》…—-,.!?;:'()[]<>":
                if current:
                    words.append(current)
                    current = ""
            else:
                current += char
        if current:
            words.append(current)

        # 过滤停用词和单字词
        keywords = [w for w in words if len(w) >= 2 and w not in stop_words]
        
        return keywords[:10]  # 最多返回10个关键词

    def get_categories(self, user_id=None, allowed_task_ids=None) -> List[Dict[str, Any]]:
        """获取知识分类统计（按当前用户可见项统计，与列表口径一致）"""
        category_count = {}
        for item in self._knowledge_items:
            if not self._is_visible_to(item, user_id, allowed_task_ids):
                continue
            cat = item.get("category", "未分类")
            category_count[cat] = category_count.get(cat, 0) + 1

        return [
            {"category": cat, "count": count}
            for cat, count in sorted(category_count.items(), key=lambda x: x[1], reverse=True)
        ]

    def list_knowledge(
        self,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        keyword: Optional[str] = None,
        user_id: Optional[int] = None,
        allowed_task_ids: Optional[set] = None,
    ) -> Dict[str, Any]:
        """
        分页列出知识库条目

        Args:
            page: 页码
            page_size: 每页数量
            category: 分类过滤
            keyword: 关键词过滤
            user_id: 当前用户ID（用于用户隔离过滤）
            allowed_task_ids: 当前用户可访问的任务ID集合

        Returns:
            分页结果，包含 total, items, page, page_size
        """
        items = [
            i for i in self._knowledge_items
            if self._is_visible_to(i, user_id, allowed_task_ids)
        ]

        if category:
            items = [i for i in items if i.get("category") == category]

        if keyword:
            kw = keyword.lower()
            items = [
                i for i in items
                if kw in i.get("title", "").lower()
                or kw in i.get("content", "").lower()
            ]

        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = items[start:end]

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": page_items,
        }

    def get_knowledge_by_id(self, item_id: str) -> Optional[Dict[str, Any]]:
        """根据 ID 获取知识条目"""
        for item in self._knowledge_items:
            if item.get("id") == item_id:
                return item
        return None

    def add_knowledge_item(self, item: Dict[str, Any], save_index: bool = True) -> bool:
        """
        添加单条知识（同步版本，仅内存操作）

        注意：这不会更新向量索引，仅添加到内存列表。
        如需更新索引，请调用 rebuild_index()。
        """
        if "id" not in item:
            item["id"] = f"kb_{len(self._knowledge_items) + 1}"

        self._knowledge_items.append(item)
        logger.info(f"[RAG] 添加知识条目: {item.get('title', item['id'])}")
        return True

    def update_knowledge_item(self, item_id: str, updates: Dict[str, Any]) -> bool:
        """更新知识条目"""
        for i, item in enumerate(self._knowledge_items):
            if item.get("id") == item_id:
                self._knowledge_items[i].update(updates)
                logger.info(f"[RAG] 更新知识条目: {item_id}")
                return True
        return False

    def delete_knowledge_item(self, item_id: str) -> bool:
        """删除知识条目"""
        for i, item in enumerate(self._knowledge_items):
            if item.get("id") == item_id:
                del self._knowledge_items[i]
                logger.info(f"[RAG] 删除知识条目: {item_id}")
                return True
        return False

    def save_to_file(self) -> bool:
        """保存知识库到 JSON 文件"""
        try:
            kb_path = settings.knowledge_base_path_abs
            kb_path.parent.mkdir(parents=True, exist_ok=True)
            with open(kb_path, "w", encoding="utf-8") as f:
                json.dump(self._knowledge_items, f, ensure_ascii=False, indent=2)
            self._last_modified_time = os.path.getmtime(kb_path)
            logger.info(f"[RAG] 知识库已保存到文件: {kb_path}")
            return True
        except Exception as e:
            logger.error(f"[RAG] 保存知识库失败: {e}")
            return False

    def get_stats(self, user_id=None, allowed_task_ids=None) -> Dict[str, Any]:
        """获取知识库统计信息（按当前用户可见项统计，与列表口径一致）"""
        if user_id is not None:
            visible = [
                i for i in self._knowledge_items
                if self._is_visible_to(i, user_id, allowed_task_ids)
            ]
        else:
            visible = self._knowledge_items

        # 统计文档块数量：当前架构下每个知识条目对应一个向量化块
        # 若索引已构建，则所有条目均已完成向量化；否则文档块数为 0
        total = len(visible)
        doc_chunks = total if self._index_built else 0

        # 按来源分类统计
        uploaded_count = sum(
            1 for item in visible
            if item.get("source") == "uploaded_file"
        )
        manual_count = total - uploaded_count

        return {
            "total_items": total,
            "document_chunks": doc_chunks,
            "total_chunks": doc_chunks,
            "knowledge_items": manual_count,
            "uploaded_items": uploaded_count,
            "index_built": self._index_built,
            "dimension": self._dimension,
            "vector_dimension": self._dimension,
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
