"""
知识库管理API路由
支持知识库的增删改查、搜索测试、索引重建等
"""
import os
from fastapi import APIRouter, Depends, Query, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any

from app.database import get_db
from app.models import User, UploadTask
from app.routers.auth import get_current_user
from app.utils.response import success_response
from app.services.rag_service import get_knowledge_base_async

router = APIRouter(prefix="/knowledge", tags=["知识库管理"])


def _owned_task_ids(db: Session, user_id: int) -> set:
    """获取当前用户所有的任务ID集合，用于过滤上传文档块"""
    ids = db.query(UploadTask.id).filter(
        UploadTask.user_id == user_id,
        UploadTask.is_deleted == False,  # noqa: E712
    ).all()
    return {row[0] for row in ids}


def _sanitize_source(source: Any) -> str:
    """隐藏服务器绝对路径，仅暴露文件名或通用来源标签"""
    if not source:
        return "系统"
    if isinstance(source, str) and "://" not in source and ("\\" in source or source.startswith("/") or os.path.sep in source):
        base = os.path.basename(source.rstrip("/\\"))
        return base if base else "用户上传"
    return source


def _sanitize_item(item: Dict[str, Any]) -> Dict[str, Any]:
    """清理对外暴露条目中的敏感信息（如服务器绝对路径）"""
    if not isinstance(item, dict):
        return item
    cleaned = dict(item)
    cleaned["source"] = _sanitize_source(item.get("source"))
    return cleaned


def _can_modify(item: Dict[str, Any], current_user: User) -> bool:
    """判断当前用户是否有权修改/删除某条目"""
    if current_user.role == "admin":
        return True
    cb = item.get("created_by")
    if cb is None or cb == "system":
        return False  # 内置/系统条目普通用户只读
    return str(cb) == str(current_user.id)


@router.get("/stats")
async def get_knowledge_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取知识库统计信息（按当前用户可见项统计，与列表口径一致）"""
    import asyncio
    kb = await get_knowledge_base_async()
    owned = _owned_task_ids(db, current_user.id)

    # 若索引未构建且未在构建中，主动触发后台构建，避免统计瞬态
    if not kb.is_ready and not getattr(kb, '_index_building', False):
        asyncio.create_task(kb.build_index())

    stats = kb.get_stats(current_user.id, owned)
    categories = kb.get_categories(current_user.id, owned)
    return success_response({
        **stats,
        "categories": categories,
    })


@router.get("/categories")
async def get_knowledge_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取知识分类列表（按当前用户可见项统计）"""
    kb = await get_knowledge_base_async()
    owned = _owned_task_ids(db, current_user.id)
    categories = kb.get_categories(current_user.id, owned)
    return success_response(categories)


