"""
审报通 意图识别与对话修复服务

负责深度意图理解、槽位提取、模糊问题澄清和对话修复。
通过专业领域NLU增强，提升财务专业场景下的对话理解能力。

核心功能：
1. 深度意图识别（财务专业场景分类）
2. 槽位提取（实体识别与参数提取）
3. 模糊问题检测与澄清建议
4. 指代消解（"这个"、"那个"等指代替换）
5. 对话修复（信息不足时主动追问）
"""

import json
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class IntentResult:
    """意图识别结果"""
    intent: str = "unknown"
    confidence: float = 0.0
    slots: Dict[str, Any] = field(default_factory=dict)
    entities: List[Dict[str, Any]] = field(default_factory=list)
    is_ambiguous: bool = False
    clarification_questions: List[str] = field(default_factory=list)
    requires_clarification: bool = False


class IntentRecognitionService:
    """
    意图识别服务
    
    基于规则+关键词的财务领域专用NLU，
    支持意图分类、槽位提取、指代消解。
    """
    
    def __init__(self):
        self._init_intent_patterns()
        self._init_entity_patterns()
    
    def _init_intent_patterns(self):
        """初始化意图模式库"""
        self.intent_patterns = {
            "metrics_query": {
                "patterns": [
                    r"(盈利|利润|收益|回报|roe|roa|毛利率|净利率)",
                    r"(偿债|负债|债务|还款|流动比率|速动比率|资产负债率)",
                    r"(营运|周转|存货|应收|运营效率)",
                    r"(成长|增长|同比|环比|增速|发展能力)",
                    r"(现金流|现金流量|经营活动|投资活动)",
                    r"(指标|比率|财务指标|分析指标)",
                    r"(怎么样|如何|情况|状况|水平)",
                ],
                "slots": ["metric_category", "company", "period"],
                "description": "财务指标查询"
            },
            "articulation_check": {
                "patterns": [
                    r"(勾稽|校验|对不对|有没有问题|冲不冲|平不平)",
                    r"(冲突|异常|数据质量|报表质量)",
                    r"(检查|核查|验证|核对)",
                    r"(错了|不对|有问题)",
                ],
                "slots": ["check_type", "scope"],
                "description": "勾稽关系校验"
            },
            "report_generation": {
                "patterns": [
                    r"(生成报告|出报告|写报告|制作报告)",
                    r"(导出|下载|word|pdf|excel)",
                    r"(完整报告|分析报告|财务报告)",
                    r"(给我.*报告|帮我.*生成.*报告)",
                ],
                "slots": ["report_type", "format", "scope"],
                "description": "生成财务报告"
            },
            "risk_analysis": {
                "patterns": [
                    r"(风险|危险|预警|风险分析|风险评估)",
                    r"(有什么风险|风险大吗|风险程度)",
                    r"(经营风险|财务风险|偿债风险)",
                ],
                "slots": ["risk_type", "scope"],
                "description": "风险分析"
            },
            "data_exploration": {
                "patterns": [
                    r"(查看|查询|找一下|看看|显示)",
                    r"(多少|数值|金额|数据)",
                    r"(明细|详情|具体数据)",
                    r"(列表|清单)",
                ],
                "slots": ["data_type", "filter", "period"],
                "description": "数据探查"
            },
            "comparison_analysis": {
                "patterns": [
                    r"(对比|比较|相比|差异|差别)",
                    r"(横向|纵向|同比|环比)",
                    r"(哪个好|哪个强|排名)",
                ],
                "slots": ["compare_targets", "compare_metrics"],
                "description": "对比分析"
            },
            "trend_analysis": {
                "patterns": [
                    r"(趋势|走势|变化|变动)",
                    r"(上升|下降|增长|减少)",
                    r"(历史|过去|历年)",
                ],
                "slots": ["metric", "time_range"],
                "description": "趋势分析"
            },
            "explanation_help": {
                "patterns": [
                    r"(什么是|是什么意思|解释一下|怎么理解)",
                    r"(为什么|原因|怎么回事)",
                    r"(怎么算|计算公式|计算方法)",
                    r"(帮助|怎么用|使用方法)",
                ],
                "slots": ["concept", "topic"],
                "description": "概念解释与帮助"
            },
            "task_progress": {
                "patterns": [
                    r"(进度|好了吗|完成了吗|处理完了吗)",
                    r"(状态|到哪一步了|怎么样了)",
                    r"(还要多久|什么时候好)",
                ],
                "slots": ["task_id"],
                "description": "任务进度查询"
            },
            "conversation_management": {
                "patterns": [
                    r"(新对话|新建对话|开一个新的)",
                    r"(清空|重来|重新开始)",
                    r"(历史记录|之前的对话)",
                ],
                "slots": ["action"],
                "description": "对话管理"
            },
        }
        
        self.metric_category_keywords = {
            "profitability": ["盈利", "利润", "毛利", "净利", "收益", "回报", "roe", "roa", "毛利率", "净利率"],
            "solvency": ["偿债", "负债", "债务", "流动比率", "速动比率", "资产负债率", "还款"],
            "operation": ["营运", "运营", "周转", "存货", "应收", "效率"],
            "growth": ["成长", "增长", "同比", "环比", "增速", "发展"],
            "cashflow": ["现金流", "现金流量", "经营活动", "投资活动", "筹资"],
        }
        
        self.report_type_keywords = {
            "standard": ["标准", "普通", "常规"],
            "detailed": ["详细", "详尽", "全面", "完整"],
            "brief": ["简要", "简洁", "简短", "概要"],
            "risk": ["风险", "风险分析"],
        }
    
    def _init_entity_patterns(self):
        """初始化实体识别模式"""
        self.entity_patterns = {
            "period": [
                (r"(\d{4})\s*年", "year"),
                (r"(\d{4})\s*年度", "year"),
                (r"第一季|一季度|Q1", "q1"),
                (r"第二季|二季度|Q2", "q2"),
                (r"第三季|三季度|Q3", "q3"),
                (r"第四季|四季度|Q4|年报", "q4"),
                (r"上半年|半年", "h1"),
                (r"下半年", "h2"),
            ],
            "company": [
                (r"([\u4e00-\u9fa5]+公司)", "company_name"),
                (r"([\u4e00-\u9fa5]+有限责任公司)", "company_full"),
                (r"([\u4e00-\u9fa5]+集团)", "company_group"),
            ],
            "metric_name": [
                (r"(资产负债率)", "debt_ratio"),
                (r"(流动比率)", "current_ratio"),
                (r"(速动比率)", "quick_ratio"),
                (r"(毛利率)", "gross_margin"),
                (r"(净利率)", "net_margin"),
                (r"(净资产收益率|roe)", "roe"),
                (r"(总资产收益率|roa)", "roa"),
                (r"(存货周转率)", "inventory_turnover"),
                (r"(应收账款周转率)", "ar_turnover"),
                (r"(营收增长率|收入增长率)", "revenue_growth"),
                (r"(净利润增长率)", "profit_growth"),
            ],
        }
    
    def recognize_intent(self, text: str, context: Optional[List[Dict[str, Any]]] = None) -> IntentResult:
        """
        识别用户输入的意图
        
        Args:
            text: 用户输入文本
            context: 对话上下文（用于指代消解）
            
        Returns:
            IntentResult 意图识别结果
        """
        text_lower = text.lower().strip()
        
        if not text_lower:
            return IntentResult(intent="unknown", confidence=0.0)
        
        intent_scores: Dict[str, float] = {}
        
        for intent, config in self.intent_patterns.items():
            score = 0.0
            for pattern in config["patterns"]:
                if re.search(pattern, text_lower):
                    score += 0.25
            
            if score > 0:
                intent_scores[intent] = min(score, 1.0)
        
        if intent_scores:
            best_intent = max(intent_scores, key=intent_scores.get)
            best_score = intent_scores[best_intent]
        else:
            best_intent = "general_inquiry"
            best_score = 0.3
        
        slots = self._extract_slots(text_lower, best_intent)
        entities = self._extract_entities(text_lower)
        
        is_ambiguous, clarification_questions = self._check_ambiguity(
            text_lower, best_intent, slots, context
        )
        
        result = IntentResult(
            intent=best_intent,
            confidence=best_score,
            slots=slots,
            entities=entities,
            is_ambiguous=is_ambiguous,
            clarification_questions=clarification_questions,
            requires_clarification=len(clarification_questions) > 0
        )
        
        logger.debug(
            f"[IntentRecognition] 意图识别: '{text[:30]}...' → "
            f"{best_intent} (置信度: {best_score:.2f}, "
            f"需澄清: {result.requires_clarification})"
        )
        
        return result
    
    def _extract_slots(self, text: str, intent: str) -> Dict[str, Any]:
        """提取槽位信息"""
        slots = {}
        
        if intent in ("metrics_query", "risk_analysis"):
            for category, keywords in self.metric_category_keywords.items():
                for kw in keywords:
                    if kw in text:
                        slots["metric_category"] = category
                        break
                if "metric_category" in slots:
                    break
        
        if intent == "report_generation":
            for report_type, keywords in self.report_type_keywords.items():
                for kw in keywords:
                    if kw in text:
                        slots["report_type"] = report_type
                        break
                if "report_type" in slots:
                    break
            
            if "word" in text or "docx" in text:
                slots["format"] = "word"
            elif "pdf" in text:
                slots["format"] = "pdf"
            elif "excel" in text or "xlsx" in text:
                slots["format"] = "excel"
            elif "html" in text:
                slots["format"] = "html"
        
        for pattern, period_type in self.entity_patterns["period"]:
            match = re.search(pattern, text)
            if match:
                slots["period"] = period_type
                if match.groups():
                    slots["period_value"] = match.group(1)
                break
        
        return slots
    
    def _extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """提取实体"""
        entities = []
        
        for entity_type, patterns in self.entity_patterns.items():
            for pattern, subtype in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    entities.append({
                        "type": entity_type,
                        "subtype": subtype,
                        "value": match.group(0),
                        "start": match.start(),
                        "end": match.end()
                    })
        
        return entities
    
    def _check_ambiguity(self, text: str, intent: str, slots: Dict[str, Any],
                         context: Optional[List[Dict[str, Any]]] = None) -> Tuple[bool, List[str]]:
        """
        检查问题是否模糊，是否需要澄清
        
        Returns:
            (是否模糊, 澄清问题列表)
        """
        questions = []
        
        text_len = len(text.strip())
        if text_len < 3:
            questions.append("请问您具体想了解哪方面的财务信息呢？")
            return True, questions
        
        is_short_query = text_len < 10 and not any(
            kw in text for kw in ["分析", "检查", "生成", "对比"]
        )
        
        if is_short_query and intent in ("metrics_query", "risk_analysis"):
            if "metric_category" not in slots:
                questions.append("请问您想了解哪类指标？比如盈利能力、偿债能力、营运能力等。")
        
        if intent == "report_generation" and "report_type" not in slots:
            if len(text) < 15:
                questions.append("请问您需要什么类型的报告？标准报告、详细报告还是简要报告？")
        
        has_reference = any(
            ref in text for ref in ["这个", "那个", "它", "这", "那", "刚才", "之前"]
        )
        
        if has_reference and context:
            resolved = self._resolve_reference(text, context)
            if not resolved:
                questions.append("请问您指的是哪个指标/哪份报告呢？")
        
        if intent == "articulation_check":
            if len(text) < 8 and "全部" not in text and "全面" not in text:
                pass
        
        is_ambiguous = len(questions) > 0
        return is_ambiguous, questions
    
    def _resolve_reference(self, text: str, context: List[Dict[str, Any]]) -> Optional[str]:
        """
        尝试消解指代
        
        Args:
            text: 当前输入
            context: 对话上下文
            
        Returns:
            消解后的文本，无法消解返回 None
        """
        if not context:
            return None
        
        last_assistant_msg = None
        for msg in reversed(context):
            if msg.get("role") == "assistant":
                last_assistant_msg = msg.get("content", "")
                break
        
        if not last_assistant_msg:
            return None
        
        if "这个指标" in text or "这个" in text:
            metric_patterns = [
                r"(资产负债率)", r"(流动比率)", r"(速动比率)",
                r"(毛利率)", r"(净利率)", r"(净资产收益率)",
                r"(存货周转率)", r"(应收账款周转率)",
            ]
            for pattern in metric_patterns:
                match = re.search(pattern, last_assistant_msg)
                if match:
                    return text.replace("这个指标", match.group(1)).replace("这个", match.group(1))
        
        return None
    
    def get_intent_description(self, intent: str) -> str:
        """获取意图的中文描述"""
        if intent in self.intent_patterns:
            return self.intent_patterns[intent]["description"]
        return "通用查询"


