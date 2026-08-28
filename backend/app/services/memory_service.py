"""
审报通 记忆服务

负责用户长期记忆管理、会话摘要生成、用户画像学习与更新。
实现跨会话记忆能力，让AI助手记住用户的偏好、历史分析和关键信息。

核心功能：
1. 长期记忆存储与检索（向量+关键词混合检索）
2. 会话自动摘要生成
3. 用户画像动态学习与更新
4. 记忆重要性评估与自动遗忘
5. 用户偏好注入到对话上下文
"""

import json
import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from collections import defaultdict

from sqlalchemy.orm import Session
import numpy as np

from app.config import settings
from app.models import UserProfile, UserMemory, UserConversationSummary, Conversation, ChatMessage, User

logger = logging.getLogger(__name__)


class MemoryService:
    """
    记忆服务
    
    管理用户的长期记忆、会话摘要和用户画像。
    采用向量相似度检索 + 重要性评分的混合记忆检索机制。
    """
    
    def __init__(self):
        self._embedding_service = None
        self._init_lock = asyncio.Lock()
    
    async def _get_embedding_service(self):
        """延迟获取 embedding 服务"""
        if self._embedding_service is None:
            async with self._init_lock:
                if self._embedding_service is None:
                    from app.services.embedding_service import get_embedding_service_async
                    self._embedding_service = await get_embedding_service_async()
        return self._embedding_service
    
    def get_or_create_profile(self, db: Session, user_id: int) -> UserProfile:
        """
        获取或创建用户画像
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            
        Returns:
            UserProfile 对象
        """
        profile = db.query(UserProfile).filter(
            UserProfile.user_id == user_id,
            UserProfile.is_deleted == False
        ).first()
        
        if not profile:
            profile = UserProfile(
                user_id=user_id,
                analysis_preferences=json.dumps({
                    "preferred_metrics": [],
                    "risk_concern_level": "medium",
                    "report_detail_level": "balanced"
                }),
                frequently_used_metrics=json.dumps([])
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
            logger.info(f"[MemoryService] 为用户 {user_id} 创建新的用户画像")
        
        return profile
    
    def update_profile_stats(self, db: Session, user_id: int, action: str):
        """
        更新用户画像统计数据
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            action: 动作类型 - conversation / report / tool_call
        """
        profile = self.get_or_create_profile(db, user_id)
        
        if action == "conversation":
            profile.total_conversations += 1
        elif action == "report":
            profile.total_reports_generated += 1
        elif action == "tool_call":
            profile.total_tools_called += 1
        
        profile.last_active_at = datetime.now().isoformat()
        db.commit()
    
    def update_profile_preferences(self, db: Session, user_id: int, **kwargs) -> UserProfile:
        """
        更新用户偏好设置
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            **kwargs: 要更新的字段
            
        Returns:
            更新后的 UserProfile
        """
        profile = self.get_or_create_profile(db, user_id)
        
        updatable_fields = [
            "industry", "role", "company_size",
            "communication_style", "detail_level"
        ]
        
        for field in updatable_fields:
            if field in kwargs and kwargs[field] is not None:
                setattr(profile, field, kwargs[field])
        
        if "analysis_preferences" in kwargs and kwargs["analysis_preferences"]:
            profile.analysis_preferences = json.dumps(kwargs["analysis_preferences"], ensure_ascii=False)
        
        if "frequently_used_metrics" in kwargs and kwargs["frequently_used_metrics"]:
            profile.frequently_used_metrics = json.dumps(kwargs["frequently_used_metrics"], ensure_ascii=False)
        
        profile.preferences_updated_at = datetime.now().isoformat()
        db.commit()
        db.refresh(profile)
        
        logger.info(f"[MemoryService] 用户 {user_id} 画像偏好已更新")
        return profile
    
    def add_memory(self, db: Session, user_id: int, memory_type: str, 
                   title: str, content: str, 
                   source_conversation_id: Optional[int] = None,
                   importance: float = 0.5,
                   tags: Optional[List[str]] = None,
                   mem_metadata: Optional[Dict[str, Any]] = None) -> UserMemory:
        """
        添加一条用户记忆
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            memory_type: 记忆类型 - preference / fact / insight / interaction
            title: 记忆标题
            content: 记忆内容
            source_conversation_id: 来源会话ID
            importance: 重要性评分 (0-1)
            tags: 标签列表
            mem_metadata: 元数据
            
        Returns:
            创建的 UserMemory 对象
        """
        memory = UserMemory(
            user_id=user_id,
            memory_type=memory_type,
            title=title,
            content=content,
            source_conversation_id=source_conversation_id,
            importance=importance,
            tags=json.dumps(tags, ensure_ascii=False) if tags else None,
            mem_metadata=json.dumps(mem_metadata, ensure_ascii=False) if mem_metadata else None
        )
        
        db.add(memory)
        db.commit()
        db.refresh(memory)
        
        logger.info(f"[MemoryService] 为用户 {user_id} 添加记忆: {title} (类型: {memory_type}, 重要性: {importance})")
        
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._generate_memory_embedding(memory.id, title, content))
        except RuntimeError:
            pass
        
        return memory
    
    async def _generate_memory_embedding(self, memory_id: int, title: str, content: str):
        """
        异步生成记忆的向量嵌入
        
        Args:
            memory_id: 记忆ID
            title: 标题
            content: 内容
        """
        try:
            from app.database import SessionLocal
            from app.services.embedding_service import get_embedding_service_async
            
            emb_service = await get_embedding_service_async()
            text = f"{title}\n{content}"
            embedding = await emb_service.get_embedding(text)
            
            db = SessionLocal()
            try:
                memory = db.query(UserMemory).filter(UserMemory.id == memory_id).first()
                if memory:
                    memory.embedding = json.dumps(embedding)
                    db.commit()
                    logger.debug(f"[MemoryService] 记忆 {memory_id} 向量嵌入已生成")
            finally:
                db.close()
        except Exception as e:
            logger.warning(f"[MemoryService] 生成记忆向量嵌入失败: {e}")
    
    def search_memories(self, db: Session, user_id: int, query: str, 
                        top_k: int = 5,
                        memory_types: Optional[List[str]] = None,
                        min_importance: float = 0.0) -> List[Dict[str, Any]]:
        """
        搜索用户相关记忆（关键词匹配 + 重要性排序）
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            query: 查询文本
            top_k: 返回数量
            memory_types: 记忆类型过滤
            min_importance: 最小重要性
            
        Returns:
            记忆列表，按相关度排序
        """
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        memories_query = db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.is_deleted == False,
            UserMemory.importance >= min_importance
        )
        
        if memory_types:
            memories_query = memories_query.filter(UserMemory.memory_type.in_(memory_types))
        
        memories = memories_query.order_by(UserMemory.importance.desc()).limit(50).all()
        
        scored_memories = []
        for mem in memories:
            score = 0.0
            
            title_lower = mem.title.lower()
            content_lower = mem.content.lower()
            
            for word in query_words:
                if len(word) >= 2:
                    if word in title_lower:
                        score += 3.0
                    if word in content_lower:
                        score += 1.0
            
            score += mem.importance * 2.0
            
            score += min(mem.access_count * 0.1, 1.0)
            
            if score > 0:
                scored_memories.append({
                    "id": mem.id,
                    "memory_type": mem.memory_type,
                    "title": mem.title,
                    "content": mem.content,
                    "importance": mem.importance,
                    "tags": json.loads(mem.tags) if mem.tags else [],
                    "score": score,
                    "source_conversation_id": mem.source_conversation_id,
                    "created_at": mem.created_at.isoformat() if mem.created_at else ""
                })
        
        scored_memories.sort(key=lambda x: x["score"], reverse=True)
        
        for mem in scored_memories[:top_k]:
            memory_obj = db.query(UserMemory).filter(UserMemory.id == mem["id"]).first()
            if memory_obj:
                memory_obj.access_count += 1
                memory_obj.last_accessed_at = datetime.now().isoformat()
        db.commit()
        
        return scored_memories[:top_k]
    
    async def search_memories_semantic(self, db: Session, user_id: int, query: str,
                                       top_k: int = 5,
                                       memory_types: Optional[List[str]] = None,
                                       min_importance: float = 0.0) -> List[Dict[str, Any]]:
        """
        语义搜索用户记忆（向量相似度）
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            query: 查询文本
            top_k: 返回数量
            memory_types: 记忆类型过滤
            min_importance: 最小重要性
            
        Returns:
            记忆列表，按语义相似度排序
        """
        try:
            emb_service = await self._get_embedding_service()
            query_embedding = await emb_service.get_embedding(query)
            
            if not query_embedding:
                return self.search_memories(db, user_id, query, top_k, memory_types, min_importance)
            
            memories_query = db.query(UserMemory).filter(
                UserMemory.user_id == user_id,
                UserMemory.is_deleted == False,
                UserMemory.importance >= min_importance,
                UserMemory.embedding.isnot(None)
            )
            
            if memory_types:
                memories_query = memories_query.filter(UserMemory.memory_type.in_(memory_types))
            
            memories = memories_query.all()
            
            scored_memories = []
            query_vec = np.array(query_embedding)
            query_norm = np.linalg.norm(query_vec)
            
            if query_norm == 0:
                return self.search_memories(db, user_id, query, top_k, memory_types, min_importance)
            
            for mem in memories:
                try:
                    mem_embedding = json.loads(mem.embedding) if isinstance(mem.embedding, str) else mem.embedding
                    if not mem_embedding:
                        continue
                    
                    mem_vec = np.array(mem_embedding)
                    mem_norm = np.linalg.norm(mem_vec)
                    
                    if mem_norm == 0:
                        continue
                    
                    cosine_sim = float(np.dot(query_vec, mem_vec) / (query_norm * mem_norm))
                    
                    final_score = cosine_sim * 0.7 + mem.importance * 0.3
                    
                    scored_memories.append({
                        "id": mem.id,
                        "memory_type": mem.memory_type,
                        "title": mem.title,
                        "content": mem.content,
                        "importance": mem.importance,
                        "tags": json.loads(mem.tags) if mem.tags else [],
                        "similarity": cosine_sim,
                        "score": final_score,
                        "source_conversation_id": mem.source_conversation_id,
                        "created_at": mem.created_at.isoformat() if mem.created_at else ""
                    })
                except (json.JSONDecodeError, TypeError):
                    continue
            
            scored_memories.sort(key=lambda x: x["score"], reverse=True)
            
            for mem in scored_memories[:top_k]:
                memory_obj = db.query(UserMemory).filter(UserMemory.id == mem["id"]).first()
                if memory_obj:
                    memory_obj.access_count += 1
                    memory_obj.last_accessed_at = datetime.now().isoformat()
            db.commit()
            
            return scored_memories[:top_k]
            
        except Exception as e:
            logger.warning(f"[MemoryService] 语义搜索失败，回退到关键词搜索: {e}")
            return self.search_memories(db, user_id, query, top_k, memory_types, min_importance)
    
    async def generate_conversation_summary(self, db: Session, conversation_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """
        生成会话摘要
        
        Args:
            db: 数据库会话
            conversation_id: 会话ID
            user_id: 用户ID
            
        Returns:
            摘要信息字典
        """
        messages = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == conversation_id,
            ChatMessage.is_deleted == False
        ).order_by(ChatMessage.created_at.asc()).all()
        
        if len(messages) < 3:
            return None
        
        user_messages = [m for m in messages if m.role == "user"]
        assistant_messages = [m for m in messages if m.role == "assistant"]
        
        first_msg = user_messages[0].content if user_messages else ""
        last_msg = user_messages[-1].content if user_messages else ""
        
        key_topics = self._extract_topics(messages)
        key_findings = self._extract_findings(assistant_messages)
        
        summary_text = self._generate_summary_text(messages, key_topics, key_findings)
        
        user_intent = self._infer_intent(first_msg, key_topics)
        
        existing = db.query(UserConversationSummary).filter(
            UserConversationSummary.conversation_id == conversation_id,
            UserConversationSummary.is_deleted == False
        ).first()
        
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        duration_seconds = None
        if conv and conv.created_at and conv.last_message_at:
            duration_seconds = int((conv.last_message_at - conv.created_at).total_seconds())
        
        if existing:
            existing.summary = summary_text
            existing.key_topics = json.dumps(key_topics, ensure_ascii=False)
            existing.key_findings = json.dumps(key_findings, ensure_ascii=False)
            existing.user_intent = user_intent
            existing.message_count = len(messages)
            existing.duration_seconds = duration_seconds
            db.commit()
            db.refresh(existing)
            summary_obj = existing
        else:
            summary_obj = UserConversationSummary(
                user_id=user_id,
                conversation_id=conversation_id,
                summary=summary_text,
                key_topics=json.dumps(key_topics, ensure_ascii=False),
                key_findings=json.dumps(key_findings, ensure_ascii=False),
                user_intent=user_intent,
                message_count=len(messages),
                duration_seconds=duration_seconds
            )
            db.add(summary_obj)
            db.commit()
            db.refresh(summary_obj)
        
        logger.info(f"[MemoryService] 会话 {conversation_id} 摘要已生成，主题数: {len(key_topics)}")
        
        return {
            "id": summary_obj.id,
            "summary": summary_text,
            "key_topics": key_topics,
            "key_findings": key_findings,
            "user_intent": user_intent,
            "message_count": len(messages)
        }
    
    def _extract_topics(self, messages: List[ChatMessage]) -> List[str]:
        """从对话消息中提取关键主题"""
        topic_keywords = {
            "盈利能力分析": ["盈利", "利润", "毛利", "净利", "roe", "roa", "回报率", "收益"],
            "偿债能力分析": ["偿债", "负债", "流动", "速动", "资产负债率", "还款", "债务"],
            "营运能力分析": ["营运", "周转", "存货", "应收", "运营", "效率"],
            "成长能力分析": ["成长", "增长", "同比", "环比", "增速", "发展"],
            "现金流分析": ["现金流", "现金", "经营活动", "投资活动", "筹资活动"],
            "勾稽校验": ["勾稽", "校验", "对不对", "有没有问题", "冲突", "错误", "平衡"],
            "风险分析": ["风险", "危险", "预警", "风险评估", "风险报告"],
            "报告生成": ["报告", "生成报告", "导出", "word", "pdf"],
            "财务指标": ["指标", "比率", "计算"],
            "数据查询": ["查询", "查找", "多少", "数据", "详情"],
        }
        
        all_text = " ".join(m.content for m in messages if m.content).lower()
        
        topics = []
        for topic, keywords in topic_keywords.items():
            score = sum(1 for kw in keywords if kw in all_text)
            if score >= 1:
                topics.append(topic)
        
        return topics[:5] if topics else ["财务分析"]
    
    def _extract_findings(self, assistant_messages: List[ChatMessage]) -> List[str]:
        """从助手回复中提取关键发现"""
        findings = []
        
        for msg in assistant_messages[-5:]:
            content = msg.content or ""
            if len(content) > 50:
                lines = content.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and any(marker in line for marker in ['✅', '⚠️', '🔴', '🟡', '📊', '💡', '风险', '发现', '结论']):
                        if len(line) < 100:
                            findings.append(line)
                        else:
                            findings.append(line[:100] + "...")
        
        return findings[:5]
    
    def _generate_summary_text(self, messages: List[ChatMessage], topics: List[str], findings: List[str]) -> str:
        """生成摘要文本"""
        user_msgs = [m for m in messages if m.role == "user"]
        asst_msgs = [m for m in messages if m.role == "assistant"]
        
        first_question = user_msgs[0].content[:50] + "..." if user_msgs and len(user_msgs[0].content) > 50 else (user_msgs[0].content if user_msgs else "")
        
        summary_parts = []
        summary_parts.append(f"本次对话共 {len(user_msgs)} 轮提问，围绕 {', '.join(topics[:3])} 展开。")
        summary_parts.append(f"用户最初的问题是：{first_question}")
        
        if findings:
            summary_parts.append(f"主要发现包括：{findings[0]}")
        
        return " ".join(summary_parts)
    
    def _infer_intent(self, first_message: str, topics: List[str]) -> str:
        """推断用户意图"""
        if not first_message:
            return "general_inquiry"
        
        first_lower = first_message.lower()
        
        intent_patterns = [
            ("report_generation", ["生成报告", "导出报告", "帮我生成", "给我一份报告"]),
            ("risk_analysis", ["风险", "风险分析", "风险评估", "有什么风险"]),
            ("data_query", ["查询", "看看", "多少", "指标", "数据"]),
            ("quality_check", ["检查", "校验", "勾稽", "有没有问题", "对不对"]),
            ("analysis_request", ["分析", "怎么样", "评估", "解读"]),
        ]
        
        for intent, patterns in intent_patterns:
            if any(p in first_lower for p in patterns):
                return intent
        
        if topics:
            topic_intent_map = {
                "盈利能力分析": "profitability_analysis",
                "偿债能力分析": "solvency_analysis",
                "营运能力分析": "operation_analysis",
                "成长能力分析": "growth_analysis",
                "现金流分析": "cashflow_analysis",
                "勾稽校验": "quality_check",
                "风险分析": "risk_analysis",
                "报告生成": "report_generation",
            }
            for topic in topics:
                if topic in topic_intent_map:
                    return topic_intent_map[topic]
        
        return "general_inquiry"
    
    def build_memory_context(self, memories: List[Dict[str, Any]], profile: Optional[UserProfile] = None) -> str:
        """
        构建记忆上下文文本，用于注入到对话系统prompt中
        
        Args:
            memories: 记忆列表
            profile: 用户画像
            
        Returns:
            格式化的记忆上下文
        """
        context_parts = []
        
        if profile:
            profile_info = []
            if profile.industry:
                profile_info.append(f"行业: {profile.industry}")
            if profile.role:
                profile_info.append(f"角色: {profile.role}")
            if profile.communication_style:
                style_map = {
                    "professional": "专业严谨",
                    "friendly": "友好通俗",
                    "concise": "简洁高效"
                }
                profile_info.append(f"沟通风格: {style_map.get(profile.communication_style, profile.communication_style)}")
            if profile.detail_level:
                detail_map = {
                    "simple": "简明扼要",
                    "balanced": "详略得当",
                    "detailed": "详尽深入"
                }
                profile_info.append(f"详细程度: {detail_map.get(profile.detail_level, profile.detail_level)}")
            
            if profile_info:
                context_parts.append("【用户画像】\n" + " | ".join(profile_info))
        
        if memories:
            memory_lines = []
            for i, mem in enumerate(memories, 1):
                type_labels = {
                    "preference": "偏好",
                    "fact": "事实",
                    "insight": "洞察",
                    "interaction": "交互"
                }
                type_label = type_labels.get(mem.get("memory_type", ""), "记忆")
                memory_lines.append(f"{i}. [{type_label}] {mem.get('title', '')}: {mem.get('content', '')[:100]}")
            
            if memory_lines:
                context_parts.append("【关于用户的历史记忆】\n" + "\n".join(memory_lines))
        
        return "\n\n".join(context_parts) if context_parts else ""
    
    async def learn_from_conversation(self, db: Session, conversation_id: int, user_id: int):
        """
        从对话中学习，提取有价值的记忆
        
        Args:
            db: 数据库会话
            conversation_id: 会话ID
            user_id: 用户ID
        """
        try:
            messages = db.query(ChatMessage).filter(
                ChatMessage.conversation_id == conversation_id,
                ChatMessage.is_deleted == False
            ).order_by(ChatMessage.created_at.asc()).all()
            
            if len(messages) < 2:
                return
            
            await self._extract_preferences_from_conversation(db, messages, user_id, conversation_id)
            
            await self.generate_conversation_summary(db, conversation_id, user_id)
            
            self.update_profile_stats(db, user_id, "conversation")
            
            logger.info(f"[MemoryService] 从会话 {conversation_id} 中学习完成")
            
        except Exception as e:
            logger.error(f"[MemoryService] 从会话学习失败: {e}", exc_info=True)
    
    async def _extract_preferences_from_conversation(self, db: Session, messages: List[ChatMessage], 
                                                     user_id: int, conversation_id: int):
        """从对话中提取用户偏好"""
        user_messages = [m for m in messages if m.role == "user"]
        full_text = " ".join(m.content for m in user_messages if m.content).lower()
        
        new_memories = []
        
        if any(kw in full_text for kw in ["详细一点", "更详细", "具体一点", "深入分析"]):
            new_memories.append({
                "type": "preference",
                "title": "偏好详细分析",
                "content": "用户倾向于获取更详细、更深入的分析结果，不满足于简要结论。",
                "importance": 0.7,
                "tags": ["偏好", "详细程度"]
            })
        elif any(kw in full_text for kw in ["简洁", "简单点", "不用说那么多", "总结一下"]):
            new_memories.append({
                "type": "preference",
                "title": "偏好简洁回答",
                "content": "用户喜欢简洁明了的回答，直接给出结论和关键信息即可。",
                "importance": 0.7,
                "tags": ["偏好", "简洁"]
            })
        
        if any(kw in full_text for kw in ["风险", "风险大吗", "有什么风险", "预警"]):
            new_memories.append({
                "type": "preference",
                "title": "关注风险分析",
                "content": "用户对财务风险比较关注，分析时应重点提示风险点和预警信号。",
                "importance": 0.6,
                "tags": ["偏好", "风险关注"]
            })
        
        if any(kw in full_text for kw in ["对比", "比较", "相比", "差异"]):
            new_memories.append({
                "type": "preference",
                "title": "喜欢对比分析",
                "content": "用户倾向于通过对比来理解数据，分析时可多做横向/纵向对比。",
                "importance": 0.5,
                "tags": ["偏好", "对比分析"]
            })
        
        for mem_data in new_memories:
            existing = db.query(UserMemory).filter(
                UserMemory.user_id == user_id,
                UserMemory.title == mem_data["title"],
                UserMemory.is_deleted == False
            ).first()
            
            if not existing:
                self.add_memory(
                    db, user_id,
                    memory_type=mem_data["type"],
                    title=mem_data["title"],
                    content=mem_data["content"],
                    source_conversation_id=conversation_id,
                    importance=mem_data["importance"],
                    tags=mem_data.get("tags")
                )
    
    def get_conversation_summaries(self, db: Session, user_id: int, 
                                   limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取用户的会话摘要列表
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            limit: 返回数量
            
        Returns:
            会话摘要列表
        """
        summaries = db.query(UserConversationSummary).filter(
            UserConversationSummary.user_id == user_id,
            UserConversationSummary.is_deleted == False
        ).order_by(UserConversationSummary.updated_at.desc()).limit(limit).all()
        
        result = []
        for s in summaries:
            result.append({
                "id": s.id,
                "conversation_id": s.conversation_id,
                "summary": s.summary,
                "key_topics": json.loads(s.key_topics) if s.key_topics else [],
                "key_findings": json.loads(s.key_findings) if s.key_findings else [],
                "user_intent": s.user_intent,
                "message_count": s.message_count,
                "created_at": s.created_at.isoformat() if s.created_at else ""
            })
        
        return result
    
    def delete_memory(self, db: Session, memory_id: int, user_id: int) -> bool:
        """
        删除一条记忆
        
        Args:
            db: 数据库会话
            memory_id: 记忆ID
            user_id: 用户ID（用于验证）
            
        Returns:
            是否成功
        """
        memory = db.query(UserMemory).filter(
            UserMemory.id == memory_id,
            UserMemory.user_id == user_id,
            UserMemory.is_deleted == False
        ).first()
        
        if not memory:
            return False
        
        memory.is_deleted = True
        db.commit()
        logger.info(f"[MemoryService] 用户 {user_id} 删除记忆: {memory_id}")
        return True
    
    def get_all_memories(self, db: Session, user_id: int, 
                         memory_type: Optional[str] = None,
                         page: int = 1, page_size: int = 20) -> Tuple[List[Dict[str, Any]], int]:
        """
        分页获取用户所有记忆
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            memory_type: 类型过滤
            page: 页码
            page_size: 每页数量
            
        Returns:
            (记忆列表, 总数)
        """
        query = db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.is_deleted == False
        )
        
        if memory_type:
            query = query.filter(UserMemory.memory_type == memory_type)
        
        total = query.count()
        
        memories = query.order_by(
            UserMemory.importance.desc(),
            UserMemory.created_at.desc()
        ).offset((page - 1) * page_size).limit(page_size).all()
        
        result = []
        for m in memories:
            result.append({
                "id": m.id,
                "memory_type": m.memory_type,
                "title": m.title,
                "content": m.content,
                "importance": m.importance,
                "tags": json.loads(m.tags) if m.tags else [],
                "access_count": m.access_count,
                "source_conversation_id": m.source_conversation_id,
                "created_at": m.created_at.isoformat() if m.created_at else "",
                "updated_at": m.updated_at.isoformat() if m.updated_at else ""
            })
        
        return result, total


_memory_service: Optional[MemoryService] = None
_memory_service_lock = asyncio.Lock()


async def get_memory_service_async() -> MemoryService:
    """获取记忆服务单例（异步）"""
    global _memory_service
    if _memory_service is None:
        async with _memory_service_lock:
            if _memory_service is None:
                _memory_service = MemoryService()
    return _memory_service


def get_memory_service() -> MemoryService:
    """获取记忆服务单例（同步）"""
    global _memory_service
    if _memory_service is None:
        _memory_service = MemoryService()
    return _memory_service
