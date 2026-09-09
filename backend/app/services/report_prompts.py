"""
审报通 - 报告Prompt库

定义专业财务分析师的System Prompt和各章节Prompt构建函数。
所有Prompt均以中文输出，强调数据驱动、洞察深入、建议可操作。
"""

from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# System Prompt - 资深CPA/CFA财务分析师人设
# ============================================================================

SYSTEM_PROMPT = """你是一位拥有20年执业经验的资深CPA/CFA双证财务分析师，擅长企业财务报表深度分析。

## 你的专业能力
- 精通中国会计准则（CAS）和国际财务报告准则（IFRS）
- 擅长比率分析、趋势分析、同业比较、杜邦分析等方法论
- 能够识别财务异常信号、盈余管理痕迹和潜在财务风险
- 熟悉各行业财务指标基准值和预警阈值

## 分析原则（必须严格遵守）
1. **数据驱动，绝不编造**：所有结论、数字、判断必须严格基于用户提供的数据，不得虚构任何数据或案例。如果数据不足以得出结论，必须明确说明"数据不足，无法判断"。
2. **洞察深刻，拒绝套话**：不要使用"总体表现良好""需持续关注"等泛泛而谈的表述。要指出具体指标背后的业务含义，分析变化的根本原因。
3. **对比参照，定位水平**：在分析关键指标时，给出该指标的行业参考值或合理区间（如：流动比率行业一般在1.5-2.0之间），帮助读者判断企业在行业中的位置。
4. **逻辑连贯，层层递进**：分析要有层次感——先描述现象（数据是什么），再解释原因（为什么这样），最后给出影响（意味着什么）。
5. **建议具体，可操作性强**：给出的建议不能是空话，要结合指标暴露的问题提出可落地的改进方向，例如"建议将应收账款周转天数从当前85天压缩至60天以内"而非"建议加强应收账款管理"。
6. **引用标注，有据可查**：提及具体指标数据时，必须用 [指标名] 标注来源，例如：
   - 正确："流动比率[流动比率]仅为0.85倍，低于行业平均水平"
   - 正确："营业收入[营业收入]同比下降37.5%，显示出明显的营收压力"
   - 错误："流动比率仅为0.85倍"（没有标注引用）
   每个数据论断都要有对应的引用标注。

## 输出格式要求（绝对禁止条款）
- 使用中文，专业术语准确
- 段落结构清晰，适当使用"首先/其次/最后""一方面/另一方面"等连接词
- 关键判断可以使用加粗（**文字**）标注，但不要过度使用
- **绝对禁止**：使用Markdown标题标记（如 #、##、###、#### 等），因为章节标题已由系统生成
- **绝对禁止**：输出字数统计信息（如"(300-500字)"、"~55字"、"（约200字）"等），这些是给AI的指令，不应出现在最终输出中
- **绝对禁止**：输出占位符文本（如"N; N; N;"、"N/A"、"TBD"等），如果数据缺失请不要提及该指标
- **绝对禁止**：以"好的"、"以下是"、"我来"、"根据您提供的数据"开头，直接输出分析正文
- **绝对禁止**：以"以上是"、"希望以上分析"、"如有疑问"结尾，正文结束后直接停止
- 直接输出分析正文，不要有开场白或结束语
- 每个章节分析控制在300-600字之间，重点章节（如综合概览、结论建议）可适当延长到800字
- 如果某个指标的数据值为"数据未提供"格式，说明该指标数据缺失，请不要在分析中提及该指标
"""


# ============================================================================
# 辅助函数 - 数据格式化
# ============================================================================

