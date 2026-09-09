import time
import asyncio
from fastapi import APIRouter
from sqlalchemy import text
from app.config import settings
from app.utils.response import success_response
from app.database import SessionLocal

router = APIRouter(prefix="/system", tags=["系统"])

INDICATORS = [
    {"metric_code": "CR", "metric_name": "流动比率", "category": "偿债能力", "formula": "流动资产/流动负债", "unit": "倍", "threshold": "≥1.5"},
    {"metric_code": "QR", "metric_name": "速动比率", "category": "偿债能力", "formula": "(流动资产-存货)/流动负债", "unit": "倍", "threshold": "≥1.0"},
    {"metric_code": "CASH_RATIO", "metric_name": "现金比率", "category": "偿债能力", "formula": "货币资金/流动负债", "unit": "倍", "threshold": "≥0.2"},
    {"metric_code": "ICR", "metric_name": "利息保障倍数", "category": "偿债能力", "formula": "EBIT/利息费用", "unit": "倍", "threshold": "≥3.0"},
    {"metric_code": "DEBT_RATIO", "metric_name": "资产负债率", "category": "偿债能力", "formula": "负债总额/资产总额×100%", "unit": "%", "threshold": "40%-60%"},
    {"metric_code": "DEBT_EQUITY", "metric_name": "产权比率", "category": "偿债能力", "formula": "负债总额/所有者权益", "unit": "倍", "threshold": "≤1.5"},
    {"metric_code": "ROE", "metric_name": "净资产收益率", "category": "盈利能力", "formula": "净利润/平均净资产×100%", "unit": "%", "threshold": "≥10%"},
    {"metric_code": "ROA", "metric_name": "总资产收益率", "category": "盈利能力", "formula": "净利润/平均总资产×100%", "unit": "%", "threshold": "≥5%"},
    {"metric_code": "NPM", "metric_name": "销售净利率", "category": "盈利能力", "formula": "净利润/营业收入×100%", "unit": "%", "threshold": "≥8%"},
    {"metric_code": "GPM", "metric_name": "销售毛利率", "category": "盈利能力", "formula": "(营业收入-营业成本)/营业收入×100%", "unit": "%", "threshold": "≥20%"},
    {"metric_code": "OPEX_RATIO", "metric_name": "期间费用率", "category": "盈利能力", "formula": "期间费用/营业收入×100%", "unit": "%", "threshold": "≤15%"},
    {"metric_code": "EBITDA_M", "metric_name": "EBITDA率", "category": "盈利能力", "formula": "EBITDA/营业收入×100%", "unit": "%", "threshold": "≥15%"},
    {"metric_code": "EPS", "metric_name": "每股收益", "category": "盈利能力", "formula": "净利润/总股本", "unit": "元/股", "threshold": "-"},
    {"metric_code": "AR_TURNOVER", "metric_name": "应收账款周转率", "category": "营运效率", "formula": "营业收入/平均应收账款", "unit": "次", "threshold": "≥5次"},
    {"metric_code": "AR_DAYS", "metric_name": "应收账款周转天数", "category": "营运效率", "formula": "365/应收账款周转率", "unit": "天", "threshold": "≤72天"},
    {"metric_code": "INV_TURNOVER", "metric_name": "存货周转率", "category": "营运效率", "formula": "营业成本/平均存货", "unit": "次", "threshold": "≥4次"},
    {"metric_code": "INV_DAYS", "metric_name": "存货周转天数", "category": "营运效率", "formula": "365/存货周转率", "unit": "天", "threshold": "≤90天"},
    {"metric_code": "TAT", "metric_name": "总资产周转率", "category": "营运效率", "formula": "营业收入/平均总资产", "unit": "次", "threshold": "≥0.5次"},
    {"metric_code": "REV_GROWTH", "metric_name": "营业收入增长率", "category": "成长能力", "formula": "(本期营收-上期营收)/上期营收×100%", "unit": "%", "threshold": "≥8%"},
    {"metric_code": "NP_GROWTH", "metric_name": "净利润增长率", "category": "成长能力", "formula": "(本期净利-上期净利)/上期净利×100%", "unit": "%", "threshold": "≥5%"},
    {"metric_code": "TA_GROWTH", "metric_name": "总资产增长率", "category": "成长能力", "formula": "(本期总资产-上期总资产)/上期总资产×100%", "unit": "%", "threshold": "≥5%"},
    {"metric_code": "OP_GROWTH", "metric_name": "营业利润增长率", "category": "成长能力", "formula": "(本期营业利润-上期营业利润)/上期营业利润×100%", "unit": "%", "threshold": "≥8%"},
    {"metric_code": "EPS_GROWTH", "metric_name": "每股收益增长率", "category": "成长能力", "formula": "(本期EPS-上期EPS)/上期EPS×100%", "unit": "%", "threshold": "≥5%"},
    {"metric_code": "OCF", "metric_name": "经营活动现金流净额", "category": "现金流", "formula": "经营活动现金流入-流出", "unit": "万元", "threshold": ">0"},
    {"metric_code": "OCF_NP", "metric_name": "经营现金流/净利润", "category": "现金流", "formula": "经营现金流净额/净利润", "unit": "倍", "threshold": "≥0.8"},
    {"metric_code": "FCF", "metric_name": "自由现金流", "category": "现金流", "formula": "经营现金流-资本支出", "unit": "万元", "threshold": ">0"},
    {"metric_code": "CASH_RATIO_OP", "metric_name": "现金流动负债比", "category": "现金流", "formula": "经营现金流/流动负债×100%", "unit": "%", "threshold": "≥20%"},
    {"metric_code": "CURRENT_DEBT_RATIO", "metric_name": "流动负债占比", "category": "债务结构", "formula": "流动负债/负债总额×100%", "unit": "%", "threshold": "≤60%"},
    {"metric_code": "LONG_DEBT_RATIO", "metric_name": "长期负债占比", "category": "债务结构", "formula": "长期负债/负债总额×100%", "unit": "%", "threshold": "-"},
    {"metric_code": "FINANCIAL_LEVERAGE", "metric_name": "财务杠杆系数", "category": "债务结构", "formula": "EBIT/(EBIT-利息)", "unit": "倍", "threshold": "≤2.0"},
    {"metric_code": "EQUITY_MULTIPLIER", "metric_name": "权益乘数", "category": "债务结构", "formula": "总资产/净资产", "unit": "倍", "threshold": "≤2.5"},
    {"metric_code": "INT_BURDEN", "metric_name": "利息负担率", "category": "债务结构", "formula": "利息费用/营业收入×100%", "unit": "%", "threshold": "≤5%"},
    {"metric_code": "CURRENT_ASSET_RATIO", "metric_name": "流动资产占比", "category": "资产结构", "formula": "流动资产/总资产×100%", "unit": "%", "threshold": "-"},
    {"metric_code": "FIXED_ASSET_RATIO", "metric_name": "固定资产占比", "category": "资产结构", "formula": "固定资产/总资产×100%", "unit": "%", "threshold": "-"},
    {"metric_code": "WORKING_CAPITAL", "metric_name": "营运资金", "category": "偿债能力", "formula": "流动资产-流动负债", "unit": "万元", "threshold": ">0"},
]

