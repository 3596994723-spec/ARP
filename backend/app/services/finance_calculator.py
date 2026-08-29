"""
审报通 - 财务指标计算引擎

基于解析后的财务数据，计算六大类共30+财务指标，
并进行健康度评估。

指标分类：
1. 偿债能力（6个）：流动比率、速动比率、现金比率、资产负债率、产权比率、利息保障倍数
2. 盈利能力（7个）：毛利率、净利率、ROE、ROA、营业利润率、成本费用利润率、每股收益
3. 营运效率（5个）：应收账款周转率、存货周转率、总资产周转率、固定资产周转率、营业周期
4. 成长能力（5个）：营收增长率、净利润增长率、总资产增长率、净资产增长率、营业利润增长率
5. 现金流（4个）：经营现金流比率、现金到期债务比、现金销售比率、全部资产现金回收率
6. 债务结构（5个）：流动负债占比、非流动负债占比、权益乘数、权益比率、长期资本负债率
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Callable

from app.services.finance_parser import ParsedItem, ParsedStatement

logger = logging.getLogger(__name__)


# ============================================================================
# 数据结构定义
# ============================================================================

@dataclass
class CalculatedMetric:
    """
    计算后的财务指标

    Attributes:
        metric_code: 指标编码
        metric_name: 指标名称
        metric_category: 指标分类（中文名）
        category_key: 指标分类键（英文名）
        metric_value: 指标值
        metric_unit: 单位
        health_score: 健康度评分 0-100
        health_status: 健康状态 excellent/good/normal/warning/poor
        calculation_formula: 计算公式
        source_items: 参与计算的科目列表
        previous_value: 上期值
        yoy_change: 同比变化（百分比）
        is_key_metric: 是否核心指标
        calculation_order: 计算顺序
    """
    metric_code: str
    metric_name: str
    metric_category: str
    metric_value: Optional[float]
    metric_unit: str
    category_key: str = ""
    health_score: float = 0.0
    health_status: str = "unknown"
    calculation_formula: str = ""
    source_items: List[str] = field(default_factory=list)
    previous_value: Optional[float] = None
    yoy_change: Optional[float] = None
    is_key_metric: bool = False
    calculation_order: int = 0
    error_message: str = ""


@dataclass
class CalculationResult:
    """
    指标计算结果

    Attributes:
        metrics: 计算出的所有指标
        total_metrics: 指标总数
        composite_score: 综合评分
        category_scores: 各分类评分
        success: 是否计算成功
        error_message: 错误信息
    """
    metrics: List[CalculatedMetric] = field(default_factory=list)
    total_metrics: int = 0
    composite_score: float = 0.0
    composite_grade: str = "unknown"
    category_scores: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    success: bool = True
    error_message: str = ""


# ============================================================================
# 财务数据访问辅助类
# ============================================================================

class FinancialDataProvider:
    """
    财务数据提供者

    从解析后的报表中统一获取科目数值，支持从多张报表中取值。
    """

    def __init__(self, statements: List[ParsedStatement]):
        self._statements = statements
        self._items_by_type: Dict[str, List[ParsedItem]] = {}
        self._build_index()

    def _build_index(self) -> None:
        """构建按报表类型分类的科目索引"""
        for stmt in self._statements:
            if stmt.statement_type not in self._items_by_type:
                self._items_by_type[stmt.statement_type] = []
            self._items_by_type[stmt.statement_type].extend(stmt.items)

    def get_value(self, statement_type: str, subject_name: str) -> Optional[float]:
        """
        获取指定科目的本期值

        Args:
            statement_type: 报表类型
            subject_name: 标准科目名称

        Returns:
            科目数值，找不到返回None
        """
        items = self._items_by_type.get(statement_type, [])
        for item in items:
            if item.subject_name == subject_name:
                return item.value
        return None

    def get_previous_value(self, statement_type: str, subject_name: str) -> Optional[float]:
        """
        获取指定科目的上期值

        Args:
            statement_type: 报表类型
            subject_name: 标准科目名称

        Returns:
            上期数值，找不到返回None
        """
        items = self._items_by_type.get(statement_type, [])
        for item in items:
            if item.subject_name == subject_name:
                return item.previous_value
        return None

    def has_statement(self, statement_type: str) -> bool:
        """判断是否有指定类型的报表"""
        return statement_type in self._items_by_type and len(self._items_by_type[statement_type]) > 0

    def get_items(self, statement_type: str) -> List[ParsedItem]:
        """获取指定报表类型的所有科目"""
        return self._items_by_type.get(statement_type, [])


# 简写
BS = "balance_sheet"
IS = "income_statement"
CF = "cash_flow_statement"


# ============================================================================
# 健康度评分规则
# ============================================================================

def _score_current_ratio(value: float) -> Tuple[float, str]:
    """流动比率评分：最佳2.0左右，过高过低都减分"""
    if value <= 0:
        return 10, "poor"
    if value < 1.0:
        score = 10 + value * 30  # 10-40
    elif value < 1.5:
        score = 40 + (value - 1.0) * 60  # 40-70
    elif value <= 2.5:
        # 最佳区间 1.5-2.5
        score = 85 + (1.0 - abs(value - 2.0) / 1.0) * 15  # 85-100
    elif value <= 3.5:
        score = 85 - (value - 2.5) * 15  # 85-70
    else:
        score = max(50, 70 - (value - 3.5) * 5)
    return _grade_from_score(score)


def _score_quick_ratio(value: float) -> Tuple[float, str]:
    """速动比率评分：最佳1.0左右"""
    if value <= 0:
        return 10, "poor"
    if value < 0.5:
        score = 20 + value * 60  # 20-50
    elif value < 0.8:
        score = 50 + (value - 0.5) / 0.3 * 25  # 50-75
    elif value <= 1.5:
        score = 85 + (1.0 - abs(value - 1.0) / 0.7) * 15  # 75-100
    elif value <= 2.5:
        score = 85 - (value - 1.5) * 15  # 85-70
    else:
        score = max(55, 70 - (value - 2.5) * 3)
    return _grade_from_score(score)


def _score_cash_ratio(value: float) -> Tuple[float, str]:
    """现金比率评分：最佳0.3-0.5"""
    if value <= 0:
        return 15, "poor"
    if value < 0.1:
        score = 20 + value * 200  # 20-40
    elif value < 0.2:
        score = 40 + (value - 0.1) / 0.1 * 30  # 40-70
    elif value <= 0.6:
        score = 80 + (1.0 - abs(value - 0.4) / 0.4) * 20  # 80-100
    elif value <= 1.0:
        score = 80 - (value - 0.6) / 0.4 * 15  # 80-65
    else:
        score = max(50, 65 - (value - 1.0) * 10)
    return _grade_from_score(score)


def _score_debt_ratio(value: float) -> Tuple[float, str]:
    """资产负债率评分：越低越好（债权人角度），但适度杠杆更好（股东角度），最佳40%-60%"""
    pct = value * 100 if value < 1 else value
    if pct >= 100:
        return 5, "poor"
    if pct >= 80:
        score = 10 + (100 - pct) / 20 * 20  # 10-30
    elif pct >= 70:
        score = 30 + (80 - pct) / 10 * 20  # 30-50
    elif pct >= 60:
        score = 50 + (70 - pct) / 10 * 20  # 50-70
    elif pct >= 40:
        score = 85 + (1.0 - abs(pct - 50) / 20) * 15  # 85-100
    elif pct >= 30:
        score = 75 + (40 - pct) / 10 * 10  # 75-85
    elif pct >= 20:
        score = 70 + (30 - pct) / 10 * 5  # 70-75
    else:
        score = max(55, 70 - (20 - pct) * 0.5)
    return _grade_from_score(score)


def _score_equity_ratio(value: float) -> Tuple[float, str]:
    """产权比率评分：越低越好，最佳0.5-1.0"""
    if value <= 0:
        return 90, "good"
    if value < 0.3:
        score = 85 + (0.3 - value) / 0.3 * 10  # 85-95
    elif value <= 1.0:
        score = 75 + (1.0 - value) / 0.7 * 10  # 75-85
    elif value <= 2.0:
        score = 60 + (2.0 - value) * 15  # 60-45... wait no
        score = 45 + (2.0 - value) / 1.0 * 30  # 45-75
    elif value <= 3.0:
        score = 30 + (3.0 - value) * 15  # 30-45
    else:
        score = max(10, 30 - (value - 3.0) * 5)
    return _grade_from_score(score)


def _score_interest_coverage(value: float) -> Tuple[float, str]:
    """利息保障倍数评分：越高越好，>3为优秀"""
    if value <= 1:
        return 15, "poor"
    if value <= 2:
        score = 20 + (value - 1) * 30  # 20-50
    elif value <= 3:
        score = 50 + (value - 2) * 25  # 50-75
    elif value <= 5:
        score = 75 + (value - 3) / 2 * 20  # 75-95
    elif value <= 10:
        score = 95 + (value - 5) / 5 * 5  # 95-100
    else:
        score = min(100, 100 + (value - 10) * 0.2)
    return _grade_from_score(score)


def _score_gross_margin(value: float) -> Tuple[float, str]:
    """毛利率评分：越高越好"""
    pct = value * 100 if value < 1 else value
    if pct <= 0:
        return 10, "poor"
    if pct <= 10:
        score = 15 + pct * 3  # 15-45
    elif pct <= 20:
        score = 45 + (pct - 10) * 3  # 45-75
    elif pct <= 30:
        score = 75 + (pct - 20) * 1.5  # 75-90
    elif pct <= 50:
        score = 90 + (pct - 30) * 0.5  # 90-100
    else:
        score = min(100, 100 + (pct - 50) * 0.1)
    return _grade_from_score(score)


def _score_net_margin(value: float) -> Tuple[float, str]:
    """净利率评分：越高越好"""
    pct = value * 100 if value < 1 else value
    if pct <= 0:
        return 10, "poor"
    if pct <= 5:
        score = 20 + pct * 5  # 20-45
    elif pct <= 10:
        score = 45 + (pct - 5) * 5  # 45-70
    elif pct <= 15:
        score = 70 + (pct - 10) * 3  # 70-85
    elif pct <= 25:
        score = 85 + (pct - 15) * 1.5  # 85-100
    else:
        score = min(100, 100 + (pct - 25) * 0.1)
    return _grade_from_score(score)


def _score_roe(value: float) -> Tuple[float, str]:
    """ROE评分：越高越好"""
    pct = value * 100 if value < 1 and value > 0 else value
    if pct <= 0:
        return 10, "poor"
    if pct <= 5:
        score = 15 + pct * 5  # 15-40
    elif pct <= 10:
        score = 40 + (pct - 5) * 5  # 40-65
    elif pct <= 15:
        score = 65 + (pct - 10) * 4  # 65-85
    elif pct <= 25:
        score = 85 + (pct - 15) * 1.5  # 85-100
    else:
        score = min(100, 100 + (pct - 25) * 0.1)
    return _grade_from_score(score)


def _score_roa(value: float) -> Tuple[float, str]:
    """ROA评分：越高越好"""
    pct = value * 100 if value < 1 and value > 0 else value
    if pct <= 0:
        return 10, "poor"
    if pct <= 3:
        score = 20 + pct * 10  # 20-50
    elif pct <= 8:
        score = 50 + (pct - 3) * 6  # 50-80
    elif pct <= 15:
        score = 80 + (pct - 8) * 2.5  # 80-97.5
    else:
        score = min(100, 97.5 + (pct - 15) * 0.2)
    return _grade_from_score(score)


def _score_operating_margin(value: float) -> Tuple[float, str]:
    """营业利润率评分：越高越好"""
    pct = value * 100 if value < 1 and value > 0 else value
    if pct <= 0:
        return 10, "poor"
    if pct <= 5:
        score = 20 + pct * 5  # 20-45
    elif pct <= 12:
        score = 45 + (pct - 5) * 4  # 45-73
    elif pct <= 20:
        score = 73 + (pct - 12) * 2.5  # 73-93
    else:
        score = min(100, 93 + (pct - 20) * 0.3)
    return _grade_from_score(score)


def _score_cost_profit_margin(value: float) -> Tuple[float, str]:
    """成本费用利润率评分：越高越好"""
    pct = value * 100 if value < 1 and value > 0 else value
    if pct <= 0:
        return 10, "poor"
    if pct <= 5:
        score = 20 + pct * 5  # 20-45
    elif pct <= 15:
        score = 45 + (pct - 5) * 3.5  # 45-80
    elif pct <= 30:
        score = 80 + (pct - 15) * 1.3  # 80-99.5
    else:
        score = min(100, 99.5 + (pct - 30) * 0.05)
    return _grade_from_score(score)


def _score_eps(value: float) -> Tuple[float, str]:
    """每股收益评分：越高越好（相对评分，无绝对值基准）"""
    if value <= 0:
        return 20, "poor"
    if value <= 0.1:
        score = 25 + value * 100  # 25-35
    elif value <= 0.5:
        score = 35 + (value - 0.1) / 0.4 * 30  # 35-65
    elif value <= 1.0:
        score = 65 + (value - 0.5) / 0.5 * 20  # 65-85
    elif value <= 2.0:
        score = 85 + (value - 1.0) * 10  # 85-95
    else:
        score = min(100, 95 + (value - 2.0) * 2)
    return _grade_from_score(score)


def _score_ar_turnover(value: float) -> Tuple[float, str]:
    """应收账款周转率评分：越高越好"""
    if value <= 0:
        return 15, "poor"
    if value <= 2:
        score = 20 + value * 15  # 20-50
    elif value <= 5:
        score = 50 + (value - 2) / 3 * 25  # 50-75
    elif value <= 10:
        score = 75 + (value - 5) / 5 * 15  # 75-90
    elif value <= 20:
        score = 90 + (value - 10) * 1  # 90-100
    else:
        score = min(100, 100 + (value - 20) * 0.1)
    return _grade_from_score(score)


def _score_inventory_turnover(value: float) -> Tuple[float, str]:
    """存货周转率评分：越高越好"""
    if value <= 0:
        return 15, "poor"
    if value <= 2:
        score = 25 + value * 15  # 25-55
    elif value <= 5:
        score = 55 + (value - 2) / 3 * 20  # 55-75
    elif value <= 10:
        score = 75 + (value - 5) / 5 * 15  # 75-90
    elif value <= 15:
        score = 90 + (value - 10) * 2  # 90-100
    else:
        score = min(100, 100 + (value - 15) * 0.1)
    return _grade_from_score(score)


def _score_total_asset_turnover(value: float) -> Tuple[float, str]:
    """总资产周转率评分：越高越好"""
    if value <= 0:
        return 15, "poor"
    if value <= 0.3:
        score = 20 + value * 100  # 20-50
    elif value <= 0.8:
        score = 50 + (value - 0.3) / 0.5 * 30  # 50-80
    elif value <= 1.5:
        score = 80 + (value - 0.8) / 0.7 * 15  # 80-95
    elif value <= 3.0:
        score = 95 + (value - 1.5) / 1.5 * 5  # 95-100
    else:
        score = min(100, 100 + (value - 3.0) * 0.1)
    return _grade_from_score(score)


def _score_fixed_asset_turnover(value: float) -> Tuple[float, str]:
    """固定资产周转率评分：越高越好"""
    if value <= 0:
        return 15, "poor"
    if value <= 1:
        score = 20 + value * 40  # 20-60
    elif value <= 3:
        score = 60 + (value - 1) / 2 * 25  # 60-85
    elif value <= 6:
        score = 85 + (value - 3) / 3 * 10  # 85-95
    else:
        score = min(100, 95 + (value - 6) * 0.5)
    return _grade_from_score(score)


def _score_operating_cycle(value: float) -> Tuple[float, str]:
    """营业周期评分：越短越好，单位天"""
    if value <= 0:
        return 10, "poor"
    if value <= 30:
        score = 95 + (30 - value) / 30 * 5  # 95-100
    elif value <= 60:
        score = 80 + (60 - value) / 30 * 15  # 80-95
    elif value <= 120:
        score = 60 + (120 - value) / 60 * 20  # 60-80
    elif value <= 200:
        score = 40 + (200 - value) / 80 * 20  # 40-60
    else:
        score = max(10, 40 - (value - 200) * 0.2)
    return _grade_from_score(score)


def _score_revenue_growth(value: float) -> Tuple[float, str]:
    """营收增长率评分：越高越好，但过高要警惕"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct < -20:
        return 10, "poor"
    if pct < 0:
        score = 10 + (pct + 20) / 20 * 20  # 10-30
    elif pct < 5:
        score = 30 + pct / 5 * 20  # 30-50
    elif pct < 15:
        score = 50 + (pct - 5) / 10 * 30  # 50-80
    elif pct < 30:
        score = 80 + (pct - 15) / 15 * 15  # 80-95
    elif pct < 50:
        score = 95 + (pct - 30) / 20 * 5  # 95-100
    else:
        # 过高适当减分
        score = max(85, 100 - (pct - 50) * 0.3)
    return _grade_from_score(score)