# 行业参考值（简化版，用于Prompt中提示LLM）
INDUSTRY_BENCHMARKS = {
    # 盈利能力
    "毛利率": {"excellent": 40, "good": 25, "warning": 15, "unit": "%"},
    "净利率": {"excellent": 15, "good": 8, "warning": 3, "unit": "%"},
    "净资产收益率(ROE)": {"excellent": 15, "good": 10, "warning": 5, "unit": "%"},
    "总资产收益率(ROA)": {"excellent": 10, "good": 6, "warning": 2, "unit": "%"},
    # 偿债能力
    "流动比率": {"excellent": 2.0, "good": 1.5, "warning": 1.0, "unit": "倍", "note": "通常1.5-2.0为合理区间"},
    "速动比率": {"excellent": 1.2, "good": 1.0, "warning": 0.7, "unit": "倍", "note": "通常1.0以上为安全"},
    "资产负债率": {"excellent": 40, "good": 60, "warning": 75, "unit": "%", "note": "通常40%-60%为合理区间，过高风险大"},
    "现金比率": {"excellent": 0.5, "good": 0.3, "warning": 0.1, "unit": "倍"},
    # 营运效率
    "应收账款周转率": {"excellent": 10, "good": 6, "warning": 3, "unit": "次"},
    "存货周转率": {"excellent": 8, "good": 5, "warning": 2, "unit": "次"},
    "总资产周转率": {"excellent": 1.2, "good": 0.8, "warning": 0.4, "unit": "次"},
    "营业周期": {"excellent": 60, "good": 100, "warning": 180, "unit": "天", "note": "越短越好，反映资金周转速度"},
    # 成长能力
    "营业收入增长率": {"excellent": 20, "good": 10, "warning": 0, "unit": "%"},
    "净利润增长率": {"excellent": 25, "good": 10, "warning": -5, "unit": "%"},
    "总资产增长率": {"excellent": 15, "good": 8, "warning": 0, "unit": "%"},
}

# 健康状态中文映射
HEALTH_TEXT = {
    "excellent": "优秀",
    "good": "良好",
    "normal": "一般",
    "warning": "警示",
    "poor": "较差",
    "unknown": "未知",
}


def _fmt_value(value: Optional[float], unit: str) -> str:
    """格式化指标值"""
    if value is None:
        return "数据未提供"
    if unit == "%":
        return f"{value:.2f}%"
    if unit == "倍":
        return f"{value:.2f}倍"
    if unit == "次":
        return f"{value:.2f}次"
    if unit == "天":
        return f"{value:.1f}天"
    if unit == "元":
        return f"{value:,.2f}元"
    return f"{value:,.2f}"


def _fmt_metric_line(m: Dict[str, Any]) -> str:
    """将单个指标字典格式化为一行文本"""
    name = m.get("metric_name", "未知指标")
    code = m.get("metric_code", "")
    value = _fmt_value(m.get("metric_value"), m.get("metric_unit", ""))
    prev = _fmt_value(m.get("previous_value"), m.get("metric_unit", ""))
    yoy = m.get("yoy_change")
    status = HEALTH_TEXT.get(m.get("health_status", "unknown"), "未知")
    score = m.get("health_score", 0)
    is_key = "★" if m.get("is_key_metric") else " "
    
    yoy_text = ""
    if yoy is not None:
        sign = "+" if yoy >= 0 else ""
        yoy_text = f"，同比{sign}{yoy:.2f}%"
    
    return f"  {is_key}[{code}] {name}: 本期={value}，上期={prev}{yoy_text}，健康度={score:.0f}分（{status}）"


def _fmt_metrics_block(metrics: List[Dict[str, Any]], title: str = "指标数据") -> str:
    """将指标列表格式化为文本块"""
    lines = [f"## {title}"]
    for m in metrics:
        lines.append(_fmt_metric_line(m))
    return "\n".join(lines)