class DialogueRepairService:
    """
    对话修复服务
    
    当用户输入信息不足时，主动追问以获取必要信息，
    确保对话能够顺利进行，避免误解。
    """
    
    def __init__(self):
        self.intent_service = IntentRecognitionService()
        
        self.clarification_templates = {
            "missing_task": [
                "请问您要分析哪份报表呢？可以上传文件或告诉我任务ID。",
                "请提供一下需要分析的报表文件，我来帮您看看。",
            ],
            "missing_metric_category": [
                "请问您具体想了解哪方面的情况？比如盈利能力、偿债能力还是运营效率？",
                "您对哪类财务指标比较感兴趣？我可以帮您深入分析。",
            ],
            "missing_report_type": [
                "请问您需要什么类型的报告？\n\n可选：\n- 📄 标准报告（9大章节，全面分析）\n- 📑 详细报告（深度分析+数据明细）\n- 📋 简要报告（核心结论+关键指标）",
            ],
            "unclear_reference": [
                "请问您指的是哪个指标/项目呢？可以再具体说明一下吗？",
                "我不太确定您说的是哪个，可以再明确一下吗？",
            ],
            "too_vague": [
                "我理解您想了解财务情况，能再具体说说您关注哪方面吗？\n\n比如：\n• 盈利能力怎么样？\n• 有没有风险？\n• 报表数据对不对？",
                "您可以说得更具体一些吗？比如想看某类指标、检查数据质量，还是生成分析报告？",
            ],
        }
    
    def analyze_and_repair(self, user_input: str, context: Optional[List[Dict[str, Any]]] = None,
                           has_task: bool = False) -> Dict[str, Any]:
        """
        分析用户输入并判断是否需要对话修复
        
        Args:
            user_input: 用户输入
            context: 对话上下文
            has_task: 当前对话是否有关联任务
            
        Returns:
            {
                "needs_repair": bool,
                "repair_type": str,
                "clarification_question": str,
                "intent_result": IntentResult,
                "suggested_actions": List[str]
            }
        """
        intent_result = self.intent_service.recognize_intent(user_input, context)
        
        needs_repair = False
        repair_type = "none"
        clarification_question = ""
        suggested_actions = []
        
        if intent_result.requires_clarification:
            needs_repair = True
            repair_type = "ambiguous_intent"
            clarification_question = intent_result.clarification_questions[0]
        else:
            needs_task_intents = [
                "metrics_query", "articulation_check", "report_generation",
                "risk_analysis", "data_exploration", "comparison_analysis", "trend_analysis"
            ]
            
            if intent_result.intent in needs_task_intents and not has_task:
                needs_repair = True
                repair_type = "missing_task"
                clarification_question = self._get_template("missing_task")
        
        if not needs_repair and intent_result.confidence < 0.3:
            if len(user_input.strip()) < 5:
                needs_repair = True
                repair_type = "too_vague"
                clarification_question = self._get_template("too_vague")
                suggested_actions = [
                    "分析盈利能力",
                    "检查数据质量",
                    "生成分析报告",
                    "查看财务风险"
                ]
        
        return {
            "needs_repair": needs_repair,
            "repair_type": repair_type,
            "clarification_question": clarification_question,
            "intent_result": {
                "intent": intent_result.intent,
                "confidence": intent_result.confidence,
                "slots": intent_result.slots,
                "description": self.intent_service.get_intent_description(intent_result.intent)
            },
            "suggested_actions": suggested_actions
        }
    
    def _get_template(self, template_type: str) -> str:
        """获取澄清模板"""
        templates = self.clarification_templates.get(template_type, ["请再具体说明一下好吗？"])
        import random
        return random.choice(templates)
    
    def generate_followup_questions(self, intent: str, slots: Dict[str, Any]) -> List[str]:
        """
        基于当前意图生成推荐追问问题
        
        Args:
            intent: 意图
            slots: 已提取的槽位
            
        Returns:
            推荐问题列表
        """
        followups = []
        
        if intent == "metrics_query":
            category = slots.get("metric_category", "")
            if category == "profitability":
                followups = [
                    "毛利率是多少？",
                    "净资产收益率怎么样？",
                    "盈利质量如何？",
                ]
            elif category == "solvency":
                followups = [
                    "资产负债率高不高？",
                    "流动比率是否健康？",
                    "短期偿债能力怎么样？",
                ]
            elif not category:
                followups = [
                    "看看盈利能力",
                    "分析偿债能力",
                    "检查运营效率",
                    "评估成长能力",
                ]
        
        elif intent == "articulation_check":
            followups = [
                "有哪些勾稽关系没通过？",
                "数据质量怎么样？",
                "冲突项有多少？",
            ]
        
        elif intent == "risk_analysis":
            followups = [
                "主要风险有哪些？",
                "风险等级是多少？",
                "偿债风险大吗？",
            ]
        
        elif intent == "report_generation":
            followups = [
                "生成标准报告",
                "生成详细报告",
                "生成简要报告",
            ]
        
        return followups[:4]


_intent_service: Optional[IntentRecognitionService] = None
_dialogue_repair_service: Optional[DialogueRepairService] = None


def get_intent_service() -> IntentRecognitionService:
    """获取意图识别服务单例"""
    global _intent_service
    if _intent_service is None:
        _intent_service = IntentRecognitionService()
    return _intent_service


def get_dialogue_repair_service() -> DialogueRepairService:
    """获取对话修复服务单例"""
    global _dialogue_repair_service
    if _dialogue_repair_service is None:
        _dialogue_repair_service = DialogueRepairService()
    return _dialogue_repair_service