def _score_net_profit_growth(value: float) -> Tuple[float, str]:
    """净利润增长率评分：越高越好"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct < -30:
        return 5, "poor"
    if pct < 0:
        score = 10 + (pct + 30) / 30 * 20  # 10-30
    elif pct < 10:
        score = 30 + pct / 10 * 30  # 30-60
    elif pct < 25:
        score = 60 + (pct - 10) / 15 * 25  # 60-85
    elif pct < 50:
        score = 85 + (pct - 25) / 25 * 12  # 85-97
    else:
        score = min(100, 97 + (pct - 50) * 0.05)
    return _grade_from_score(score)


def _score_total_asset_growth(value: float) -> Tuple[float, str]:
    """总资产增长率评分：适度增长好"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct < -10:
        return 20, "poor"
    if pct < 0:
        score = 30 + (pct + 10) / 10 * 20  # 30-50
    elif pct < 5:
        score = 50 + pct / 5 * 15  # 50-65
    elif pct < 15:
        score = 65 + (pct - 5) / 10 * 20  # 65-85
    elif pct < 30:
        score = 85 + (pct - 15) / 15 * 10  # 85-95
    else:
        score = max(75, 95 - (pct - 30) * 0.3)
    return _grade_from_score(score)


def _score_equity_growth(value: float) -> Tuple[float, str]:
    """净资产增长率评分：越高越好"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct < -10:
        return 10, "poor"
    if pct < 0:
        score = 20 + (pct + 10) / 10 * 20  # 20-40
    elif pct < 8:
        score = 40 + pct / 8 * 30  # 40-70
    elif pct < 20:
        score = 70 + (pct - 8) / 12 * 20  # 70-90
    elif pct < 40:
        score = 90 + (pct - 20) / 20 * 8  # 90-98
    else:
        score = min(100, 98 + (pct - 40) * 0.1)
    return _grade_from_score(score)


def _score_operating_profit_growth(value: float) -> Tuple[float, str]:
    """营业利润增长率评分：越高越好"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct < -20:
        return 10, "poor"
    if pct < 0:
        score = 15 + (pct + 20) / 20 * 20  # 15-35
    elif pct < 10:
        score = 35 + pct / 10 * 25  # 35-60
    elif pct < 25:
        score = 60 + (pct - 10) / 15 * 25  # 60-85
    elif pct < 50:
        score = 85 + (pct - 25) / 25 * 12  # 85-97
    else:
        score = min(100, 97 + (pct - 50) * 0.05)
    return _grade_from_score(score)