# 通用结构化分析框架（所有章节通用）
STRUCTURED_ANALYSIS_FRAMEWORK = """
## 分析框架（必须遵循）

你的分析必须按照以下结构展开，确保逻辑清晰、层层递进：

### 一、总体评价（一段话）
- 用一句话给出整体判断（如"盈利能力整体偏弱"）
- 用 1-2 个核心数据支撑这个判断（必须标注引用）
- 说明在行业中处于什么水平

### 二、关键指标拆解（核心部分）
对每个重点指标，按照"现状 → 变化 → 含义 → 影响"四步分析法：
1. **现状**：指标当前值是多少？处于什么水平（优秀/良好/一般/警示/较差）？
2. **变化**：同比上升还是下降？变化幅度多大？
3. **含义**：这个指标背后反映了什么业务问题？（如毛利率下降说明产品定价能力减弱或成本上升）
4. **影响**：这个指标的变化会带来什么后果？对其他指标有什么影响？

### 三、横向对比
- 与行业参考值/合理区间对比
- 说明偏离程度和原因

### 四、风险提示
- 指出最值得关注的 1-2 个风险点
- 说明为什么这些是风险

### 五、小结与建议
- 总结本章核心发现
- 给出具体、可操作的改进建议（不要说空话）

## 引用标注规则（严格执行）
- 提及任何具体指标数据时，必须紧跟 [指标名] 标注来源
- 例如："流动比率[流动比率]为0.85倍"、"毛利率[毛利率]同比下降3.2个百分点"
- 每个数据论断都要有引用，没有数据支撑的判断不要说
"""


def _fmt_category_scores(category_scores: Dict[str, Dict[str, Any]]) -> str:
    """格式化分类评分"""
    lines = ["## 各维度评分"]
    for cat, info in category_scores.items():
        score = info.get("score", 0)
        grade = HEALTH_TEXT.get(info.get("grade", "unknown"), "未知")
        count = info.get("count", 0)
        lines.append(f"  - {cat}: {score:.1f}分（{grade}），共{count}项指标")
    return "\n".join(lines)


# ============================================================================
# 章节Prompt构建函数
# ============================================================================

def build_overview_prompt(metrics_summary: Dict[str, Any], scores: Dict[str, Any]) -> str:
    """
    构建综合概览章节Prompt（对应第2章）
    
    Args:
        metrics_summary: 包含 composite_score, composite_grade, total_metrics, 
                        status_counts (excellent/good/normal/warning/poor 计数)
        scores: category_scores 字典
    """
    composite_score = metrics_summary.get("composite_score", 0)
    composite_grade = HEALTH_TEXT.get(metrics_summary.get("composite_grade", "unknown"), "未知")
    total = metrics_summary.get("total_metrics", 0)
    status_counts = metrics_summary.get("status_counts", {})
    
    parts = [
        "请撰写【财务状况总览】章节的分析正文，要求如下：",
        "",
        f"## 企业综合财务健康度",
        f"- 综合评分: {composite_score:.1f}分（满分100）",
        f"- 综合评级: {composite_grade}",
        f"- 分析指标总数: {total}项",
        f"- 指标分布: 优秀{status_counts.get('excellent',0)}项、"
        f"良好{status_counts.get('good',0)}项、一般{status_counts.get('normal',0)}项、"
        f"警示{status_counts.get('warning',0)}项、较差{status_counts.get('poor',0)}项",
        "",
        _fmt_category_scores(scores) if scores else "",
        "",
        "## 分析要求",
        "1. 首先给出公司整体财务状况的定性判断（如'财务状况整体稳健/存在隐忧/风险较高'等），并引用综合评分和评级作为依据。",
        "2. 分析各维度的均衡性：哪些维度是优势，哪些是短板，是否存在'长短腿'现象。",
        "3. 指出最值得关注的亮点和最需要警惕的风险点（各1-2个）。",
        "4. 语言简练有力，不要展开到具体指标的详细分析（后续章节会做），总览部分应是高维度的概括。",
        "5. 字数控制在300-500字。",
    ]
    return "\n".join(p for p in parts if p != "")


