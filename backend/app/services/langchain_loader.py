"""
LangChain 文档加载器服务
作为 FinanceParser 的补充层，处理非结构化文档（PDF审计报告、Word底稿、PPT材料等）
"""

import os
from typing import List, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class LoadedDocument:
    """加载后的文档片段"""
    content: str
    metadata: dict = field(default_factory=dict)
    page_number: Optional[int] = None


@dataclass
class LoadResult:
    """文档加载结果"""
    documents: List[LoadedDocument] = field(default_factory=list)
    success: bool = True
    error_message: str = ""
    total_pages: int = 0
    total_chars: int = 0


class LangChainDocumentLoader:
    """
    基于 LangChain 的文档加载器

    支持格式：PDF、DOCX、TXT、Markdown、Excel（.xlsx/.xls）
    作为 FinanceParser 的补充，处理非结构化文档
    """

    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md", ".markdown", ".xlsx", ".xls"}

    def _load_excel(self, file_path: str) -> List:
        """
        使用 openpyxl 加载 Excel 文件，读取每个工作表，将表头和数据行转换为格式化文本。

        Args:
            file_path: Excel 文件路径

        Returns:
            langchain_core.documents.Document 列表，每个工作表对应一个 Document
        """
        from langchain_core.documents import Document
        import openpyxl

        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        documents = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue

            headers = [str(h) if h is not None else "" for h in rows[0]]
            data_rows = rows[1:501]  # 最多500行数据

            lines = []
            lines.append(f"工作表: {sheet_name}")
            lines.append("表头: " + " | ".join(headers))
            lines.append("-" * 50)

            for row_idx, row in enumerate(data_rows, start=2):
                row_data = []
                for col_idx, value in enumerate(row):
                    header = headers[col_idx] if col_idx < len(headers) else f"列{col_idx}"
                    row_data.append(f"{header}={value}")
                lines.append(f"行{row_idx}: " + ", ".join(row_data))

            content = "\n".join(lines)
            documents.append(Document(
                page_content=content,
                metadata={"source": file_path, "sheet": sheet_name, "type": "excel"}
            ))

        wb.close()
        logger.info(f"[LangChainLoader] Excel 加载完成: {file_path}, {len(documents)} 个工作表")
        return documents

    # bge-large-zh-v1.5 模型最大 512 tokens，中文约 250-500 字符，取 500 保证安全
    DEFAULT_CHUNK_SIZE = 500
    DEFAULT_CHUNK_OVERLAP = 50

    def _split_and_wrap(
        self,
        raw_docs: List,
        chunk_size: int = None,
        chunk_overlap: int = None,
    ) -> LoadResult:
        """
        将原始 langchain Document 列表分块并包装为 LoadResult。

        Args:
            raw_docs: langchain_core.documents.Document 列表
            chunk_size: 分块大小（字符数）
            chunk_overlap: 分块重叠大小

        Returns:
            LoadResult 包含分块后的文档列表
        """
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        if chunk_size is None:
            chunk_size = self.DEFAULT_CHUNK_SIZE
        if chunk_overlap is None:
            chunk_overlap = self.DEFAULT_CHUNK_OVERLAP

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", "。", "；", "，", " ", ""],
        )
        split_docs = text_splitter.split_documents(raw_docs)

        documents = []
        for doc in split_docs:
            documents.append(LoadedDocument(
                content=doc.page_content,
                metadata=doc.metadata,
                page_number=doc.metadata.get("page", None),
            ))

        total_chars = sum(len(d.content) for d in documents)
        logger.info(f"[LangChainLoader] 分块完成: {len(documents)} 块, {total_chars} 字符")

        return LoadResult(
            documents=documents,
            success=True,
            total_pages=len(raw_docs),
            total_chars=total_chars,
        )

    def load_file(self, file_path: str, chunk_size: int = None, chunk_overlap: int = None) -> LoadResult:
        """
        加载并分块文档

        Args:
            file_path: 文件路径
            chunk_size: 分块大小（字符数）
            chunk_overlap: 分块重叠大小

        Returns:
            LoadResult 包含分块后的文档列表
        """
        import os
        ext = os.path.splitext(file_path)[1].lower()

        if ext not in self.SUPPORTED_EXTENSIONS:
            return LoadResult(
                success=False,
                error_message=f"不支持的文件格式: {ext}，支持: {self.SUPPORTED_EXTENSIONS}"
            )

        try:
            from langchain_community.document_loaders import (
                PyPDFLoader,
                Docx2txtLoader,
                TextLoader,
            )

            # 根据文件类型选择加载器
            if ext == ".pdf":
                loader = PyPDFLoader(file_path)
            elif ext in (".docx", ".doc"):
                loader = Docx2txtLoader(file_path)
            elif ext in (".txt", ".md", ".markdown"):
                loader = TextLoader(file_path, encoding="utf-8")
            elif ext in (".xlsx", ".xls"):
                raw_docs = self._load_excel(file_path)
                return self._split_and_wrap(raw_docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
            else:
                return LoadResult(success=False, error_message=f"未找到合适的加载器: {ext}")

            # 加载文档
            raw_docs = loader.load()
            logger.info(f"[LangChainLoader] 加载 {file_path}: {len(raw_docs)} 页/段")

            return self._split_and_wrap(raw_docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

        except ImportError as e:
            return LoadResult(
                success=False,
                error_message=f"缺少依赖: {e}。请安装 langchain, langchain-community, langchain-text-splitters"
            )
        except Exception as e:
            logger.error(f"[LangChainLoader] 加载失败: {e}", exc_info=True)
            return LoadResult(
                success=False,
                error_message=f"文档加载失败: {str(e)}"
            )

    async def load_and_index(self, file_path: str, task_id: int) -> LoadResult:
        """
        加载文档并添加到 RAG 索引（异步方法）

        加载文档后自动分块并添加到 FAISS 向量索引中，
        使文档内容可被智能对话检索。

        Args:
            file_path: 文件路径
            task_id: 关联任务ID

        Returns:
            LoadResult
        """
        result = self.load_file(file_path)
        if not result.success:
            logger.warning(f"[LangChainLoader] 文档加载失败，跳过索引: {result.error_message}")
            return result

        try:
            from app.services.rag_service import get_knowledge_base_async

            kb = await get_knowledge_base_async()

            # 确保索引已构建（如果还没有，先尝试构建）
            if not kb.is_ready:
                logger.info("[LangChainLoader] RAG索引未就绪，尝试构建...")
                await kb.build_index()

            if not kb.is_ready:
                logger.warning("[LangChainLoader] RAG索引构建失败，跳过文档索引")
                return result

            texts = [d.content for d in result.documents]
            metadatas = [
                {
                    "task_id": task_id,
                    "source": "uploaded_file",
                    "category": "上传文档",
                    "page": d.page_number,
                    "file_name": os.path.basename(file_path),
                    **d.metadata,
                }
                for d in result.documents
            ]

            success = await kb.add_texts(texts, metadatas)
            if success:
                logger.info(
                    f"[LangChainLoader] 已将 {len(texts)} 个文档块添加到 RAG 索引，"
                    f"task_id={task_id}"
                )
            else:
                logger.warning("[LangChainLoader] 添加到 RAG 索引失败")

        except Exception as e:
            logger.error(f"[LangChainLoader] 添加到知识库异常: {e}", exc_info=True)

        return result


# 全局单例
_loader_instance: Optional[LangChainDocumentLoader] = None


def get_langchain_loader() -> LangChainDocumentLoader:
    """获取 LangChain 文档加载器单例"""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = LangChainDocumentLoader()
    return _loader_instance