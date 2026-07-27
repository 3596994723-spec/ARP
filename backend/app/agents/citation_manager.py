"""
引用管理器 - AI回答可信度保障

统一管理数据溯源引用标注，确保AI回答中的数据都有来源可查。
"""
import re
import json
import hashlib
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class CitationItem:
    """单条引用数据"""
    citation_id: int  # 引用ID（自增序号）
    citation_no: str  # 引用编号（如 [1], [2]）
    source_type: str  # 来源类型：financial_item / metric / report / rag / calculation
    source_name: str  # 来源名称（报表名/指标名等）
    source_detail: str  # 来源详情（单元格位置/科目名称等）
    original_value: Optional[str]  # 原始数值
    confidence: str = "high"  # 可信度：high / medium / low
    cell_address: Optional[str] = None  # 单元格地址（如 "Sheet1!A1"）
    task_id: Optional[int] = None  # 关联的任务ID
    extra: Dict[str, Any] = field(default_factory=dict)  # 额外信息


class CitationManager:
    """
    引用管理器
    
    功能：
    1. 收集工具调用结果，自动生成引用条目
    2. 为AI回答中的数值添加引用标注
    3. 计算回答的整体可信度
    4. 检测无引用的可疑数值
    """
    
    def __init__(self):
        self.citations: List[CitationItem] = []
        self._citation_counter = 0
        self._value_to_citation: Dict[str, CitationItem] = {}  # 数值到引用的映射
    
    def add_citation(
        self,
        source_type: str,
        source_name: str,
        source_detail: str = "",
        original_value: Optional[str] = None,
        confidence: str = "high",
        cell_address: Optional[str] = None,
        task_id: Optional[int] = None,
        extra: Optional[Dict[str, Any]] = None
    ) -> CitationItem:
        """
        添加一条引用
        
        Args:
            source_type: 来源类型
            source_name: 来源名称
            source_detail: 来源详情
            original_value: 原始数值
            confidence: 可信度
            cell_address: 单元格地址
            task_id: 任务ID
            extra: 额外信息
            
        Returns:
            CitationItem 引用对象
        """
        self._citation_counter += 1
        citation = CitationItem(
            citation_id=self._citation_counter,
            citation_no=f"[{self._citation_counter}]",
            source_type=source_type,
            source_name=source_name,
            source_detail=source_detail,
            original_value=original_value,
            confidence=confidence,
            cell_address=cell_address,
            task_id=task_id,
            extra=extra or {}
        )
        self.citations.append(citation)
        
        # 如果有数值，建立数值到引用的映射
        if original_value:
            self._value_to_citation[original_value] = citation
            # 也存一个不带逗号的版本，便于匹配
            clean_value = original_value.replace(",", "").replace(" ", "")
            if clean_value != original_value:
                self._value_to_citation[clean_value] = citation
        
        return citation
    
    def add_from_tool_result(
        self,
        tool_name: str,
        tool_result: Any,
        task_id: Optional[int] = None
    ) -> List[CitationItem]:
        """
        从工具调用结果自动生成引用
        
        Args:
            tool_name: 工具名称
            tool_result: 工具返回结果
            task_id: 任务ID
            
        Returns:
            新增的引用列表
        """
        new_citations = []
        
        if not tool_result:
            return new_citations
        
        try:
            if isinstance(tool_result, str):
                result_data = json.loads(tool_result) if tool_result.startswith("{") else {}
            elif isinstance(tool_result, dict):
                result_data = tool_result
            else:
                result_data = {}
        except (json.JSONDecodeError, TypeError):
            result_data = {}
        
        # 根据不同工具类型处理
        if "metrics" in tool_name.lower() or "指标" in str(tool_name):
            new_citations = self._parse_metric_result(result_data, task_id)
        elif "item" in tool_name.lower() or "科目" in str(tool_name) or "明细" in str(tool_name):
            new_citations = self._parse_item_result(result_data, task_id)
        elif "report" in tool_name.lower() or "报告" in str(tool_name):
            new_citations = self._parse_report_result(result_data, task_id)
        elif "conflict" in tool_name.lower() or "勾稽" in str(tool_name):
            new_citations = self._parse_conflict_result(result_data, task_id)
        else:
            # 通用处理
            new_citations = self._parse_generic_result(result_data, tool_name, task_id)
        
        return new_citations
    
    def _parse_metric_result(self, data: Dict, task_id: Optional[int]) -> List[CitationItem]:
        """解析指标计算结果"""
        citations = []
        if not data:
            return citations
        
        # 处理指标列表
        items = []
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, list):
                    items = value
                    break
        
        for item in items[:10]:  # 最多取10个，避免过多
            if isinstance(item, dict):
                metric_name = item.get("metric_name") or item.get("name") or item.get("code", "")
                metric_value = str(item.get("value") or item.get("metric_value", ""))
                if metric_name and metric_value:
                    cit = self.add_citation(
                        source_type="metric",
                        source_name=metric_name,
                        source_detail=item.get("category", "财务指标"),
                        original_value=metric_value,
                        confidence="high",
                        task_id=task_id,
                        extra={"unit": item.get("unit", ""), "trend": item.get("trend", "")}
                    )
                    citations.append(cit)
        
        return citations
    
    def _parse_item_result(self, data: Dict, task_id: Optional[int]) -> List[CitationItem]:
        """解析财务科目明细结果"""
        citations = []
        items = data.get("items", data) if isinstance(data, dict) else data
        
        if isinstance(items, list):
            for item in items[:10]:
                if isinstance(item, dict):
                    item_name = item.get("item_name") or item.get("name", "")
                    item_value = str(item.get("value") or item.get("ending_balance", ""))
                    statement = item.get("statement_type") or item.get("statement", "")
                    cell = item.get("cell_address")
                    if item_name and item_value:
                        cit = self.add_citation(
                            source_type="financial_item",
                            source_name=item_name,
                            source_detail=statement or "财务报表",
                            original_value=item_value,
                            confidence="high",
                            cell_address=cell,
                            task_id=task_id
                        )
                        citations.append(cit)
        
        return citations
    
    def _parse_report_result(self, data: Dict, task_id: Optional[int]) -> List[CitationItem]:
        """解析报告结果"""
        citations = []
        if isinstance(data, dict):
            report_title = data.get("report_title") or data.get("title", "分析报告")
            cit = self.add_citation(
                source_type="report",
                source_name=report_title,
                source_detail="财务分析报告",
                original_value=None,
                confidence="medium",
                task_id=task_id
            )
            citations.append(cit)
        return citations
    
    def _parse_conflict_result(self, data: Dict, task_id: Optional[int]) -> List[CitationItem]:
        """解析勾稽冲突结果"""
        citations = []
        items = data.get("conflicts", data) if isinstance(data, dict) else data
        if isinstance(items, list):
            for i, item in enumerate(items[:5]):
                if isinstance(item, dict):
                    rule = item.get("rule_name") or item.get("name", f"勾稽规则{i+1}")
                    cit = self.add_citation(
                        source_type="calculation",
                        source_name=rule,
                        source_detail="勾稽关系校验",
                        original_value=str(item.get("status", "")),
                        confidence="high",
                        task_id=task_id
                    )
                    citations.append(cit)
        return citations
    
    def _parse_generic_result(self, data: Dict, tool_name: str, task_id: Optional[int]) -> List[CitationItem]:
        """通用结果解析"""
        citations = []
        if isinstance(data, dict) and data:
            # 尝试提取数值
            for key, value in list(data.items())[:5]:
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    cit = self.add_citation(
                        source_type="calculation",
                        source_name=str(key),
                        source_detail=tool_name,
                        original_value=str(value),
                        confidence="medium",
                        task_id=task_id
                    )
                    citations.append(cit)
        return citations
    
    def add_citations_to_text(self, text: str) -> str:
        """
        为文本中的数值添加引用标注
        
        尝试匹配文本中的数值，自动添加 [n] 引用标记。
        
        Args:
            text: 原始文本
            
        Returns:
            添加了引用标注的文本
        """
        if not self.citations or not text:
            return text
        
        result = text
        added_citations = set()
        
        # 按数值长度倒序匹配（优先匹配长的数值）
        sorted_values = sorted(
            self._value_to_citation.keys(),
            key=len,
            reverse=True
        )
        
        for value in sorted_values:
            if len(value) < 2:  # 太短的数值不匹配，避免误匹配
                continue
            
            cit = self._value_to_citation[value]
            
            # 查找文本中的数值（考虑可能的格式差异）
            # 转义特殊字符
            escaped_value = re.escape(value)
            
            # 匹配模式：数值前后不是数字或字母
            pattern = rf'(?<![a-zA-Z0-9]){escaped_value}(?![a-zA-Z0-9])'
            
            def replace_match(match):
                added_citations.add(cit.citation_id)
                return f"{match.group(0)} {cit.citation_no}"
            
            result = re.sub(pattern, replace_match, result, count=1)  # 每个数值只标一次
        
        return result
    
    def calculate_confidence(self) -> Dict[str, Any]:
        """
        计算整体可信度
        
        Returns:
            可信度评估结果
        """
        if not self.citations:
            return {
                "level": "low",
                "score": 0,
                "label": "无数据来源",
                "description": "回答中没有引用任何报表数据，请谨慎参考"
            }
        
        high_count = sum(1 for c in self.citations if c.confidence == "high")
        medium_count = sum(1 for c in self.citations if c.confidence == "medium")
        low_count = sum(1 for c in self.citations if c.confidence == "low")
        total = len(self.citations)
        
        # 计算可信度分数（高=1分，中=0.6分，低=0.2分）
        score = (high_count * 1 + medium_count * 0.6 + low_count * 0.2) / total * 100
        
        if score >= 80:
            level = "high"
            label = "高可信度"
            description = "数据主要来源于报表原始数据，可信度高"
        elif score >= 50:
            level = "medium"
            label = "中可信度"
            description = "部分数据为AI推导，建议结合原始数据参考"
        else:
            level = "low"
            label = "低可信度"
            description = "以AI分析推理为主，数据准确性需谨慎判断"
        
        return {
            "level": level,
            "score": round(score, 1),
            "label": label,
            "description": description,
            "high_count": high_count,
            "medium_count": medium_count,
            "low_count": low_count,
            "total_citations": total
        }
    
    def detect_unverified_claims(self, text: str) -> List[Dict[str, Any]]:
        """
        检测文本中未经验证的声明
        
        查找包含数值但没有引用的可疑内容。
        
        Args:
            text: 待检测文本
            
        Returns:
            可疑内容列表
        """
        suspicious = []
        
        if not text:
            return suspicious
        
        # 查找所有数字模式
        number_pattern = r'\d+\.?\d*[%万亿]?'
        numbers = re.findall(number_pattern, text)
        
        for num in numbers:
            if len(num) < 2:
                continue
            
            # 检查是否有引用标注
            # 数字后是否有 [n] 格式的引用
            idx = text.find(num)
            after = text[idx + len(num):idx + len(num) + 10]
            
            has_citation = bool(re.match(r'\s*\[\d+\]', after))
            
            if not has_citation and not num.endswith('%') and len(num) >= 3:
                # 提取上下文
                start = max(0, idx - 20)
                end = min(len(text), idx + len(num) + 20)
                context = text[start:end]
                
                suspicious.append({
                    "value": num,
                    "position": idx,
                    "context": context,
                    "reason": "数值缺少引用来源"
                })
        
        return suspicious
    
    def to_list(self) -> List[Dict[str, Any]]:
        """转换为字典列表（用于序列化）"""
        return [asdict(c) for c in self.citations]
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_list(), ensure_ascii=False)
    
    @classmethod
    def from_list(cls, data: List[Dict[str, Any]]) -> "CitationManager":
        """从字典列表创建CitationManager"""
        manager = cls()
        for item in data:
            cit = CitationItem(**item)
            manager.citations.append(cit)
            manager._citation_counter = max(manager._citation_counter, cit.citation_id)
            if cit.original_value:
                manager._value_to_citation[cit.original_value] = cit
        return manager


# 全局单例
_citation_manager_instance = None


def get_citation_manager() -> CitationManager:
    """获取引用管理器单例"""
    global _citation_manager_instance
    if _citation_manager_instance is None:
        _citation_manager_instance = CitationManager()
    return _citation_manager_instance