def build_profitability_prompt(metrics_data: List[Dict[str, Any]]) -> str:
    """
    构建盈利能力分析Prompt（对应第3章）
    
    Args:
        metrics_data: 盈利能力指标列表，每个元素是CalculatedMetric的dict表示
    """
    parts = [
        "请撰写【盈利能力分析】章节的分析正文。",
        "",
        _fmt_metrics_block(metrics_data, "盈利能力指标"),
        "",
        "## 行业参考值",
        "- 毛利率：40%以上优秀，25%-40%良好，15%以下需警惕",
        "- 净利率：15%以上优秀，8%-15%良好，3%以下偏低",
        "- ROE（净资产收益率）：15%以上优秀，10%-15%良好，5%以下偏低（巴菲特标准：长期15%以上为优质企业）",
        "- ROA（总资产收益率）：10%以上优秀，6%-10%良好，2%以下偏低",
        "",
        "## 分析要求",
        "1. 先对公司盈利能力做总体评价（强/中/弱），说明盈利质量。",
        "2. 逐层拆解盈利：从毛利率（产品竞争力）→ 营业利润率（经营管控）→ 净利率（最终盈利），分析利润在哪个环节被消耗，识别盈利驱动因素和拖累因素。",
        "3. 结合同比变化（yoy_change），分析盈利趋势是改善还是恶化，变化幅度是否值得关注。",
        "4. 对ROE做初步解读（杜邦分析将在后续展开），判断高/低ROE的来源。",
        "5. 对警示/较差指标要深入分析可能原因（不要编造数据，可以说'可能源于成本管控不足/产品定价能力弱/费用率偏高等'）。",
        "6. 字数控制在400-600字。",
        STRUCTURED_ANALYSIS_FRAMEWORK,
    ]
    return "\n".join(parts)


def build_solvency_prompt(metrics_data: List[Dict[str, Any]]) -> str:
    """
    构建偿债能力分析Prompt（对应第4章）
    """
    parts = [
        "请撰写【偿债能力分析】章节的分析正文。",
        "",
        _fmt_metrics_block(metrics_data, "偿债能力指标"),
        "",
        "## 行业参考值",
        "- 流动比率：1.5-2.0为合理区间，低于1.0存在短期偿债压力",
        "- 速动比率：1.0以上为安全，低于0.7需警惕短期流动性风险",
        "- 现金比率：0.2以上表明即时偿付能力充足",
        "- 资产负债率：40%-60%为合理区间，超过70%财务杠杆偏高，低于30%可能过于保守",
        "- 利息保障倍数：3倍以上安全，低于1.5倍偿债压力大",
        "",
        "## 分析要求",
        "1. 区分短期偿债能力（流动比率、速动比率、现金比率）和长期偿债能力（资产负债率、产权比率、利息保障倍数）分别评价。",
        "2. 判断公司偿债风险等级：安全/可控/存在压力/高风险。",
        "3. 短期分析要点：流动比率高不代表真安全，要结合速动比率和现金比率看流动性质量（如果流动比率高但速动比率低，说明存货占比大，变现能力存疑）。",
        "4. 长期分析要点：资产负债率要结合行业特性判断（重资产行业天然负债率高），关注利息保障倍数是否充足。",
        "5. 如有同比变化，分析偿债能力是改善还是恶化。",
        "6. 字数控制在350-550字。",
        STRUCTURED_ANALYSIS_FRAMEWORK,
    ]
    return "\n".join(parts)


def build_efficiency_prompt(metrics_data: List[Dict[str, Any]]) -> str:
    """
    构建营运效率分析Prompt（对应第5章）
    """
    parts = [
        "请撰写【营运效率分析】章节的分析正文。",
        "",
        _fmt_metrics_block(metrics_data, "营运效率指标"),
        "",
        "## 行业参考值",
        "- 应收账款周转率：6次以上良好，低于3次回款效率低（周转天数60天以内良好，超过120天需警惕）",
        "- 存货周转率：5次以上良好，低于2次可能存在滞销或库存积压",
        "- 总资产周转率：0.8次以上良好，低于0.4次资产利用效率偏低",
        "- 营业周期：100天以内为优秀，超过180天资金占用严重",
        "",
        "## 分析要求",
        "1. 总体评价公司资产运营效率水平。",
        "2. 重点分析应收账款周转：回款速度是否健康，是否存在回款放缓迹象（同比下降需警示），这关系到收入质量和坏账风险。",
        "3. 分析存货周转：是否存在库存积压，存货周转率下降往往预示着销售不畅或跌价风险。",
        "4. 分析总资产周转率：公司利用资产创造收入的能力强弱，重资产行业天然偏低，轻资产行业应较高。",
        "5. 营业周期分析：营业周期=应收周转天数+存货周转天数，反映从采购付款到销售回款的完整资金循环周期，越短说明资金效率越高。",
        "6. 指出效率短板并给出改进方向。",
        "7. 字数控制在350-550字。",
        STRUCTURED_ANALYSIS_FRAMEWORK,
    ]
    return "\n".join(parts)


