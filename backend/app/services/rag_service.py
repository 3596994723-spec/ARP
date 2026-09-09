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
        self._index_building = False  # 索引是否正在构建中
        self._index_lock = None  # 延迟创建 asyncio.Lock
        self._last_modified_time: float = 0
        self._dimension: int = 0
        self._load_sync()

    def _load_sync(self):
        """同步加载知识库数据（用于初始化，确保开箱即有种子语料）"""
        kb_path = settings.knowledge_base_path_abs

        if not kb_path.exists():
            logger.warning(f"[RAG] 知识库文件不存在，初始化种子语料: {kb_path}")
            self._knowledge_items = self._get_seed_knowledge()
            self.save_to_file()
            logger.info(f"[RAG] 种子语料初始化完成，共 {len(self._knowledge_items)} 条")
            return

        try:
            mtime = os.path.getmtime(kb_path)
            with open(kb_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, list) or len(data) == 0:
                logger.info(f"[RAG] 知识库为空，初始化种子语料")
                self._knowledge_items = self._get_seed_knowledge()
                self.save_to_file()
                return

            self._knowledge_items = data
            self._last_modified_time = mtime
            logger.info(f"[RAG] 知识库同步加载成功，共 {len(data)} 条知识")
        except Exception as e:
            logger.error(f"[RAG] 知识库同步加载失败，使用种子语料兜底: {e}")
            self._knowledge_items = self._get_seed_knowledge()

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
            # ========== 财务指标 ==========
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
            # ========== 法规政策 ==========
            {
                "title": "企业会计准则——基本准则",
                "category": "法规政策",
                "content": "《企业会计准则——基本准则》是我国企业会计核算的根本规范，规定了财务会计报告的目标、会计基本假设、会计信息质量要求、会计要素及其确认与计量原则等。现行基本准则于2006年发布，2014年修订，是制定具体会计准则的依据。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "会计法",
                "category": "法规政策",
                "content": "《中华人民共和国会计法》是我国会计工作的根本法律，规定了会计核算、会计监督、会计机构和会计人员、法律责任等内容。现行会计法于1985年制定，1993年、1999年两次修订，2024年再次修订，是规范会计行为、保证会计资料真实完整的最高法律依据。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "注册会计师法",
                "category": "法规政策",
                "content": "《中华人民共和国注册会计师法》规定了注册会计师的考试和注册、业务范围和规则、会计师事务所、注册会计师协会、法律责任等内容。该法是规范注册会计师执业行为、维护社会公共利益和投资者合法权益的重要法律。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "审计法",
                "category": "法规政策",
                "content": "《中华人民共和国审计法》规定了审计机关和审计人员、审计职责、审计权限、审计程序、法律责任等内容。现行审计法于1994年通过，2006年、2021年两次修正，是国家审计监督的基本法律依据。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "公司法",
                "category": "法规政策",
                "content": "《中华人民共和国公司法》规定了公司的设立、组织机构、股权转让、公司债券、财务会计、合并分立、解散清算等内容。现行公司法于2023年修订，2024年7月1日起施行，是规范公司组织和行为的基本法律。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "企业所得税法",
                "category": "法规政策",
                "content": "《中华人民共和国企业所得税法》规定了企业所得税的纳税人、应纳税所得额、应纳税额、税收优惠、源泉扣缴、特别纳税调整、征收管理等内容。企业所得税税率为25%，符合条件的小型微利企业减按20%征收，国家重点扶持的高新技术企业减按15%征收。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "增值税暂行条例",
                "category": "法规政策",
                "content": "《中华人民共和国增值税暂行条例》规定了增值税的纳税人、征税范围、税率、应纳税额计算、税收优惠、征收管理等内容。增值税税率分为13%、9%、6%三档，小规模纳税人适用3%征收率。增值税是我国第一大税种。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 审计方法 ==========
            {
                "title": "风险导向审计",
                "category": "审计方法",
                "content": "风险导向审计是一种以审计风险评估为基础的审计方法，要求注册会计师通过了解被审计单位及其环境，识别和评估财务报表重大错报风险，并据此设计和实施进一步审计程序。核心思想是将审计资源集中于高风险领域，提高审计效率和效果。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "内部控制审计",
                "category": "审计方法",
                "content": "内部控制审计是指会计师事务所接受委托，对企业内部控制的有效性进行审计并发表审计意见。内部控制包括控制环境、风险评估、控制活动、信息与沟通、内部监督五要素。内部控制审计的目的是提高企业内部控制水平，防范财务报告舞弊风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "分析程序",
                "category": "审计方法",
                "content": "分析程序是指注册会计师通过分析不同财务数据之间以及财务数据与非财务数据之间的内在关系，对财务信息作出评价。分析程序包括趋势分析、比率分析、结构分析、合理性测试等，可用于风险评估、实质性测试和审计终结阶段。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "函证程序",
                "category": "审计方法",
                "content": "函证是指注册会计师直接从第三方获取书面答复以作为审计证据的过程。函证常用于验证银行存款、应收账款、应付账款、借款等重要科目余额的真实性和准确性。函证分为积极式函证和消极式函证两种方式。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "存货监盘",
                "category": "审计方法",
                "content": "存货监盘是指注册会计师现场观察被审计单位存货的盘点，并对已盘点的存货进行适当检查。存货监盘的目的是获取存货存在和状况的审计证据。监盘程序包括评价管理层盘点指令、观察盘点过程、执行抽盘、关注特殊存货等环节。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "抽样审计",
                "category": "审计方法",
                "content": "审计抽样是指注册会计师对具有审计相关性的总体中低于百分之百的项目实施审计程序，使所有抽样单元都有被选取的机会，为注册会计师针对整个总体得出结论提供合理基础。审计抽样包括统计抽样和非统计抽样两种方法。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 风险分析 ==========
            {
                "title": "偿债风险",
                "category": "风险分析",
                "content": "偿债风险是指企业无法偿还到期债务的风险，包括短期偿债风险和长期偿债风险。主要指标包括流动比率、速动比率、现金比率、资产负债率、利息保障倍数等。偿债风险过高可能导致企业资金链断裂，甚至破产清算。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "营运风险",
                "category": "风险分析",
                "content": "营运风险是指企业在日常经营过程中面临的各种不确定性，包括存货积压风险、应收账款坏账风险、资金周转风险等。主要指标包括存货周转率、应收账款周转率、总资产周转率、营业周期等。营运效率低下会降低企业盈利能力和偿债能力。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "盈利质量风险",
                "category": "风险分析",
                "content": "盈利质量风险是指企业利润的真实性、稳定性和可持续性存在疑问的风险。主要分析方法包括：经营现金流与净利润的匹配度、收入确认政策的合理性、非经常性损益占比、毛利率波动分析等。盈利质量低下的企业可能存在财务舞弊风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "财务舞弊风险信号",
                "category": "风险分析",
                "content": "常见财务舞弊风险信号包括：收入异常增长、毛利率异常波动、应收账款异常增加、经营现金流与净利润长期背离、频繁变更会计师事务所、管理层频繁变动、关联交易复杂、内部控制薄弱等。审计时应关注这些红旗标志。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 财务报表分析 ==========
            {
                "title": "资产负债表分析",
                "category": "财务报表分析",
                "content": "资产负债表分析主要包括：资产结构分析（流动资产与非流动资产比例）、负债结构分析（流动负债与长期负债比例）、资本结构分析（负债与所有者权益比例）、资产质量分析（应收账款、存货、固定资产质量）、偿债能力分析等。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "利润表分析",
                "category": "财务报表分析",
                "content": "利润表分析主要包括：收入分析（收入构成、增长趋势、客户集中度）、成本费用分析（毛利率、期间费用率）、利润结构分析（主营业务利润占比、非经常性损益影响）、盈利能力分析（毛利率、净利率、ROE、ROA）、成长性分析等。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "现金流量表分析",
                "category": "财务报表分析",
                "content": "现金流量表分析主要包括：经营活动现金流分析（盈利质量）、投资活动现金流分析（投资策略）、筹资活动现金流分析（融资策略）、现金流量结构分析、自由现金流分析、现金流偿债能力分析等。现金流是企业生存和发展的血液。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充财务指标 ==========
            {
                "title": "现金比率",
                "category": "财务指标",
                "content": "现金比率=（货币资金+交易性金融资产）/流动负债，是衡量企业短期偿债能力最保守的指标。现金比率越高，说明企业的即时偿债能力越强，但过高可能意味着资金闲置。一般认为现金比率在20%以上较为安全。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "利息保障倍数",
                "category": "财务指标",
                "content": "利息保障倍数=息税前利润（EBIT）/利息费用，衡量企业偿付借款利息的能力。该指标越高，说明企业支付利息的能力越强，债务压力越小。一般认为利息保障倍数至少应大于3，低于1则说明企业面临较大的利息偿付风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "产权比率",
                "category": "财务指标",
                "content": "产权比率=负债总额/所有者权益总额×100%，反映企业所有者权益对债权人权益的保障程度。产权比率越低，说明企业长期偿债能力越强，债权人权益的保障程度越高。一般认为产权比率在100%以下较为稳健。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "权益乘数",
                "category": "财务指标",
                "content": "权益乘数=资产总额/所有者权益总额=1/（1-资产负债率），反映企业的负债程度和财务杠杆水平。权益乘数越大，说明企业负债程度越高，财务杠杆越大，同时财务风险也越高。权益乘数是杜邦分析体系的重要组成部分。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "营业利润率",
                "category": "财务指标",
                "content": "营业利润率=营业利润/营业收入×100%，反映企业通过主营业务获取利润的能力。营业利润率比销售毛利率更全面地反映了企业的经营效益，因为它扣除了期间费用等全部经营成本。该比率越高说明企业经营效益越好。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "成本费用利润率",
                "category": "财务指标",
                "content": "成本费用利润率=利润总额/成本费用总额×100%，反映企业每付出一元成本费用可获得多少利润。成本费用总额包括营业成本、税金及附加、销售费用、管理费用、财务费用等。该指标越高说明企业的经济效益越好。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "每股收益（EPS）",
                "category": "财务指标",
                "content": "每股收益=净利润/普通股股数，反映普通股股东每持有一股所能享有的企业净利润。每股收益是衡量上市公司盈利能力最重要的财务指标之一，直接影响股价。分为基本每股收益和稀释每股收益。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "市盈率（P/E）",
                "category": "财务指标",
                "content": "市盈率=每股市价/每股收益，反映投资者对每元净利润所愿支付的价格。市盈率越高，说明市场对公司未来盈利增长预期越高，但也可能意味着股价被高估。不同行业市盈率差异较大，需结合行业平均水平判断。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "应收账款周转天数",
                "category": "营运能力",
                "content": "应收账款周转天数=365/应收账款周转率，反映企业从销售实现到收回货款所需的平均天数。周转天数越短，说明应收账款回收速度越快，资金占用越少，坏账风险越低。周转天数过长会影响企业的资金周转效率。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "存货周转天数",
                "category": "营运能力",
                "content": "存货周转天数=365/存货周转率，反映企业从购入存货到销售出去所需的平均天数。周转天数越短，说明存货变现速度越快，库存管理效率越高。周转天数过长可能意味着存货积压、滞销或跌价风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "营业周期",
                "category": "营运能力",
                "content": "营业周期=存货周转天数+应收账款周转天数，反映企业从取得存货到销售存货并收回现金所需的时间。营业周期越短，说明资金周转速度越快，企业运营效率越高。营业周期的长短是衡量企业营运能力的重要指标。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "流动资产周转率",
                "category": "营运能力",
                "content": "流动资产周转率=营业收入/平均流动资产总额，反映企业流动资产的利用效率。周转率越高，说明流动资产周转越快，相对节约流动资产，相当于扩大了资产投入，增强了企业盈利能力。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "总资产增长率",
                "category": "成长能力",
                "content": "总资产增长率=（本期总资产-上期总资产）/上期总资产×100%，反映企业资产规模的扩张速度。总资产增长率越高，说明企业资产规模扩张越快，但需关注资产扩张的质量和效益，避免盲目扩张导致的风险。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "资本积累率",
                "category": "成长能力",
                "content": "资本积累率=本期所有者权益增长额/期初所有者权益×100%，反映企业当年资本的积累能力，是评价企业发展潜力的重要指标。资本积累率越高，说明企业资本积累越多，应对风险和持续发展的能力越强。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "每股净资产",
                "category": "财务指标",
                "content": "每股净资产=期末净资产/期末普通股股数，反映每股股票所拥有的资产现值。每股净资产越高，股东拥有的资产现值越多，通常是股票投资价值的重要参考。市净率（P/B）=每股市价/每股净资产。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充财务概念 ==========
            {
                "title": "权责发生制",
                "category": "财务概念",
                "content": "权责发生制又称应计制，是指以权利和责任的发生来决定收入和费用归属期的会计核算基础。凡是当期已经实现的收入和已经发生或应当负担的费用，不论款项是否收付，都应当作为当期的收入和费用。我国企业会计准则规定企业应当以权责发生制为基础进行会计确认、计量和报告。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "收付实现制",
                "category": "财务概念",
                "content": "收付实现制又称现金制，是以款项的实际收付为标准来确认收入和费用的会计核算基础。凡是当期实际收到的款项，不论其是否属于本期，均作为当期收入；凡是当期实际支付的款项，不论其是否属于本期，均作为当期费用。我国政府会计中的预算会计采用收付实现制。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "会计恒等式",
                "category": "财务概念",
                "content": "会计恒等式是指资产=负债+所有者权益，是复式记账法的理论基础，也是编制资产负债表的依据。企业任何经济业务的发生都不会破坏会计恒等式的平衡关系。利润=收入-费用是另一个重要的会计等式，反映企业经营成果。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "复式记账法",
                "category": "财务概念",
                "content": "复式记账法是指对每一笔经济业务都要以相等的金额同时在两个或两个以上相互联系的账户中进行登记的记账方法。借贷记账法是最常用的复式记账法，以有借必有贷、借贷必相等为记账规则。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "公允价值",
                "category": "财务概念",
                "content": "公允价值是指市场参与者在计量日发生的有序交易中，出售一项资产所能收到或者转移一项负债所需支付的价格，即脱手价格。公允价值计量是当前会计准则的重要发展方向，金融工具、投资性房地产等科目可采用公允价值计量。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "减值准备",
                "category": "财务概念",
                "content": "减值准备是指企业根据会计准则规定，对资产的可收回金额低于其账面价值的部分计提的准备。常见的减值准备包括坏账准备、存货跌价准备、固定资产减值准备、无形资产减值准备等。计提减值准备体现了谨慎性原则，避免高估资产价值。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充法规政策 ==========
            {
                "title": "证券法",
                "category": "法规政策",
                "content": "《中华人民共和国证券法》规范证券发行、交易、登记结算、上市公司收购、证券交易所、证券公司、证券服务机构等行为。现行证券法于2019年修订，2020年3月1日起施行，全面推行注册制，加大违法处罚力度，强化投资者保护。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "个人所得税法",
                "category": "法规政策",
                "content": "《中华人民共和国个人所得税法》规定了个人所得税的纳税人、征税范围、税率、应纳税所得额计算、税收优惠、征收管理等内容。综合所得适用3%-45%超额累进税率，经营所得适用5%-35%超额累进税率，利息股息红利所得、财产租赁所得等适用20%比例税率。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "财政部关于印发《会计基础工作规范》的通知",
                "category": "法规政策",
                "content": "《会计基础工作规范》由财政部制定，对会计机构和会计人员、会计核算、会计监督、内部会计管理制度等会计基础工作作出全面规范。现行版本于1996年发布，2019年修订，是各单位做好会计基础工作的重要依据。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充审计方法 ==========
            {
                "title": "细节测试",
                "category": "审计方法",
                "content": "细节测试是指对各类交易、账户余额和披露的具体细节进行测试，目的是直接识别财务报表认定是否存在错报。细节测试通常用于获取与具体认定相关的审计证据，如检查、观察、询问、函证、重新计算、重新执行等程序。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "控制测试",
                "category": "审计方法",
                "content": "控制测试是指用于评价内部控制在防止或发现并纠正认定层次重大错报方面的运行有效性的审计程序。控制测试并非在任何情况下都需要实施，只有当注册会计师认为控制设计合理、能够防止或发现并纠正认定层次的重大错报时，才有必要实施控制测试。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "穿行测试",
                "category": "审计方法",
                "content": "穿行测试是指注册会计师追踪交易在财务报告信息系统中的处理过程，以验证对业务流程和控制的了解是否准确、完整。穿行测试通常选取一笔或几笔具有代表性的交易，从交易发生开始，一直追踪到最终在财务报表中反映的全过程。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "实质性分析程序",
                "category": "审计方法",
                "content": "实质性分析程序是指用作实质性程序的分析程序，通过研究数据间关系评价财务信息。适用于在一段时期内存在可预期关系的大量交易。与细节测试相比，实质性分析程序能够以更低的成本快速识别错报风险，但精确度有限。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充风险分析 ==========
            {
                "title": "流动性风险",
                "category": "风险分析",
                "content": "流动性风险是指企业无法及时获得充足资金，无法满足到期债务支付和正常经营资金需求的风险。流动性风险是企业面临的最直接风险之一，严重的流动性危机可能导致企业破产。主要通过流动比率、速动比率、现金比率、经营现金流等指标评估。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "市场风险",
                "category": "风险分析",
                "content": "市场风险是指由于市场价格（利率、汇率、股票价格、商品价格）变动而导致企业财务损失的风险。包括利率风险、汇率风险、权益价格风险、商品价格风险等。市场风险通常无法通过企业自身控制完全消除，需要通过套期保值等方式管理。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "信用风险",
                "category": "风险分析",
                "content": "信用风险是指交易对手未能履行合同义务而导致企业损失的风险。主要表现为应收账款坏账风险、借款人违约风险等。信用风险管理方法包括：客户信用评估、信用额度控制、应收账款催收、信用保险、保理等。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "操作风险",
                "category": "风险分析",
                "content": "操作风险是指由于不完善或有问题的内部程序、人员、系统以及外部事件所造成损失的风险。包括内部欺诈、外部欺诈、就业制度和工作场所安全、客户产品和业务操作、实体资产损坏、业务中断和系统故障、执行交割和流程管理等七大类。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充分析方法 ==========
            {
                "title": "趋势分析法",
                "category": "分析方法",
                "content": "趋势分析法是将企业连续两期或多期财务数据进行对比，确定其增减变动的方向、数额和幅度，以揭示企业财务状况和经营成果变动趋势的分析方法。趋势分析可以采用绝对数对比，也可以采用相对数（定基比、环比）对比。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "比率分析法",
                "category": "分析方法",
                "content": "比率分析法是通过计算各种比率指标来确定财务活动变动程度的分析方法。比率指标包括构成比率（部分与总体的关系）、效率比率（投入与产出的关系）、相关比率（相互关联指标的关系）三大类。比率分析是财务分析最常用的方法。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "因素分析法",
                "category": "分析方法",
                "content": "因素分析法是依据分析指标与其影响因素的关系，从数量上确定各因素对分析指标影响方向和影响程度的分析方法。最常用的是连环替代法，依次用各因素的实际数替代基准数，计算各因素变动对指标的影响。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "沃尔评分法",
                "category": "分析方法",
                "content": "沃尔评分法是由亚历山大·沃尔提出的综合评价企业财务状况的方法，将选定的财务比率用线性关系结合起来，分别给定各自的分数比重，然后与标准比率进行比较，确定各项指标得分及总体得分，从而对企业财务状况进行综合评价。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充现金流分析 ==========
            {
                "title": "自由现金流",
                "category": "现金流分析",
                "content": "自由现金流=经营活动现金净流量-资本支出，是企业在满足了维持现有生产能力和扩大再生产投资之后，能够自由支配的现金。自由现金流是衡量企业真实盈利能力和财务健康程度的重要指标，也是企业价值评估的核心参数。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "现金到期债务比",
                "category": "现金流分析",
                "content": "现金到期债务比=经营活动现金净流量/本期到期的债务，反映企业经营活动现金净流入对本期到期债务的保障程度。本期到期债务包括本期到期的长期债务和应付票据。该比率越高，说明企业偿还到期债务的能力越强。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "现金债务总额比",
                "category": "现金流分析",
                "content": "现金债务总额比=经营活动现金净流量/债务总额，反映企业经营活动现金净流入对全部债务的保障程度。该比率越高，说明企业承担债务总额的能力越强，长期偿债能力越好。这是评价企业长期偿债能力的重要现金流指标。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "销售现金比率",
                "category": "现金流分析",
                "content": "销售现金比率=经营活动现金净流量/营业收入，反映企业每实现一元销售收入所能获得的现金净流入。该比率越高，说明企业收入质量越好，货款回收越及时。与销售净利率结合分析，可以判断企业的盈利质量。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "全部资产现金回收率",
                "category": "现金流分析",
                "content": "全部资产现金回收率=经营活动现金净流量/平均资产总额×100%，反映企业运用全部资产获取现金的能力。该比率越高，说明企业资产运营效率越高，获取现金的能力越强。可以与行业平均水平对比，评价企业资产的现金产出效率。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充财务报表分析 ==========
            {
                "title": "所有者权益变动表分析",
                "category": "财务报表分析",
                "content": "所有者权益变动表分析主要包括：所有者权益总量变动分析（资本保值增值率）、所有者权益结构变动分析（各组成部分占比变化）、实收资本变动分析、资本公积变动分析、盈余公积变动分析、未分配利润变动分析等。所有者权益变动表反映了企业资本积累和分配的过程。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "财务报表附注分析",
                "category": "财务报表分析",
                "content": "财务报表附注是对财务报表本身无法或难以充分表达的内容所作的补充说明。附注分析包括：重要会计政策和会计估计变更、或有事项和承诺事项、资产负债表日后事项、关联方关系及其交易、重要资产转让及出售、企业合并分立、重大投资融资活动等。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "合并财务报表",
                "category": "财务概念",
                "content": "合并财务报表是指反映母公司和其全部子公司形成的企业集团整体财务状况、经营成果和现金流量的财务报表。合并财务报表以母公司和子公司个别财务报表为基础，抵销内部交易后编制。合并范围以控制为基础确定。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "关联方交易",
                "category": "财务概念",
                "content": "关联方交易是指关联方之间转移资源、劳务或义务的行为，而不论是否收取价款。关联方包括母子公司、合营企业、联营企业、主要投资者个人及关键管理人员等。关联方交易应当在财务报表附注中充分披露，以保证财务信息的透明度。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "或有事项",
                "category": "财务概念",
                "content": "或有事项是指过去的交易或者事项形成的，其结果须由某些未来事项的发生或不发生才能决定的不确定事项。常见的或有事项包括未决诉讼、未决仲裁、债务担保、产品质量保证、亏损合同、重组义务等。或有负债需要在附注中披露，预计负债需要确认计量。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "资产负债表日后事项",
                "category": "财务概念",
                "content": "资产负债表日后事项是指资产负债表日至财务报告批准报出日之间发生的有利或不利事项。分为调整事项和非调整事项：调整事项是指对资产负债表日已经存在的情况提供了新的或进一步证据的事项，需要调整报表；非调整事项是指资产负债表日后才发生的事项，需在附注中披露。",
                "source": "system",
                "created_by": "system",
            },
            # ========== 补充审计概念 ==========
            {
                "title": "审计重要性",
                "category": "审计方法",
                "content": "审计重要性是指被审计单位财务报表中错报的严重程度，这一程度在特定环境下可能影响财务报表使用者的判断或决策。重要性取决于在具体环境下对错报金额和性质的判断。注册会计师在制定审计计划、执行审计程序、评价审计结果时都需要考虑重要性水平。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "审计风险模型",
                "category": "审计方法",
                "content": "审计风险模型为：审计风险=重大错报风险×检查风险。重大错报风险是指财务报表在审计前存在重大错报的可能性，包括财务报表层次和认定层次。检查风险是指某一认定存在错报，注册会计师实施审计程序后未发现该错报的风险。注册会计师通过降低检查风险来将审计风险降至可接受的低水平。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "审计证据",
                "category": "审计方法",
                "content": "审计证据是指注册会计师为了得出审计结论、形成审计意见而使用的所有信息。审计证据包括构成财务报表基础的会计记录所含有的信息和其他信息。审计证据的特性包括充分性（数量要求）和适当性（质量要求，包括相关性和可靠性）。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "审计工作底稿",
                "category": "审计方法",
                "content": "审计工作底稿是指注册会计师对制定的审计计划、实施的审计程序、获取的相关审计证据，以及得出的审计结论作出的记录。审计工作底稿是审计证据的载体，是注册会计师形成审计意见的直接依据，也是审计质量控制和复核的重要依据。",
                "source": "system",
                "created_by": "system",
            },
            {
                "title": "审计报告意见类型",
                "category": "审计方法",
                "content": "审计报告意见类型包括：无保留意见（财务报表在所有重大方面公允反映）、带强调事项段的无保留意见（存在需要强调的事项但不影响意见）、保留意见（错报影响重大但不具有广泛性，或审计范围受限但不具有广泛性）、否定意见（错报影响重大且具有广泛性）、无法表示意见（审计范围受限影响重大且具有广泛性）。",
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
        # 防止重复构建
        if self._index_building and not force:
            logger.info("[RAG] 索引正在构建中，跳过重复请求")
            return False
        self._index_building = True
        try:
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
        finally:
            self._index_building = False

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

        total = len(visible)

        # 文档块数量：当前架构下每个知识条目对应一个向量化块
        # 无论索引是否已构建，文档块数等于知识条目数
        doc_chunks = total

        # 按来源分类统计
        uploaded_count = sum(
            1 for item in visible
            if item.get("source") == "uploaded_file"
        )
        manual_count = total - uploaded_count

        # 索引状态：ready / building / not_built
        if self._index_built:
            index_status = "ready"
        elif self._index_building:
            index_status = "building"
        else:
            index_status = "not_built"

        return {
            "total_items": total,
            "document_chunks": doc_chunks,
            "total_chunks": doc_chunks,
            "knowledge_items": manual_count,
            "uploaded_items": uploaded_count,
            "index_built": self._index_built,
            "index_building": self._index_building,
            "index_status": index_status,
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
