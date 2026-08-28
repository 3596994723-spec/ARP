"""
知识库管理API路由
支持知识库的增删改查、搜索测试、索引重建等
"""
from fastapi import APIRouter, Depends, Query, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any

from app.database import get_db
from app.models import User
from app.routers.auth import get_current_user
from app.utils.response import success_response
from app.services.rag_service import get_knowledge_base_async

router = APIRouter(prefix="/knowledge", tags=["知识库管理"])


@router.get("/stats")
async def get_knowledge_stats(
    current_user: User = Depends(get_current_user),
):
    """获取知识库统计信息"""
    kb = await get_knowledge_base_async()
    stats = kb.get_stats()
    categories = kb.get_categories()
    return success_response({
        **stats,
        "categories": categories,
    })


@router.get("/categories")
async def get_knowledge_categories(
    current_user: User = Depends(get_current_user),
):
    """获取知识分类列表"""
    kb = await get_knowledge_base_async()
    categories = kb.get_categories()
    return success_response(categories)


@router.get("")
async def list_knowledge(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="分类过滤"),
    keyword: Optional[str] = Query(None, description="关键词过滤"),
    current_user: User = Depends(get_current_user),
):
    """分页列出知识库条目"""
    kb = await get_knowledge_base_async()
    result = kb.list_knowledge(
        page=page,
        page_size=page_size,
        category=category,
        keyword=keyword,
    )
    return success_response(result)


@router.get("/{item_id}")
async def get_knowledge_detail(
    item_id: str,
    current_user: User = Depends(get_current_user),
):
    """获取单条知识详情"""
    kb = await get_knowledge_base_async()
    item = kb.get_knowledge_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return success_response(item)


@router.post("")
async def add_knowledge(
    item: Dict[str, Any] = Body(..., description="知识条目内容"),
    current_user: User = Depends(get_current_user),
):
    """添加知识条目"""
    kb = await get_knowledge_base_async()
    
    if not item.get("title"):
        raise HTTPException(status_code=400, detail="标题不能为空")
    if not item.get("content"):
        raise HTTPException(status_code=400, detail="内容不能为空")
    
    success = kb.add_knowledge_item(item)
    if success:
        kb.save_to_file()
    
    return success_response({"success": success, "id": item.get("id")})


@router.put("/{item_id}")
async def update_knowledge(
    item_id: str,
    updates: Dict[str, Any] = Body(..., description="更新内容"),
    current_user: User = Depends(get_current_user),
):
    """更新知识条目"""
    kb = await get_knowledge_base_async()
    
    item = kb.get_knowledge_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    
    success = kb.update_knowledge_item(item_id, updates)
    if success:
        kb.save_to_file()
    
    return success_response({"success": success})


@router.delete("/{item_id}")
async def delete_knowledge(
    item_id: str,
    current_user: User = Depends(get_current_user),
):
    """删除知识条目"""
    kb = await get_knowledge_base_async()
    
    item = kb.get_knowledge_by_id(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    
    success = kb.delete_knowledge_item(item_id)
    if success:
        kb.save_to_file()
    
    return success_response({"success": success})


@router.post("/search/test")
async def test_search(
    query: str = Body(..., embed=True, description="搜索查询"),
    top_k: int = Body(5, embed=False, ge=1, le=20, description="返回数量"),
    current_user: User = Depends(get_current_user),
):
    """搜索测试接口，用于对比不同检索方式的效果（返回4种方式对比）"""
    kb = await get_knowledge_base_async()
    
    # 1. 纯向量检索
    vector_results = await kb.search(query, top_k=top_k)
    
    # 2. 纯关键词检索
    keyword_results = kb.keyword_search(query, top_k=top_k)
    
    # 3. 混合检索（向量+关键词）
    try:
        hybrid_results = await kb.hybrid_search(query, top_k=top_k)
    except Exception:
        hybrid_results = vector_results
    
    # 4. 混合检索 + 重排序
    try:
        reranked_results = await kb.search_with_rerank(
            query, top_k=top_k, use_hybrid=True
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