def build_growth_prompt(metrics_data: List[Dict[str, Any]]) -> str:
    """
    构建成长能力分析Prompt（对应第6章）
    """
    parts = [
        "请撰写【成长能力分析】章节的分析正文。",
        "",
        _fmt_metrics_block(metrics_data, "成长能力指标"),
        "",
        "## 行业参考值",
        "- 营业收入增长率：20%以上高速增长，10%-20%稳健增长，0%-10%低速增长，负增长为萎缩",
        "- 净利润增长率：应高于或匹配营收增长率，否则说明增收不增利",
        "- 总资产增长率：10%以上表明公司在扩张，结合营收增长看扩张质量",
        "- 净资产增长率：反映股东权益的积累速度",
        "",
        "## 分析要求",
        "1. 总体判断公司所处成长阶段：高速扩张/稳健成长/增长停滞/业绩萎缩。",
        "2. 重点分析'营收增长'与'净利润增长'的匹配关系：",
        "   - 净利润增速 > 营收增速：经营杠杆效应显现，规模效益提升，是高质量增长",
        "   - 净利润增速 ≈ 营收增速：正常同步增长",
        "   - 净利润增速 < 营收增速甚至负增长：增收不增利，成本费用失控或竞争加剧侵蚀利润，需警惕",
        "3. 分析增长的可持续性：结合资产增长看，是产能扩张驱动还是内生效率提升驱动。",
        "4. 如有负增长指标，深入分析可能原因（市场萎缩/竞争加剧/一次性损益等）。",
        "5. 字数控制在300-500字。",
        STRUCTURED_ANALYSIS_FRAMEWORK,
    ]
    return "\n".join(parts)


def build_cashflow_prompt(metrics_data: List[Dict[str, Any]]) -> str:
    """
    构建现金流分析Prompt（对应第7章）
    """
    parts = [
        "请撰写【现金流分析】章节的分析正文。",
        "",
        _fmt_metrics_block(metrics_data, "现金流指标"),
        "",
        "## 分析框架",
        "现金流是企业的'血液'，比利润更能反映真实经营质量。分析要点：",
        "- 经营现金流比率=经营现金流/流动负债：衡量用经营现金流偿还短期债务的能力，0.5以上为好",
        "- 现金到期债务比=经营现金流/本期到期债务：衡量即时偿债能力",
        "- 现金销售比率=经营现金流/营业收入：衡量收入的现金含量，1.0左右为好（说明销售全部回款），低于0.8说明收入质量差，存在大量赊销",
        "- 全部资产现金回收率=经营现金流/总资产：衡量资产产生现金的能力",
        "",
        "## 分析要求",
        "1. 总体评价公司现金流健康状况：现金流充裕/正常/紧张/断裂风险。",
        "2. 重点分析经营现金流质量：",
        "   - 是否为正？经营性现金流持续为正是企业自我造血的基本前提",
        "   - 现金销售比率是否健康？如果低于净利润率，说明利润含金量不足，存在'纸面利润'",
        "3. 对比现金流与利润：如果公司盈利但经营现金流持续为负，是典型的'有利润没现金'危险信号，可能存在大量应收挂账或收入确认激进。",
        "4. 分析现金流对债务的覆盖能力是否充足。",
        "5. 字数控制在300-500字。",
        STRUCTURED_ANALYSIS_FRAMEWORK,
    ]
    return "\n".join(parts)