@router.get("")
async def list_knowledge(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="分类过滤"),
    keyword: Optional[str] = Query(None, description="关键词过滤"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """分页列出知识库条目（按当前用户隔离过滤）"""
    kb = await get_knowledge_base_async()
    owned = _owned_task_ids(db, current_user.id)
    result = kb.list_knowledge(
        page=page,
        page_size=page_size,
        category=category,
        keyword=keyword,
        user_id=current_user.id,
        allowed_task_ids=owned,
    )
    result["items"] = [_sanitize_item(i) for i in result.get("items", [])]
    return success_response(result)


@router.get("/{item_id}")
async def get_knowledge_detail(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取单条知识详情（仅属主或共享可见）"""
    kb = await get_knowledge_base_async()
    item = kb.get_knowledge_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")

    if item.get("source") == "uploaded_file":
        owned = _owned_task_ids(db, current_user.id)
        if item.get("task_id") not in owned:
            raise HTTPException(status_code=404, detail="知识条目不存在")
    else:
        cb = item.get("created_by")
        if cb and cb != "system" and str(cb) != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(status_code=404, detail="知识条目不存在")

    return success_response(_sanitize_item(item))


@router.post("")
async def add_knowledge(
    item: Dict[str, Any] = Body(..., description="知识条目内容"),
    current_user: User = Depends(get_current_user),
):
    """添加知识条目（归属当前用户）"""
    kb = await get_knowledge_base_async()
    
    if not item.get("title"):
        raise HTTPException(status_code=400, detail="标题不能为空")
    if not item.get("content"):
        raise HTTPException(status_code=400, detail="内容不能为空")
    
    item["created_by"] = current_user.id
    success = kb.add_knowledge_item(item)
    if success:
        kb.save_to_file()
        # P2-4 新增后自动重建索引，保证新增条目可被检索
        await kb.build_index(force=True)
    
    return success_response({"success": success, "id": item.get("id")})


@router.put("/{item_id}")
async def update_knowledge(
    item_id: str,
    updates: Dict[str, Any] = Body(..., description="更新内容"),
    current_user: User = Depends(get_current_user),
):
    """更新知识条目（仅属主或管理员）"""
    kb = await get_knowledge_base_async()
    
    item = kb.get_knowledge_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    if not _can_modify(item, current_user):
        raise HTTPException(status_code=403, detail="无权修改该知识条目")
    
    success = kb.update_knowledge_item(item_id, updates)
    if success:
        kb.save_to_file()
        # P2-4 更新后自动重建索引，避免检索结果与最新内容不一致
        await kb.build_index(force=True)
    
    return success_response({"success": success})


@router.delete("/{item_id}")
async def delete_knowledge(
    item_id: str,
    current_user: User = Depends(get_current_user),
):
    """删除知识条目（仅属主或管理员）"""
    kb = await get_knowledge_base_async()
    
    item = kb.get_knowledge_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    if not _can_modify(item, current_user):
        raise HTTPException(status_code=403, detail="无权删除该知识条目")
    
    success = kb.delete_knowledge_item(item_id)
    if success:
        kb.save_to_file()
        # P2-4 删除后自动重建索引，避免索引与列表错位
        await kb.build_index(force=True)
    
    return success_response({"success": success})


@router.post("/search/test")
async def test_search(
    query: str = Body(..., embed=True, description="搜索查询"),
    top_k: int = Body(5, embed=False, ge=1, le=20, description="返回数量"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """搜索测试接口，用于对比不同检索方式的效果（返回4种方式对比）"""
    kb = await get_knowledge_base_async()
    owned = _owned_task_ids(db, current_user.id)
    
    # 1. 纯向量检索
    vector_results = await kb.search(
        query, top_k=top_k, user_id=current_user.id, allowed_task_ids=owned
    )
    
    # 2. 纯关键词检索
    keyword_results = kb.keyword_search(
        query, top_k=top_k, user_id=current_user.id, allowed_task_ids=owned
    )
    
    # 3. 混合检索（向量+关键词）
    try:
        hybrid_results = await kb.hybrid_search(
            query, top_k=top_k, user_id=current_user.id, allowed_task_ids=owned
        )
    except Exception:
        hybrid_results = vector_results
    
    # 4. 混合检索 + 重排序
    try:
        reranked_results = await kb.search_with_rerank(
            query, top_k=top_k, use_hybrid=True,
            user_id=current_user.id, allowed_task_ids=owned,
        )
    except Exception:
        reranked_results = hybrid_results
    
    return success_response({
        "query": query,
        "vector_only": vector_results,
        "keyword_only": keyword_results,
        "hybrid_results": hybrid_results,
        "reranked_results": reranked_results,
        "final_results": reranked_results,
    })


@router.post("/index/rebuild")
async def rebuild_index(
    force: bool = Body(True, embed=True, description="是否强制重建"),
    current_user: User = Depends(get_current_user),
):
    """重建向量索引"""
    kb = await get_knowledge_base_async()
    success = await kb.build_index(force=force)
    return success_response({
        "success": success,
        "index_built": kb.is_ready,
        "total_items": len(kb.knowledge_items),
    })


@router.post("/reload")
async def reload_knowledge_base(
    current_user: User = Depends(get_current_user),
):
    """从文件重新加载知识库"""
    kb = await get_knowledge_base_async()
    items = await kb.load_knowledge_base()
    await kb.build_index(force=True)
    return success_response({
        "success": True,
        "total_items": len(items),
    })