def _score_operating_cash_flow_ratio(value: float) -> Tuple[float, str]:
    """经营现金流比率评分：越高越好"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct <= 0:
        return 15, "poor"
    if pct <= 10:
        score = 20 + pct * 4  # 20-60
    elif pct <= 25:
        score = 60 + (pct - 10) / 15 * 25  # 60-85
    elif pct <= 50:
        score = 85 + (pct - 25) / 25 * 13  # 85-98
    else:
        score = min(100, 98 + (pct - 50) * 0.05)
    return _grade_from_score(score)


def _score_cash_maturity_ratio(value: float) -> Tuple[float, str]:
    """现金到期债务比评分：越高越好"""
    if value <= 0:
        return 15, "poor"
    if value <= 0.5:
        score = 20 + value * 60  # 20-50
    elif value <= 1.0:
        score = 50 + (value - 0.5) * 50  # 50-75
    elif value <= 2.0:
        score = 75 + (value - 1.0) * 15  # 75-90
    elif value <= 4.0:
        score = 90 + (value - 2.0) / 2 * 8  # 90-98
    else:
        score = min(100, 98 + (value - 4.0) * 0.2)
    return _grade_from_score(score)


def _score_cash_sales_ratio(value: float) -> Tuple[float, str]:
    """现金销售比率评分：接近1为最佳"""
    if value <= 0:
        return 20, "poor"
    if value <= 0.5:
        score = 30 + value * 60  # 30-60
    elif value <= 0.8:
        score = 60 + (value - 0.5) / 0.3 * 25  # 60-85
    elif value <= 1.2:
        score = 85 + (1.0 - abs(value - 1.0) / 0.4) * 15  # 85-100
    elif value <= 1.5:
        score = 85 - (value - 1.2) / 0.3 * 10  # 85-75
    else:
        score = max(60, 75 - (value - 1.5) * 5)
    return _grade_from_score(score)


def _score_cash_recovery_ratio(value: float) -> Tuple[float, str]:
    """全部资产现金回收率评分：越高越好"""
    pct = value * 100 if abs(value) < 1 and value != 0 else value
    if pct <= 0:
        return 15, "poor"
    if pct <= 3:
        score = 20 + pct * 10  # 20-50
    elif pct <= 8:
        score = 50 + (pct - 3) / 5 * 25  # 50-75
    elif pct <= 15:
        score = 75 + (pct - 8) / 7 * 15  # 75-90
    elif pct <= 25:
        score = 90 + (pct - 15) / 10 * 8  # 90-98
    else:
        score = min(100, 98 + (pct - 25) * 0.1)
    return _grade_from_score(score)


def _score_current_liab_ratio(value: float) -> Tuple[float, str]:
    """流动负债占比评分：适度为好，过高说明短期偿债压力大"""
    pct = value * 100 if value < 1 else value
    if pct <= 20:
        score = 75 + (20 - pct) / 20 * 5  # 75-80
    elif pct <= 40:
        score = 80 + (40 - pct) / 20 * 15  # 80-95
    elif pct <= 60:
        score = 95 + (1.0 - abs(pct - 50) / 20) * 5  # 90-100
    elif pct <= 75:
        score = 75 + (75 - pct) / 15 * 15  # 75-90
    elif pct <= 90:
        score = 55 + (90 - pct) / 15 * 20  # 55-75
    else:
        score = max(30, 55 - (pct - 90) * 2)
    return _grade_from_score(score)


def _score_noncurrent_liab_ratio(value: float) -> Tuple[float, str]:
    """非流动负债占比评分：适度为好"""
    pct = value * 100 if value < 1 else value
    if pct <= 5:
        score = 60 + (5 - pct) / 5 * 10  # 60-70
    elif pct <= 20:
        score = 70 + (pct - 5) / 15 * 20  # 70-90
    elif pct <= 40:
        score = 90 + (1.0 - abs(pct - 30) / 20) * 10  # 80-100
    elif pct <= 60:
        score = 70 + (60 - pct) / 20 * 10  # 70-80
    else:
        score = max(40, 70 - (pct - 60) * 1)
    return _grade_from_score(score)


def _score_equity_multiplier(value: float) -> Tuple[float, str]:
    """权益乘数评分：适度为好，2左右最佳"""
    if value <= 1:
        return 70, "normal"
    if value <= 1.5:
        score = 75 + (value - 1.0) / 0.5 * 10  # 75-85
    elif value <= 2.5:
        score = 85 + (1.0 - abs(value - 2.0) / 1.0) * 15  # 85-100
    elif value <= 3.5:
        score = 85 - (value - 2.5) * 15  # 85-70
    elif value <= 5.0:
        score = 70 - (value - 3.5) / 1.5 * 25  # 70-45
    else:
        score = max(20, 45 - (value - 5.0) * 5)
    return _grade_from_score(score)


def _score_equity_ratio_debt(value: float) -> Tuple[float, str]:
    """权益比率评分：越高越稳健，适度杠杆也好"""
    pct = value * 100 if value < 1 else value
    if pct <= 20:
        return 25, "poor"
    if pct <= 35:
        score = 30 + (pct - 20) / 15 * 25  # 30-55
    elif pct <= 50:
        score = 55 + (pct - 35) / 15 * 20  # 55-75
    elif pct <= 65:
        score = 75 + (pct - 50) / 15 * 15  # 75-90
    elif pct <= 80:
        score = 90 + (pct - 65) / 15 * 5  # 90-95
    else:
        score = max(85, 95 - (pct - 80) * 0.5)
    return _grade_from_score(score)


def _score_long_term_capital_debt_ratio(value: float) -> Tuple[float, str]:
    """长期资本负债率评分：适度为好"""
    pct = value * 100 if value < 1 else value
    if pct <= 10:
        score = 70 + (10 - pct) / 10 * 5  # 70-75
    elif pct <= 30:
        score = 75 + (pct - 10) / 20 * 20  # 75-95
    elif pct <= 50:
        score = 95 + (1.0 - abs(pct - 40) / 20) * 5  # 90-100
    elif pct <= 70:
        score = 70 + (70 - pct) / 20 * 20  # 70-90
    else:
        score = max(40, 70 - (pct - 70) * 1.5)
    return _grade_from_score(score)


def _grade_from_score(score: float) -> Tuple[float, str]:
    """
    根据分数确定等级

    Returns:
        (分数, 等级)
    """
    score = max(0, min(100, score))
    if score >= 90:
        return score, "excellent"
    elif score >= 75:
        return score, "good"
    elif score >= 60:
        return score, "normal"
    elif score >= 40:
        return score, "warning"
    else:
        return score, "poor"


# ============================================================================
# 指标定义与计算函数
# ============================================================================

@dataclass
class MetricDefinition:
    """指标定义"""
    code: str
    name: str
    category: str
    category_key: str
    unit: str
    is_key: bool
    order: int
    calc_fn: Callable[[FinancialDataProvider], Tuple[Optional[float], str, List[str]]]
    score_fn: Callable[[float], Tuple[float, str]]


def _safe_div(numerator: float, denominator: float) -> Optional[float]:
    """安全除法，分母为0返回None"""
    if denominator is None or numerator is None:
        return None
    if denominator == 0:
        return None
    return numerator / denominator


def _calc_current_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """流动比率 = 流动资产 / 流动负债"""
    ca = data.get_value(BS, "流动资产合计")
    cl = data.get_value(BS, "流动负债合计")
    val = _safe_div(ca, cl) if ca and cl else None
    return val, "流动资产合计 / 流动负债合计", ["流动资产合计", "流动负债合计"]


def _calc_quick_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """速动比率 = (流动资产 - 存货) / 流动负债"""
    ca = data.get_value(BS, "流动资产合计")
    inv = data.get_value(BS, "存货")
    cl = data.get_value(BS, "流动负债合计")
    if ca is None or cl is None or cl == 0:
        return None, "(流动资产合计 - 存货) / 流动负债合计", ["流动资产合计", "存货", "流动负债合计"]
    inv_val = inv if inv is not None else 0
    val = (ca - inv_val) / cl
    return val, "(流动资产合计 - 存货) / 流动负债合计", ["流动资产合计", "存货", "流动负债合计"]


def _calc_cash_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """现金比率 = 货币资金 / 流动负债"""
    cash = data.get_value(BS, "货币资金")
    cl = data.get_value(BS, "流动负债合计")
    val = _safe_div(cash, cl) if cash and cl else None
    return val, "货币资金 / 流动负债合计", ["货币资金", "流动负债合计"]


def _calc_debt_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """资产负债率 = 负债合计 / 资产总计"""
    tl = data.get_value(BS, "负债合计")
    ta = data.get_value(BS, "资产总计")
    val = _safe_div(tl, ta) if tl and ta else None
    return val, "负债合计 / 资产总计", ["负债合计", "资产总计"]


def _calc_equity_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """产权比率 = 负债合计 / 所有者权益合计"""
    tl = data.get_value(BS, "负债合计")
    eq = data.get_value(BS, "所有者权益合计")
    val = _safe_div(tl, eq) if tl and eq else None
    return val, "负债合计 / 所有者权益合计", ["负债合计", "所有者权益合计"]


def _calc_interest_coverage(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """利息保障倍数 = (利润总额 + 利息费用) / 利息费用"""
    ebt = data.get_value(IS, "利润总额")
    interest = data.get_value(IS, "其中：利息费用")
    if interest is None or interest == 0 or ebt is None:
        return None, "(利润总额 + 利息费用) / 利息费用", ["利润总额", "其中：利息费用"]
    val = (ebt + interest) / interest
    return val, "(利润总额 + 利息费用) / 利息费用", ["利润总额", "其中：利息费用"]


def _calc_gross_margin(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """毛利率 = (营业收入 - 营业成本) / 营业收入"""
    rev = data.get_value(IS, "营业收入")
    cost = data.get_value(IS, "营业成本")
    if rev is None or cost is None or rev == 0:
        return None, "(营业收入 - 营业成本) / 营业收入", ["营业收入", "营业成本"]
    val = (rev - cost) / rev
    return val, "(营业收入 - 营业成本) / 营业收入", ["营业收入", "营业成本"]


def _calc_net_margin(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """净利率 = 净利润 / 营业收入"""
    np_ = data.get_value(IS, "净利润")
    rev = data.get_value(IS, "营业收入")
    val = _safe_div(np_, rev) if np_ and rev else None
    return val, "净利润 / 营业收入", ["净利润", "营业收入"]


def _calc_roe(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """ROE = 净利润 / 平均所有者权益"""
    np_ = data.get_value(IS, "净利润")
    eq = data.get_value(BS, "所有者权益合计")
    eq_prev = data.get_previous_value(BS, "所有者权益合计")
    if np_ is None or (eq is None and eq_prev is None):
        return None, "净利润 / 平均所有者权益", ["净利润", "所有者权益合计"]
    avg_eq = eq if eq_prev is None else (eq + eq_prev) / 2
    val = _safe_div(np_, avg_eq)
    return val, "净利润 / 平均所有者权益", ["净利润", "所有者权益合计"]


def _calc_roa(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """ROA = 净利润 / 平均总资产"""
    np_ = data.get_value(IS, "净利润")
    ta = data.get_value(BS, "资产总计")
    ta_prev = data.get_previous_value(BS, "资产总计")
    if np_ is None or (ta is None and ta_prev is None):
        return None, "净利润 / 平均总资产", ["净利润", "资产总计"]
    avg_ta = ta if ta_prev is None else (ta + ta_prev) / 2
    val = _safe_div(np_, avg_ta)
    return val, "净利润 / 平均总资产", ["净利润", "资产总计"]


def _calc_operating_margin(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """营业利润率 = 营业利润 / 营业收入"""
    op = data.get_value(IS, "营业利润")
    rev = data.get_value(IS, "营业收入")
    val = _safe_div(op, rev) if op and rev else None
    return val, "营业利润 / 营业收入", ["营业利润", "营业收入"]


def _calc_cost_profit_margin(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """成本费用利润率 = 利润总额 / 成本费用总额"""
    profit = data.get_value(IS, "利润总额")
    cost = data.get_value(IS, "营业成本")
    tax = data.get_value(IS, "税金及附加")
    sell = data.get_value(IS, "销售费用")
    admin = data.get_value(IS, "管理费用")
    rnd = data.get_value(IS, "研发费用")
    fin = data.get_value(IS, "财务费用")
    if profit is None:
        return None, "利润总额 / 成本费用总额", ["利润总额", "营业成本", "销售费用", "管理费用", "财务费用"]
    total_cost = sum(filter(None, [cost, tax, sell, admin, rnd, fin]))
    if total_cost == 0:
        return None, "利润总额 / 成本费用总额", ["利润总额", "营业成本", "销售费用", "管理费用", "财务费用"]
    val = profit / total_cost
    return val, "利润总额 / (营业成本+税金及附加+销售费用+管理费用+研发费用+财务费用)", [
        "利润总额", "营业成本", "税金及附加", "销售费用", "管理费用", "研发费用", "财务费用"
    ]


def _calc_eps(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """每股收益 = 净利润 / 股本（简化计算）"""
    np_ = data.get_value(IS, "归属于母公司所有者的净利润") or data.get_value(IS, "净利润")
    share = data.get_value(BS, "实收资本")
    if np_ is None or share is None or share == 0:
        return None, "归属于母公司净利润 / 股本", ["归属于母公司所有者的净利润", "实收资本"]
    # 假设面值1元
    val = np_ / share
    return val, "归属于母公司净利润 / 实收资本（假设面值1元）", ["归属于母公司所有者的净利润", "实收资本"]


def _calc_ar_turnover(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """应收账款周转率 = 营业收入 / 平均应收账款"""
    rev = data.get_value(IS, "营业收入")
    ar = data.get_value(BS, "应收账款")
    ar_prev = data.get_previous_value(BS, "应收账款")
    if rev is None or (ar is None and ar_prev is None):
        return None, "营业收入 / 平均应收账款", ["营业收入", "应收账款"]
    avg_ar = ar if ar_prev is None else (ar + ar_prev) / 2
    val = _safe_div(rev, avg_ar)
    return val, "营业收入 / 平均应收账款", ["营业收入", "应收账款"]


def _calc_inventory_turnover(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """存货周转率 = 营业成本 / 平均存货"""
    cost = data.get_value(IS, "营业成本")
    inv = data.get_value(BS, "存货")
    inv_prev = data.get_previous_value(BS, "存货")
    if cost is None or (inv is None and inv_prev is None):
        return None, "营业成本 / 平均存货", ["营业成本", "存货"]
    avg_inv = inv if inv_prev is None else (inv + inv_prev) / 2
    val = _safe_div(cost, avg_inv)
    return val, "营业成本 / 平均存货", ["营业成本", "存货"]


def _calc_total_asset_turnover(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """总资产周转率 = 营业收入 / 平均总资产"""
    rev = data.get_value(IS, "营业收入")
    ta = data.get_value(BS, "资产总计")
    ta_prev = data.get_previous_value(BS, "资产总计")
    if rev is None or (ta is None and ta_prev is None):
        return None, "营业收入 / 平均总资产", ["营业收入", "资产总计"]
    avg_ta = ta if ta_prev is None else (ta + ta_prev) / 2
    val = _safe_div(rev, avg_ta)
    return val, "营业收入 / 平均总资产", ["营业收入", "资产总计"]


def _calc_fixed_asset_turnover(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """固定资产周转率 = 营业收入 / 平均固定资产"""
    rev = data.get_value(IS, "营业收入")
    fa = data.get_value(BS, "固定资产")
    fa_prev = data.get_previous_value(BS, "固定资产")
    if rev is None or (fa is None and fa_prev is None):
        return None, "营业收入 / 平均固定资产", ["营业收入", "固定资产"]
    avg_fa = fa if fa_prev is None else (fa + fa_prev) / 2
    val = _safe_div(rev, avg_fa)
    return val, "营业收入 / 平均固定资产", ["营业收入", "固定资产"]


def _calc_operating_cycle(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """营业周期 = 应收账款周转天数 + 存货周转天数"""
    ar_to = _calc_ar_turnover(data)[0]
    inv_to = _calc_inventory_turnover(data)[0]
    if ar_to is None or inv_to is None or ar_to == 0 or inv_to == 0:
        return None, "应收账款周转天数 + 存货周转天数", ["营业收入", "应收账款", "营业成本", "存货"]
    ar_days = 360 / ar_to
    inv_days = 360 / inv_to
    val = ar_days + inv_days
    return val, "360/应收账款周转率 + 360/存货周转率", ["营业收入", "应收账款", "营业成本", "存货"]


def _calc_revenue_growth(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """营收增长率 = (本期营收 - 上期营收) / 上期营收"""
    rev = data.get_value(IS, "营业收入")
    # 尝试从利润表上期值获取
    rev_prev = data.get_previous_value(IS, "营业收入")
    # 如果利润表没有上期值，尝试从资产负债表推测（不适用，营收是流量）
    if rev is None or rev_prev is None or rev_prev == 0:
        return None, "(本期营业收入 - 上期营业收入) / 上期营业收入", ["营业收入"]
    val = (rev - rev_prev) / rev_prev
    return val, "(本期营业收入 - 上期营业收入) / 上期营业收入", ["营业收入"]


def _calc_net_profit_growth(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """净利润增长率"""
    np_ = data.get_value(IS, "净利润")
    np_prev = data.get_previous_value(IS, "净利润")
    if np_ is None or np_prev is None or np_prev == 0:
        return None, "(本期净利润 - 上期净利润) / 上期净利润", ["净利润"]
    val = (np_ - np_prev) / np_prev
    return val, "(本期净利润 - 上期净利润) / 上期净利润", ["净利润"]


def _calc_total_asset_growth(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """总资产增长率"""
    ta = data.get_value(BS, "资产总计")
    ta_prev = data.get_previous_value(BS, "资产总计")
    if ta is None or ta_prev is None or ta_prev == 0:
        return None, "(本期资产总计 - 上期资产总计) / 上期资产总计", ["资产总计"]
    val = (ta - ta_prev) / ta_prev
    return val, "(本期资产总计 - 上期资产总计) / 上期资产总计", ["资产总计"]


def _calc_equity_growth(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """净资产增长率"""
    eq = data.get_value(BS, "所有者权益合计")
    eq_prev = data.get_previous_value(BS, "所有者权益合计")
    if eq is None or eq_prev is None or eq_prev == 0:
        return None, "(本期所有者权益 - 上期所有者权益) / 上期所有者权益", ["所有者权益合计"]
    val = (eq - eq_prev) / eq_prev
    return val, "(本期所有者权益合计 - 上期所有者权益合计) / 上期所有者权益合计", ["所有者权益合计"]


def _calc_operating_profit_growth(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """营业利润增长率"""
    op = data.get_value(IS, "营业利润")
    op_prev = data.get_previous_value(IS, "营业利润")
    if op is None or op_prev is None or op_prev == 0:
        return None, "(本期营业利润 - 上期营业利润) / 上期营业利润", ["营业利润"]
    val = (op - op_prev) / op_prev
    return val, "(本期营业利润 - 上期营业利润) / 上期营业利润", ["营业利润"]


def _calc_operating_cash_flow_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """经营现金流比率 = 经营活动现金流量净额 / 流动负债"""
    ocf = data.get_value(CF, "经营活动产生的现金流量净额")
    cl = data.get_value(BS, "流动负债合计")
    val = _safe_div(ocf, cl) if ocf and cl else None
    return val, "经营活动现金流量净额 / 流动负债合计", ["经营活动产生的现金流量净额", "流动负债合计"]


def _calc_cash_maturity_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """现金到期债务比 = 经营活动现金流量净额 / (短期借款 + 一年内到期的非流动负债)"""
    ocf = data.get_value(CF, "经营活动产生的现金流量净额")
    sb = data.get_value(BS, "短期借款")
    ncld = data.get_value(BS, "一年内到期的非流动负债")
    if ocf is None:
        return None, "经营活动现金流量净额 / 到期债务", ["经营活动产生的现金流量净额", "短期借款", "一年内到期的非流动负债"]
    mature_debt = sum(filter(None, [sb, ncld]))
    if mature_debt == 0:
        return None, "经营活动现金流量净额 / (短期借款 + 一年内到期的非流动负债)", [
            "经营活动产生的现金流量净额", "短期借款", "一年内到期的非流动负债"
        ]
    val = ocf / mature_debt
    return val, "经营活动现金流量净额 / (短期借款 + 一年内到期的非流动负债)", [
        "经营活动产生的现金流量净额", "短期借款", "一年内到期的非流动负债"
    ]


def _calc_cash_sales_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """现金销售比率 = 销售商品收到的现金 / 营业收入"""
    cash_sales = data.get_value(CF, "销售商品、提供劳务收到的现金")
    rev = data.get_value(IS, "营业收入")
    val = _safe_div(cash_sales, rev) if cash_sales and rev else None
    return val, "销售商品提供劳务收到的现金 / 营业收入", ["销售商品、提供劳务收到的现金", "营业收入"]


def _calc_cash_recovery_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """全部资产现金回收率 = 经营活动现金流量净额 / 平均总资产"""
    ocf = data.get_value(CF, "经营活动产生的现金流量净额")
    ta = data.get_value(BS, "资产总计")
    ta_prev = data.get_previous_value(BS, "资产总计")
    if ocf is None or (ta is None and ta_prev is None):
        return None, "经营活动现金流量净额 / 平均总资产", ["经营活动产生的现金流量净额", "资产总计"]
    avg_ta = ta if ta_prev is None else (ta + ta_prev) / 2
    val = _safe_div(ocf, avg_ta)
    return val, "经营活动现金流量净额 / 平均总资产", ["经营活动产生的现金流量净额", "资产总计"]


def _calc_current_liab_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """流动负债占比 = 流动负债合计 / 负债合计"""
    cl = data.get_value(BS, "流动负债合计")
    tl = data.get_value(BS, "负债合计")
    val = _safe_div(cl, tl) if cl and tl else None
    return val, "流动负债合计 / 负债合计", ["流动负债合计", "负债合计"]


def _calc_noncurrent_liab_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """非流动负债占比 = 非流动负债合计 / 负债合计"""
    ncl = data.get_value(BS, "非流动负债合计")
    tl = data.get_value(BS, "负债合计")
    val = _safe_div(ncl, tl) if ncl and tl else None
    return val, "非流动负债合计 / 负债合计", ["非流动负债合计", "负债合计"]


def _calc_equity_multiplier(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """权益乘数 = 资产总计 / 所有者权益合计"""
    ta = data.get_value(BS, "资产总计")
    eq = data.get_value(BS, "所有者权益合计")
    val = _safe_div(ta, eq) if ta and eq else None
    return val, "资产总计 / 所有者权益合计", ["资产总计", "所有者权益合计"]


def _calc_equity_ratio_debt(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """权益比率 = 所有者权益合计 / 资产总计"""
    eq = data.get_value(BS, "所有者权益合计")
    ta = data.get_value(BS, "资产总计")
    val = _safe_div(eq, ta) if eq and ta else None
    return val, "所有者权益合计 / 资产总计", ["所有者权益合计", "资产总计"]


def _calc_long_term_capital_debt_ratio(data: FinancialDataProvider) -> Tuple[Optional[float], str, List[str]]:
    """长期资本负债率 = 非流动负债 / (非流动负债 + 所有者权益)"""
    ncl = data.get_value(BS, "非流动负债合计")
    eq = data.get_value(BS, "所有者权益合计")
    if ncl is None or eq is None:
        return None, "非流动负债合计 / (非流动负债合计 + 所有者权益合计)", [
            "非流动负债合计", "所有者权益合计"
        ]
    long_term_cap = ncl + eq
    if long_term_cap == 0:
        return None, "非流动负债合计 / (非流动负债合计 + 所有者权益合计)", [
            "非流动负债合计", "所有者权益合计"
        ]
    val = ncl / long_term_cap
    return val, "非流动负债合计 / (非流动负债合计 + 所有者权益合计)", [
        "非流动负债合计", "所有者权益合计"
    ]


# 指标定义列表
METRIC_DEFINITIONS: List[MetricDefinition] = [
    # ---- 偿债能力（6个）----
    MetricDefinition("CR", "流动比率", "偿债能力", "solvency", "倍", True, 1, _calc_current_ratio, _score_current_ratio),
    MetricDefinition("QR", "速动比率", "偿债能力", "solvency", "倍", True, 2, _calc_quick_ratio, _score_quick_ratio),
    MetricDefinition("CashR", "现金比率", "偿债能力", "solvency", "倍", False, 3, _calc_cash_ratio, _score_cash_ratio),
    MetricDefinition("DAR", "资产负债率", "偿债能力", "solvency", "%", True, 4, _calc_debt_ratio, _score_debt_ratio),
    MetricDefinition("ER", "产权比率", "偿债能力", "solvency", "倍", False, 5, _calc_equity_ratio, _score_equity_ratio),
    MetricDefinition("ICR", "利息保障倍数", "偿债能力", "solvency", "倍", False, 6, _calc_interest_coverage, _score_interest_coverage),

    # ---- 盈利能力（7个）----
    MetricDefinition("GPM", "毛利率", "盈利能力", "profitability", "%", True, 1, _calc_gross_margin, _score_gross_margin),
    MetricDefinition("NPM", "净利率", "盈利能力", "profitability", "%", True, 2, _calc_net_margin, _score_net_margin),
    MetricDefinition("ROE", "净资产收益率", "盈利能力", "profitability", "%", True, 3, _calc_roe, _score_roe),
    MetricDefinition("ROA", "总资产收益率", "盈利能力", "profitability", "%", True, 4, _calc_roa, _score_roa),
    MetricDefinition("OPM", "营业利润率", "盈利能力", "profitability", "%", False, 5, _calc_operating_margin, _score_operating_margin),
    MetricDefinition("CPM", "成本费用利润率", "盈利能力", "profitability", "%", False, 6, _calc_cost_profit_margin, _score_cost_profit_margin),
    MetricDefinition("EPS", "每股收益", "盈利能力", "profitability", "元", False, 7, _calc_eps, _score_eps),

    # ---- 营运效率（5个）----
    MetricDefinition("ART", "应收账款周转率", "营运效率", "operation", "次", True, 1, _calc_ar_turnover, _score_ar_turnover),
    MetricDefinition("IT", "存货周转率", "营运效率", "operation", "次", True, 2, _calc_inventory_turnover, _score_inventory_turnover),
    MetricDefinition("TAT", "总资产周转率", "营运效率", "operation", "次", True, 3, _calc_total_asset_turnover, _score_total_asset_turnover),
    MetricDefinition("FAT", "固定资产周转率", "营运效率", "operation", "次", False, 4, _calc_fixed_asset_turnover, _score_fixed_asset_turnover),
    MetricDefinition("OC", "营业周期", "营运效率", "operation", "天", False, 5, _calc_operating_cycle, _score_operating_cycle),

    # ---- 成长能力（5个）----
    MetricDefinition("RevG", "营业收入增长率", "成长能力", "growth", "%", True, 1, _calc_revenue_growth, _score_revenue_growth),
    MetricDefinition("NPG", "净利润增长率", "成长能力", "growth", "%", True, 2, _calc_net_profit_growth, _score_net_profit_growth),
    MetricDefinition("TAG", "总资产增长率", "成长能力", "growth", "%", False, 3, _calc_total_asset_growth, _score_total_asset_growth),
    MetricDefinition("EG", "净资产增长率", "成长能力", "growth", "%", False, 4, _calc_equity_growth, _score_equity_growth),
    MetricDefinition("OPG", "营业利润增长率", "成长能力", "growth", "%", False, 5, _calc_operating_profit_growth, _score_operating_profit_growth),

    # ---- 现金流（4个）----
    MetricDefinition("OCFR", "经营现金流比率", "现金流", "cashflow", "%", True, 1, _calc_operating_cash_flow_ratio, _score_operating_cash_flow_ratio),
    MetricDefinition("CMR", "现金到期债务比", "现金流", "cashflow", "倍", False, 2, _calc_cash_maturity_ratio, _score_cash_maturity_ratio),
    MetricDefinition("CSR", "现金销售比率", "现金流", "cashflow", "%", True, 3, _calc_cash_sales_ratio, _score_cash_sales_ratio),
    MetricDefinition("CRR", "全部资产现金回收率", "现金流", "cashflow", "%", False, 4, _calc_cash_recovery_ratio, _score_cash_recovery_ratio),

    # ---- 债务结构（5个）----
    MetricDefinition("CLR", "流动负债占比", "债务结构", "debt", "%", False, 1, _calc_current_liab_ratio, _score_current_liab_ratio),
    MetricDefinition("NCLR", "非流动负债占比", "债务结构", "debt", "%", False, 2, _calc_noncurrent_liab_ratio, _score_noncurrent_liab_ratio),
    MetricDefinition("EM", "权益乘数", "债务结构", "debt", "倍", True, 3, _calc_equity_multiplier, _score_equity_multiplier),
    MetricDefinition("ER_D", "权益比率", "债务结构", "debt", "%", False, 4, _calc_equity_ratio_debt, _score_equity_ratio_debt),
    MetricDefinition("LTCDR", "长期资本负债率", "债务结构", "debt", "%", False, 5, _calc_long_term_capital_debt_ratio, _score_long_term_capital_debt_ratio),
]


# ============================================================================
# 指标计算引擎
# ============================================================================

class FinanceCalculator:
    """
    财务指标计算引擎

    基于解析后的财务数据，计算六大类共32个财务指标，
    并进行健康度评估。

    典型用法:
        calc = FinanceCalculator()
        result = calc.calculate(parsed_statements)
    """

    def __init__(self):
        self._metrics = METRIC_DEFINITIONS

    def _get_previous_for_metric(
        self,
        data_provider: 'FinancialDataProvider',
        metric_def: 'MetricDefinition',
        source_items: list,
    ):
        if metric_def.category_key == "growth":
            return None
        # 非成长类指标不取源科目上期值作为指标上期值：源科目多为绝对金额
        # （如营业成本~5.8亿），与比值类指标（如毛利率0.39）直接计算 yoy 会产生
        # 荒谬的 -100%（(0.39-5.8e8)/5.8e8），故非成长类指标不提供上期/同比。
        return None

    def calculate(
        self,
        statements: List[ParsedStatement],
        categories: Optional[List[str]] = None,
    ) -> CalculationResult:
        """
        计算财务指标

        Args:
            statements: 解析后的财务报表列表
            categories: 要计算的指标分类，None表示全部

        Returns:
            CalculationResult 计算结果
        """
        result = CalculationResult()
        data_provider = FinancialDataProvider(statements)

        try:
            calculated_metrics: List[CalculatedMetric] = []

            for metric_def in self._metrics:
                # 按分类过滤
                if categories and metric_def.category_key not in categories:
                    continue

                try:
                    value, formula, source_items = metric_def.calc_fn(data_provider)

                    # 计算上期值和同比变化
                    previous_value = None
                    yoy_change = None
                    if value is not None and source_items:
                        previous_value = self._get_previous_for_metric(
                            data_provider, metric_def, source_items
                        )
                        if previous_value is not None and previous_value != 0:
                            yoy_change = round((value - previous_value) / abs(previous_value) * 100, 2)

                    metric = CalculatedMetric(
                        metric_code=metric_def.code,
                        metric_name=metric_def.name,
                        metric_category=metric_def.category,
                        category_key=metric_def.category_key,
                        metric_value=value,
                        metric_unit=metric_def.unit,
                        calculation_formula=formula,
                        source_items=source_items,
                        previous_value=previous_value,
                        yoy_change=yoy_change,
                        is_key_metric=metric_def.is_key,
                        calculation_order=metric_def.order,
                    )

                    # 计算健康度评分
                    if value is not None:
                        # 百分比类指标需要转换
                        display_value = value
                        if metric_def.unit == "%":
                            # 如果值小于1，假设是小数形式，转为百分比
                            if abs(value) < 1 and value != 0:
                                display_value = value * 100
                        score, status = metric_def.score_fn(display_value if metric_def.unit == "%" else value)
                        metric.health_score = round(score, 1)
                        metric.health_status = status

                        # 百分比指标统一存储为百分比形式（比值×100），便于展示。
                        # 注意：所有 % 指标 calc_fn 均返回比值形式（如 0.3946 表示 39.46%，
                        # 现金销售比率 ~1.108 表示 110.8%），故不能加 abs(value)<1 限制，
                        # 否则比值>1的比率（如现金销售比率）不会被换算为百分比。
                        if metric_def.unit == "%" and value is not None and value != 0:
                            metric.metric_value = round(value * 100, 4)

                    calculated_metrics.append(metric)

                except Exception as e:
                    logger.warning(f"[Calculator] 计算指标 {metric_def.code} 失败: {e}")
                    metric = CalculatedMetric(
                        metric_code=metric_def.code,
                        metric_name=metric_def.name,
                        metric_category=metric_def.category,
                        category_key=metric_def.category_key,
                        metric_value=None,
                        metric_unit=metric_def.unit,
                        calculation_formula=metric_def.calc_fn.__doc__ or "",
                        error_message=str(e),
                        is_key_metric=metric_def.is_key,
                        calculation_order=metric_def.order,
                    )
                    calculated_metrics.append(metric)

            result.metrics = calculated_metrics
            result.total_metrics = len(calculated_metrics)

            # 计算综合评分
            result.composite_score, result.composite_grade = self._calc_composite_score(calculated_metrics)

            # 计算各分类评分
            result.category_scores = self._calc_category_scores(calculated_metrics)

        except Exception as e:
            logger.error(f"[Calculator] 指标计算失败: {e}", exc_info=True)
            result.success = False
            result.error_message = f"指标计算失败: {str(e)}"

        return result

    def _calc_composite_score(self, metrics: List[CalculatedMetric]) -> Tuple[float, str]:
        """计算综合评分"""
        valid_scores = [m.health_score for m in metrics if m.health_score > 0]
        if not valid_scores:
            return 0.0, "unknown"

        # 加权平均：核心指标权重更高
        weighted_scores = []
        for m in metrics:
            if m.health_score > 0:
                weight = 2.0 if m.is_key_metric else 1.0
                weighted_scores.append((m.health_score, weight))

        total_weight = sum(w for _, w in weighted_scores)
        weighted_sum = sum(s * w for s, w in weighted_scores)

        if total_weight == 0:
            return 0.0, "unknown"

        avg_score = weighted_sum / total_weight
        return round(avg_score, 1), _grade_from_score(avg_score)[1]

    def _calc_category_scores(self, metrics: List[CalculatedMetric]) -> Dict[str, Dict[str, Any]]:
        """计算各分类评分"""
        categories: Dict[str, List[CalculatedMetric]] = {}
        for m in metrics:
            cat = m.metric_category
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(m)

        result = {}
        for cat, cat_metrics in categories.items():
            scores = [m.health_score for m in cat_metrics if m.health_score > 0]
            if scores:
                avg = sum(scores) / len(scores)
                score, grade = _grade_from_score(avg)
                result[cat] = {
                    "score": round(score, 1),
                    "grade": grade,
                    "count": len(cat_metrics),
                    "valid_count": len(scores),
                }
            else:
                result[cat] = {
                    "score": 0,
                    "grade": "unknown",
                    "count": len(cat_metrics),
                    "valid_count": 0,
                }

        return result

    def get_metric_categories(self) -> List[Dict[str, Any]]:
        """获取所有指标分类信息"""
        cats = {}
        for m in self._metrics:
            if m.category_key not in cats:
                cats[m.category_key] = {
                    "category_key": m.category_key,
                    "category_name": m.metric_category,
                    "count": 0,
                }
            cats[m.category_key]["count"] += 1
        return list(cats.values())


# ============================================================================
# 便捷函数
# ============================================================================

def calculate_financial_metrics(
    statements: List[ParsedStatement],
    categories: Optional[List[str]] = None,
) -> CalculationResult:
    """
    便捷函数：计算财务指标

    Args:
        statements: 解析后的财务报表列表
        categories: 要计算的指标分类，None表示全部

    Returns:
        CalculationResult 计算结果
    """
    calc = FinanceCalculator()
    return calc.calculate(statements, categories)