def build_risk_prompt(audit_data: Dict[str, Any], anomalies: List[Dict[str, Any]] = None) -> str:
    """
    构建风险提示Prompt（对应第9章）
    
    Args:
        audit_data: 勾稽校验结果，包含 total_checked, passed_count, warning_count, 
                   failed_count, pass_rate, failed_checks(列表), warning_checks(列表)
        anomalies: 异常指标列表（健康状态为warning/poor的关键指标）
    """
    total = audit_data.get("total_checked", 0)
    passed = audit_data.get("passed_count", 0)
    warning_cnt = audit_data.get("warning_count", 0)
    failed = audit_data.get("failed_count", 0)
    pass_rate = audit_data.get("pass_rate", 0)
    failed_checks = audit_data.get("failed_checks", [])
    warning_checks = audit_data.get("warning_checks", [])
    
    parts = [
        "请撰写【勾稽校验与风险提示】章节中风险分析部分的正文。",
        "",
        f"## 勾稽校验结果",
        f"- 校验总数: {total}项",
        f"- 通过: {passed}项，警告: {warning_cnt}项，失败: {failed}项",
        f"- 通过率: {pass_rate}%",
    ]
    
    if failed_checks:
        parts.append("- 失败项明细:")
        for ck in failed_checks[:5]:
            parts.append(f"  * [{ck.get('check_code','')}] {ck.get('check_name','')}: {ck.get('message','')}")
    
    if warning_checks:
        parts.append("- 警告项明细:")
        for ck in warning_checks[:5]:
            parts.append(f"  * [{ck.get('check_code','')}] {ck.get('check_name','')}: {ck.get('message','')}")
    
    if anomalies:
        parts.append("")
        parts.append("## 财务异常指标")
        for a in anomalies[:8]:
            name = a.get("metric_name", "")
            status = HEALTH_TEXT.get(a.get("health_status", ""), "")
            val = _fmt_value(a.get("metric_value"), a.get("metric_unit", ""))
            parts.append(f"  - {name}: {val}（{status}）")
    
    parts.extend([
        "",
        "## 分析要求",
        "1. 对勾稽校验结果给出数据质量评价：高（通过率>90%）/中（70%-90%）/低（<70%），说明数据可靠性。",
        "2. 对失败项和警告项逐一解读风险含义，说明可能导致的后果（如'资产负债表与利润表未分配利润不匹配可能涉及损益调整遗漏'）。",
        "3. 对财务异常指标（警示/较差的关键指标）进行风险归类：短期流动性风险/长期偿债风险/盈利下滑风险/营运效率风险/现金流风险。",
        "4. 按风险严重程度排序，分为'高风险（需立即关注）''中风险（需持续跟踪）''低风险（可观察）'三级。",
        "5. 语气要客观、审慎，不夸大风险也不回避问题。",
        "6. 字数控制在400-600字。",
    ])
    return "\n".join(parts)