INDUSTRIES = [
    {"code": "manufacturing", "name": "制造业"},
    {"code": "technology", "name": "信息技术服务业"},
    {"code": "trade", "name": "批发零售业"},
    {"code": "service", "name": "商务服务业"},
    {"code": "construction", "name": "建筑业"},
    {"code": "real_estate", "name": "房地产业"},
    {"code": "other", "name": "其他行业"},
]

STATEMENT_TYPES = [
    {"code": "balance_sheet", "name": "资产负债表"},
    {"code": "income_statement", "name": "利润表"},
    {"code": "cash_flow_statement", "name": "现金流量表"},
]

@router.get("/health")
async def health_check():
    """系统健康检查（统一入口，前端使用此接口）
    
    健康状态口径：
    - database、storage 为关键组件，异常时整体状态降级
    - mcp、agent_engine 为可选组件（增强功能），异常时仅组件自身标记 degraded，不影响整体
    """
    status = "healthy"
    components = {}
    
    # 数据库（关键组件）
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        components["database"] = {"status": "healthy"}
    except Exception as e:
        components["database"] = {"status": "unhealthy", "message": str(e)[:200]}
        status = "degraded"
    
    # 存储（关键组件）
    try:
        data_dir = settings.DATA_DIR
        if data_dir and data_dir.exists():
            components["storage"] = {"status": "healthy"}
        else:
            components["storage"] = {"status": "degraded", "message": "数据目录不存在"}
            if status == "healthy":
                status = "degraded"
    except Exception as e:
        components["storage"] = {"status": "unhealthy", "message": str(e)[:200]}
        status = "degraded"
    
    # MCP（可选组件，失败不影响整体）
    try:
        from app.services.mcp_client import get_mcp_client_async
        if settings.MCP_DISABLED:
            components["mcp"] = {"status": "disabled", "optional": True, "message": "MCP已临时禁用"}
        elif settings.LLM_ENABLED:
            try:
                client = await asyncio.wait_for(get_mcp_client_async(), timeout=3.0)
                mcp_healthy = await asyncio.wait_for(client.health_check(), timeout=3.0)
                if mcp_healthy:
                    components["mcp"] = {"status": "healthy", "optional": True}
                else:
                    components["mcp"] = {"status": "degraded", "optional": True, "message": "MCP健康检查失败（非关键组件）"}
            except asyncio.TimeoutError:
                components["mcp"] = {"status": "degraded", "optional": True, "message": "MCP连接超时（非关键组件）"}
            except Exception as e:
                components["mcp"] = {"status": "degraded", "optional": True, "message": str(e)[:200] + "（非关键组件）"}
        else:
            components["mcp"] = {"status": "disabled", "optional": True, "message": "LLM未启用"}
    except Exception:
        components["mcp"] = {"status": "degraded", "optional": True, "message": "MCP检查初始化失败（非关键组件）"}
    
    # Agent引擎（可选组件，失败不影响整体）
    try:
        from app.agents.engine import get_agent_engine_async
        try:
            engine = await get_agent_engine_async()
            cache_stats = engine.get_cache_stats()
            components["agent_engine"] = {"status": "healthy", "optional": True, "cache_stats": cache_stats}
        except Exception as e:
            components["agent_engine"] = {"status": "degraded", "optional": True, "message": str(e)[:200] + "（非关键组件）"}
    except Exception:
        components["agent_engine"] = {"status": "degraded", "optional": True, "message": "Agent引擎检查初始化失败（非关键组件）"}
    
    return success_response({
        "status": status,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "version": settings.VERSION,
        "components": components
    })

@router.get("/config")
async def get_config():
    return success_response({
        "max_file_size_mb": settings.MAX_FILE_SIZE_MB,
        "allowed_extensions": settings.ALLOWED_EXTENSIONS,
        "max_files_per_task": settings.MAX_FILES_PER_TASK,
        "industries": INDUSTRIES,
        "statement_types": STATEMENT_TYPES,
        "coze_enabled": settings.COZE_ENABLED
    })

@router.get("/indicators")
async def get_indicators():
    return success_response({
        "total": len(INDICATORS),
        "indicators": INDICATORS
    })