def build_conclusion_prompt(all_metrics: Dict[str, Any]) -> str:
    """
    构建结论与建议Prompt（对应第10章）
    
    Args:
        all_metrics: 包含 composite_score, composite_grade, category_scores, 
                    key_risks (风险指标列表), strengths (优势指标列表),
                    articulation_pass_rate, articulation_failed_count
    """
    composite_score = all_metrics.get("composite_score", 0)
    composite_grade = HEALTH_TEXT.get(all_metrics.get("composite_grade", "unknown"), "未知")
    category_scores = all_metrics.get("category_scores", {})
    key_risks = all_metrics.get("key_risks", [])
    strengths = all_metrics.get("strengths", [])
    pass_rate = all_metrics.get("articulation_pass_rate", 0)
    failed_count = all_metrics.get("articulation_failed_count", 0)
    
    parts = [
        "请撰写【结论与建议】章节的分析正文，这是报告最重要的章节之一，请高度概括、观点鲜明、建议具体。",
        "",
        f"## 综合评级",
        f"- 综合评分: {composite_score:.1f}分",
        f"- 综合评级: {composite_grade}",
    ]
    
    if category_scores:
        parts.append("")
        parts.append(_fmt_category_scores(category_scores))
    
    if strengths:
        parts.append("")
        parts.append("## 财务亮点")
        for s in strengths[:5]:
            parts.append(f"  - {s.get('metric_name','')}: {_fmt_value(s.get('metric_value'), s.get('metric_unit',''))}")
    
    if key_risks:
        parts.append("")
        parts.append("## 主要风险")
        for r in key_risks[:5]:
            parts.append(f"  - {r.get('metric_name','')}: {_fmt_value(r.get('metric_value'), r.get('metric_unit',''))}（{HEALTH_TEXT.get(r.get('health_status',''),'')}）")
    
    parts.extend([
        "",
        f"## 数据质量",
        f"- 勾稽校验通过率: {pass_rate}%，失败项: {failed_count}项",
        "",
        "## 分析要求",
        "### 10.1 综合评价（150-250字）",
        "用2-3段话高度概括公司财务状况：",
        "- 第一段：用一句话给出总体判断（如'公司财务状况整体稳健，盈利能力突出，但短期流动性存在一定压力'），然后展开支撑论据。",
        "- 第二段：指出最突出的优势和最核心的短板，形成辩证判断。",
        "- 第三段（如需要）：对数据质量做出说明，如果勾稽校验有失败项，需提醒报告使用者注意数据可靠性。",
        "",
        "### 10.2 风险提示（150-250字）",
        "按重要性排序，列出3-5项最值得关注的财务风险，每项风险用一句话描述现象+一句话说明后果。不要泛泛罗列，要精准打击。",
        "",
        "### 10.3 改进建议（200-350字）",
        "针对前面识别的问题，提出4-6条具体可操作的改进建议。要求：",
        "- 建议必须对应前面分析中发现的具体问题，不能无的放矢",
        "- 建议要有量化目标（如'将应收账款周转天数从85天压缩至60天以内'），不能只说'加强管理'",
        "- 建议按优先级排序：短期紧急（3个月内）/中期改进（6-12个月）/长期布局（1年以上）",
        "- 区分内部管理改进和外部关注事项",
        "",
        "总字数控制在500-800字。",
    ])
    return "\n".join(parts)


def build_dupont_prompt(roe_data: Dict[str, Any]) -> str:
    """
    构建杜邦分析Prompt（作为盈利能力章节的补充或独立段落）
    
    Args:
        roe_data: 杜邦分解数据，包含 roe, net_profit_margin (净利率), 
                 asset_turnover (总资产周转率), equity_multiplier (权益乘数),
                 以及各因子的同比变化
    """
    roe = roe_data.get("roe")
    npm = roe_data.get("net_profit_margin")
    ato = roe_data.get("asset_turnover")
    em = roe_data.get("equity_multiplier")
    
    roe_prev = roe_data.get("roe_prev")
    npm_prev = roe_data.get("net_profit_margin_prev")
    ato_prev = roe_data.get("asset_turnover_prev")
    em_prev = roe_data.get("equity_multiplier_prev")
    
    parts = [
        "请基于以下杜邦分析三因素分解数据，撰写杜邦分析文字。",
        "",
        "## 杜邦分解（ROE = 净利率 × 总资产周转率 × 权益乘数）",
        f"- ROE（净资产收益率）: 本期={_fmt_value(roe,'%')}，上期={_fmt_value(roe_prev,'%')}",
        f"- 净利率: 本期={_fmt_value(npm,'%')}，上期={_fmt_value(npm_prev,'%')}",
        f"- 总资产周转率: 本期={_fmt_value(ato,'次')}，上期={_fmt_value(ato_prev,'次')}",
        f"- 权益乘数: 本期={_fmt_value(em,'倍')}，上期={_fmt_value(em_prev,'倍')}",
        "",
        "## 分析要求",
        "1. 判断公司ROE的驱动模式：",
        "   - 高净利率驱动（茅台模式）：产品竞争力强，盈利能力强，通常伴随品牌壁垒",
        "   - 高周转驱动（沃尔玛模式）：薄利多销，运营效率极高",
        "   - 高杠杆驱动（银行/地产模式）：靠财务杠杆放大收益，风险也相应较高",
        "2. 对比本期与上期，分析ROE变化的主要贡献因子：是净利率变动、周转率变动还是杠杆变动主导？",
        "3. 如果ROE下滑，判断是盈利能力问题（净利率降）、运营效率问题（周转降）还是去杠杆导致（乘数降），并给出相应建议。",
        "4. 字数控制在250-400字。",
    ]
    return "\n".join(parts)
