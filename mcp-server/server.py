"""
审报通 MCP Server - 财务报表分析工具集

基于 FastMCP 框架构建，为 TRAE CN 版智能体提供财务分析工具能力。
支持从 SQLite 数据库读取真实业务数据，无数据时自动 fallback 到 Demo 数据。

工具列表（共9个）：
    - parse_statement: 解析财务报表文件
    - calculate_metrics: 计算财务指标
    - check_articulation: 执行财务报表勾稽关系校验
    - generate_report: 生成财务分析报告
    - get_task_progress: 获取任务处理进度
    - get_financial_metrics: 查询财务指标详情
    - get_conflict_list: 获取勾稽冲突列表
    - get_report_preview: 获取报告预览内容
    - health_check: 健康检查（验证MCP Server及核心组件运行状态）
"""

import argparse
import importlib.util
import json
import logging
import logging.handlers
import os
import sys
import tempfile
import threading
import time
import urllib.request
import urllib.parse
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# ========== 兼容扣子平台的 Content-Type 修复 ==========
# 扣子 MCP 客户端发送的 Content-Type 是 application/x-www-form-urlencoded，
# 而 FastMCP 的 TransportSecurityMiddleware 和 StreamableHTTPServerTransport
# 都强制要求 application/json。此 monkey-patch 修改两处校验逻辑，同时接受 form-urlencoded 格式。
from mcp.server.transport_security import TransportSecurityMiddleware

_original_validate_content_type = TransportSecurityMiddleware._validate_content_type

def _patched_validate_content_type(self, content_type: str | None) -> bool:
    """Patched: also accept application/x-www-form-urlencoded for Coze compatibility."""
    if content_type and content_type.lower().startswith("application/x-www-form-urlencoded"):
        return True
    return _original_validate_content_type(self, content_type)

TransportSecurityMiddleware._validate_content_type = _patched_validate_content_type

# 同时 patch StreamableHTTPServerTransport 的 _check_content_type
from mcp.server.streamable_http import StreamableHTTPServerTransport

_original_check_content_type = StreamableHTTPServerTransport._check_content_type

def _patched_check_content_type(self, request) -> bool:
    """Patched: also accept application/x-www-form-urlencoded for Coze compatibility."""
    content_type = request.headers.get("content-type", "")
    if content_type.lower().startswith("application/x-www-form-urlencoded"):
        return True
    return _original_check_content_type(self, request)

StreamableHTTPServerTransport._check_content_type = _patched_check_content_type
# ==========================================================

logger = logging.getLogger(__name__)
# 配置日志：同时输出到控制台和文件（文件日志按天滚动，保留7天）
_log_format = "%(asctime)s [%(levelname)s] %(message)s"
_date_format = "%Y-%m-%d %H:%M:%S"
_log_level = logging.INFO

# 创建 logs 目录
_log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(_log_dir, exist_ok=True)

# 配置根日志记录器
_root_logger = logging.getLogger()
_root_logger.setLevel(_log_level)

# 控制台处理器
_console_handler = logging.StreamHandler(sys.stdout)
_console_handler.setLevel(_log_level)
_console_handler.setFormatter(logging.Formatter(_log_format, _date_format))
_root_logger.addHandler(_console_handler)

# 文件处理器（按天滚动，保留7天）
_log_file = os.path.join(_log_dir, "mcp_server.log")
_file_handler = logging.handlers.TimedRotatingFileHandler(
    _log_file,
    when="midnight",
    interval=1,
    backupCount=7,
    encoding="utf-8"
)
_file_handler.setLevel(_log_level)
_file_handler.setFormatter(logging.Formatter(_log_format, _date_format))
_root_logger.addHandler(_file_handler)

logger.setLevel(_log_level)
logger.info(f"[启动] 日志系统初始化完成，日志文件: {_log_file}")

from db import (
    get_task_by_id,
    get_metrics_by_task,
    get_conflicts_by_task,
    get_report_by_task,
    get_audit_results_by_task,
    create_task,
    save_parse_result,
    update_task_status,
    get_statements_data,
    save_metrics_results,
    save_audit_results,
    save_report_result,
)

# 加载环境变量
load_dotenv()

# ========== 财务引擎导入（从 backend 直接加载，绕过 __init__.py 避免触发 SQLAlchemy 依赖） ==========
from types import ModuleType

_ENGINE_INITIALIZED = False
_ENGINE_IMPORT_ERROR = ""

FinanceParser = None
ParseResult = None
ParsedStatement = None
ParsedItem = None
FinanceCalculator = None
CalculationResult = None
CalculatedMetric = None
ArticulationChecker = None
ArticulationResult = None
ArticulationCheckResult = None
ReportGenerator = None
GeneratedReport = None
ReportChapter = None
ReportSection = None
AnalysisService = None
SessionLocal = None


def _ensure_virtual_package(package_name, package_path=None):
    """创建虚拟包模块（不执行 __init__.py）"""
    if package_name in sys.modules:
        return sys.modules[package_name]
    mod = ModuleType(package_name)
    mod.__path__ = [package_path] if package_path else []
    mod.__package__ = package_name
    sys.modules[package_name] = mod
    return mod


def _load_engine_module(module_name, file_path):
    """从文件加载模块，注册到 sys.modules"""
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _init_finance_engines():
    """延迟加载所有财务引擎（Parser + Calculator + Checker + Generator），避免 import 阶段报错"""
    global _ENGINE_INITIALIZED, _ENGINE_IMPORT_ERROR
    global FinanceParser, ParseResult, ParsedStatement, ParsedItem
    global FinanceCalculator, CalculationResult, CalculatedMetric
    global ArticulationChecker, ArticulationResult, ArticulationCheckResult
    global ReportGenerator, GeneratedReport, ReportChapter, ReportSection

    if _ENGINE_INITIALIZED:
        return True

    try:
        backend_path = os.environ.get(
            "BACKEND_PATH",
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
        )
        services_dir = os.path.join(backend_path, "app", "services")

        if not os.path.isdir(services_dir):
            _ENGINE_IMPORT_ERROR = f"后端服务目录不存在: {services_dir}"
            return False

        # 创建虚拟 app 包，绕过 app/__init__.py 和 app/services/__init__.py
        _ensure_virtual_package("app", os.path.join(backend_path, "app"))
        _ensure_virtual_package("app.services", services_dir)
        # app.models 直接加载 __init__.py（让所有 model 类可用）
        models_init = os.path.join(backend_path, "app", "models", "__init__.py")
        if os.path.exists(models_init):
            _load_engine_module("app.models", models_init)

        # 1. 加载 finance_parser（必须先加载，其他模块依赖它）
        parser_file = os.path.join(services_dir, "finance_parser.py")
        if not os.path.exists(parser_file):
            _ENGINE_IMPORT_ERROR = f"解析器文件不存在: {parser_file}"
            return False
        fp_module = _load_engine_module("app.services.finance_parser", parser_file)
        FinanceParser = fp_module.FinanceParser
        ParseResult = fp_module.ParseResult
        ParsedStatement = fp_module.ParsedStatement
        ParsedItem = fp_module.ParsedItem

        # 2. 加载 finance_calculator（checker 依赖它的 FinancialDataProvider）
        calc_file = os.path.join(services_dir, "finance_calculator.py")
        if os.path.exists(calc_file):
            fc_module = _load_engine_module("app.services.finance_calculator", calc_file)
            FinanceCalculator = fc_module.FinanceCalculator
            CalculationResult = fc_module.CalculationResult
            CalculatedMetric = fc_module.CalculatedMetric

        # 3. 加载 articulation_checker（依赖 parser + calculator）
        checker_file = os.path.join(services_dir, "articulation_checker.py")
        if os.path.exists(checker_file):
            ac_module = _load_engine_module("app.services.articulation_checker", checker_file)
            ArticulationChecker = ac_module.ArticulationChecker
            ArticulationResult = ac_module.ArticulationResult
            ArticulationCheckResult = ac_module.ArticulationCheckResult

        # 4. 加载 report_generator（依赖 parser + calculator + checker）
        generator_file = os.path.join(services_dir, "report_generator.py")
        if os.path.exists(generator_file):
            rg_module = _load_engine_module("app.services.report_generator", generator_file)
            ReportGenerator = rg_module.ReportGenerator
            GeneratedReport = rg_module.GeneratedReport
            ReportChapter = rg_module.ReportChapter
            ReportSection = rg_module.ReportSection

        # 5. 加载 database 模块（用于创建 SQLAlchemy session）
        db_file = os.path.join(backend_path, "app", "database.py")
        if os.path.exists(db_file):
            # 需要先设置 DATABASE_URL 环境变量
            from db import get_db_path
            os.environ["DATABASE_URL"] = f"sqlite:///{get_db_path()}"
            db_module = _load_engine_module("app.database", db_file)
            SessionLocal = db_module.SessionLocal

        # 6. 加载 analysis_service（用于生成风险报告）
        analysis_file = os.path.join(services_dir, "analysis_service.py")
        if os.path.exists(analysis_file):
            as_module = _load_engine_module("app.services.analysis_service", analysis_file)
            AnalysisService = as_module.AnalysisService

        _ENGINE_INITIALIZED = True
        return True

    except Exception as e:
        _ENGINE_IMPORT_ERROR = str(e)
        import traceback
        traceback.print_exc()
        return False


# 兼容旧代码（_init_finance_parser 调用）
def _init_finance_parser():
    """兼容旧接口：初始化解析引擎"""
    return _init_finance_engines()

# 初始化 MCP 服务器
server_name = os.environ.get("MCP_SERVER_NAME", "shenbaotong_mcp")
_host = os.environ.get("FASTMCP_HOST", "127.0.0.1")
_port = int(os.environ.get("FASTMCP_PORT", "8000"))
mcp = FastMCP(server_name, host=_host, port=_port)


def _success_response(data: Any = None, message: str = "success") -> Dict[str, Any]:
    return {
        "code": 0,
        "message": message,
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat()
    }


def _error_response(message: str, code: int = -1, data: Any = None) -> Dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat()
    }


# ============ 辅助函数 ============

def _get_category_name(category_key: str) -> str:
    """获取分类的中文名称"""
    mapping = {
        "solvency": "偿债能力",
        "profitability": "盈利能力",
        "operation": "营运效率",
        "growth": "成长能力",
        "cashflow": "现金流",
        "debt": "债务结构",
    }
    return mapping.get(category_key, category_key)


def _calc_composite_score(metrics: List[Dict[str, Any]]) -> int:
    """根据指标计算综合健康度评分"""
    if not metrics:
        return 0
    scores = [m.get("health_score", 60) for m in metrics if m.get("health_score", 0) > 0]
    if not scores:
        return 60
    return int(sum(scores) / len(scores))


def _get_grade_from_score(score: int) -> Dict[str, str]:
    """根据分数获取等级"""
    if score >= 90:
        return {"grade": "excellent", "label": "优秀"}
    elif score >= 75:
        return {"grade": "good", "label": "良好"}
    elif score >= 60:
        return {"grade": "normal", "label": "一般"}
    elif score >= 40:
        return {"grade": "warning", "label": "警告"}
    else:
        return {"grade": "poor", "label": "较差"}


def _get_stage_name(stage: str) -> str:
    """获取阶段中文名"""
    mapping = {
        "pending": "待处理",
        "parsing": "解析文件",
        "parse": "解析文件",
        "uploading": "上传中",
        "analyzing": "指标计算",
        "analyze": "指标计算",
        "metrics": "指标计算",
        "articulation": "勾稽校验",
        "audit": "勾稽校验",
        "generating": "生成报告",
        "generate": "生成报告",
        "report": "生成报告",
        "verifying": "质量校验",
        "verify": "质量校验",
        "completed": "已完成",
        "complete": "已完成",
        "failed": "处理失败",
        "error": "处理失败",
    }
    return mapping.get(stage, stage)


def _get_report_type_name(report_type: str) -> str:
    """获取报告类型的中文名称"""
    mapping = {
        "standard": "标准报告",
        "detailed": "详细报告",
        "brief": "简版报告",
    }
    return mapping.get(report_type, report_type)


# ============ 辅助函数 ============

def _is_url(path: str) -> bool:
    """判断给定路径是否为 HTTP/HTTPS URL"""
    return path.startswith("http://") or path.startswith("https://")


def _build_download_headers(url: str) -> Dict[str, str]:
    """构建下载请求头（模拟浏览器，绕过防盗链）"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "cross-site",
    }

    # 根据域名添加 Referer 和 Origin
    url_lower = url.lower()
    if "coze.cn" in url_lower or "coze.com" in url_lower or "byteintl" in url_lower or "volces.com" in url_lower:
        headers["Referer"] = "https://www.coze.cn/"
        headers["Origin"] = "https://www.coze.cn"
        logger.info("[下载] 检测到扣子/火山域名，添加 Referer 和 Origin")
    elif "doubao.com" in url_lower:
        headers["Referer"] = "https://www.doubao.com/"
        headers["Origin"] = "https://www.doubao.com"
        logger.info("[下载] 检测到豆包域名，添加 Referer 和 Origin")

    return headers


def _download_file_from_url(url: str, max_retries: int = 3) -> Dict[str, Any]:
    """
    从 URL 下载文件到本地临时目录（增强版 V2）

    支持：
    - 浏览器级 User-Agent 和请求头，绕过常见防盗链
    - 自动重试机制（默认3次，指数退避）
    - 自动跟随重定向
    - SSL 证书容错
    - 代理支持（从环境变量读取 HTTP_PROXY / HTTPS_PROXY）
    - 详细调试日志和错误分类

    Args:
        url: 文件的 HTTP/HTTPS URL
        max_retries: 最大重试次数（默认3次）

    Returns:
        成功返回 {"success": True, "file_path": 本地文件路径, "file_name": 文件名, "file_size": 大小}
        失败返回 {"success": False, "error": 错误信息, "error_type": 错误类型}
    """
    import ssl

    last_error = None
    last_error_type = "unknown"

    for attempt in range(1, max_retries + 1):
        attempt_info = f"第{attempt}/{max_retries}次"
        logger.info(f"[下载] {attempt_info}尝试下载: {url[:80]}{'...' if len(url) > 80 else ''}")

        try:
            # 从 URL 解析文件名
            parsed = urllib.parse.urlparse(url)
            file_name = os.path.basename(parsed.path)
            if not file_name or "." not in file_name:
                file_name = f"download_{uuid.uuid4().hex[:8]}.xlsx"
                logger.info(f"[下载] URL中无文件名，使用默认名: {file_name}")

            # 创建临时目录
            temp_dir = os.path.join(tempfile.gettempdir(), "shenbaotong_mcp")
            os.makedirs(temp_dir, exist_ok=True)

            # 生成本地文件路径
            base, ext = os.path.splitext(file_name)
            if not ext:
                ext = ".xlsx"
            local_path = os.path.join(temp_dir, f"{base}_{uuid.uuid4().hex[:6]}{ext}")

            # 构建请求头
            headers = _build_download_headers(url)

            # SSL 上下文（容错）
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            # 代理支持
            proxy_handler = None
            http_proxy = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
            https_proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
            if http_proxy or https_proxy:
                proxies = {}
                if http_proxy:
                    proxies["http"] = http_proxy
                if https_proxy:
                    proxies["https"] = https_proxy
                proxy_handler = urllib.request.ProxyHandler(proxies)
                logger.info(f"[下载] 使用代理: {proxies}")

            # 构建 opener
            if proxy_handler:
                opener = urllib.request.build_opener(proxy_handler, urllib.request.HTTPSHandler(context=ctx))
            else:
                opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))

            # 发送请求
            req = urllib.request.Request(url, headers=headers)
            logger.info(f"[下载] {attempt_info}发送请求...")

            with opener.open(req, timeout=120) as response:
                status_code = response.getcode()
                final_url = response.geturl()
                content_length = response.headers.get("Content-Length", "unknown")
                content_type = response.headers.get("Content-Type", "unknown")

                logger.info(f"[下载] {attempt_info}响应状态: {status_code}")
                logger.info(f"[下载] {attempt_info}最终URL: {final_url[:80]}{'...' if len(final_url) > 80 else ''}")
                logger.info(f"[下载] {attempt_info}Content-Type: {content_type}")
                logger.info(f"[下载] {attempt_info}Content-Length: {content_length}")

                # HTTP 状态码判断
                if status_code == 403:
                    last_error = "HTTP 403 Forbidden: 访问被拒绝，可能是链接过期或权限不足"
                    last_error_type = "forbidden"
                    logger.warning(f"[下载] {attempt_info}{last_error}")
                    if attempt < max_retries:
                        wait_time = 2 ** (attempt - 1)
                        logger.info(f"[下载] 等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                        continue
                    return {"success": False, "error": last_error, "error_type": last_error_type}

                elif status_code == 404:
                    last_error = "HTTP 404 Not Found: 文件不存在或链接已失效"
                    last_error_type = "not_found"
                    logger.warning(f"[下载] {attempt_info}{last_error}")
                    return {"success": False, "error": last_error, "error_type": last_error_type}

                elif status_code >= 500:
                    last_error = f"HTTP {status_code}: 服务器端错误"
                    last_error_type = "server_error"
                    logger.warning(f"[下载] {attempt_info}{last_error}")
                    if attempt < max_retries:
                        wait_time = 2 ** (attempt - 1)
                        logger.info(f"[下载] 等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                        continue
                    return {"success": False, "error": last_error, "error_type": last_error_type}

                elif status_code != 200:
                    last_error = f"下载失败，HTTP状态码: {status_code}"
                    last_error_type = f"http_{status_code}"
                    logger.warning(f"[下载] {attempt_info}{last_error}")
                    if attempt < max_retries:
                        wait_time = 2 ** (attempt - 1)
                        time.sleep(wait_time)
                        continue
                    return {"success": False, "error": last_error, "error_type": last_error_type}

                # 如果是 HTML 页面，不是文件
                if "text/html" in content_type.lower():
                    last_error = f"下载的内容是HTML页面，不是文件（可能需要登录或鉴权）。Content-Type: {content_type}"
                    last_error_type = "html_not_file"
                    logger.warning(f"[下载] {attempt_info}{last_error}")
                    return {"success": False, "error": last_error, "error_type": last_error_type}

                # 读取并保存文件
                data = response.read()
                with open(local_path, "wb") as f:
                    f.write(data)

            # 验证文件
            file_size = os.path.getsize(local_path)
            if not os.path.exists(local_path) or file_size == 0:
                last_error = "下载的文件为空或不存在"
                last_error_type = "empty_file"
                logger.warning(f"[下载] {attempt_info}{last_error}")
                if attempt < max_retries:
                    wait_time = 2 ** (attempt - 1)
                    time.sleep(wait_time)
                    continue
                return {"success": False, "error": last_error, "error_type": last_error_type}

            logger.info(f"[下载] 成功！文件大小: {file_size} bytes, 保存到: {local_path}")
            return {
                "success": True,
                "file_path": local_path,
                "file_name": file_name,
                "file_size": file_size
            }

        except urllib.error.HTTPError as e:
            last_error = f"HTTP错误: {e.code} {e.reason}"
            last_error_type = f"http_{e.code}"
            logger.error(f"[下载] {attempt_info}{last_error}")
            try:
                err_body = e.read().decode("utf-8", errors="replace")[:500]
                logger.error(f"[下载] {attempt_info}错误响应体: {err_body}")
            except:
                pass

            # 4xx 错误不重试（客户端错误）
            if 400 <= e.code < 500 and e.code != 408 and e.code != 429:
                return {"success": False, "error": last_error, "error_type": last_error_type}

            if attempt < max_retries:
                wait_time = 2 ** (attempt - 1)
                logger.info(f"[下载] 等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                continue

        except urllib.error.URLError as e:
            reason_str = str(e.reason)
            last_error = f"URL错误: {reason_str}"
            last_error_type = "url_error"

            # 分类网络错误
            if "timed out" in reason_str.lower() or "timeout" in reason_str.lower():
                last_error_type = "timeout"
                last_error = "连接超时，请检查网络连接或稍后重试"
            elif "connection refused" in reason_str.lower():
                last_error_type = "connection_refused"
                last_error = "连接被拒绝，服务器可能未启动或地址错误"
            elif "name or service not known" in reason_str.lower() or "getaddrinfo" in reason_str.lower():
                last_error_type = "dns_error"
                last_error = "DNS解析失败，请检查网络连接和DNS配置"

            logger.error(f"[下载] {attempt_info}{last_error}")

            if attempt < max_retries:
                wait_time = 2 ** (attempt - 1)
                logger.info(f"[下载] 等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                continue

        except ssl.SSLError as e:
            last_error = f"SSL证书错误: {str(e)}"
            last_error_type = "ssl_error"
            logger.error(f"[下载] {attempt_info}{last_error}")

            if attempt < max_retries:
                wait_time = 2 ** (attempt - 1)
                time.sleep(wait_time)
                continue

        except Exception as e:
            import traceback
            last_error = f"文件下载失败: {str(e)}"
            last_error_type = "unknown"
            logger.error(f"[下载] {attempt_info}{last_error}")
            logger.error(traceback.format_exc())

            if attempt < max_retries:
                wait_time = 2 ** (attempt - 1)
                time.sleep(wait_time)
                continue

    # 所有重试都失败
    logger.error(f"[下载] 所有 {max_retries} 次尝试均失败")
    return {"success": False, "error": last_error, "error_type": last_error_type}


# ============ 工具函数 ============

@mcp.tool(
    name="health_check",
    description="健康检查工具，用于验证MCP Server是否正常运行，以及检查各核心组件（财务引擎、数据库）的状态。"
                "无参数，直接调用即可返回服务状态信息。"
                "可用于排查连接问题、确认服务是否存活。",
)
def health_check() -> Dict[str, Any]:
    """
    健康检查 - 验证 MCP Server 及核心组件状态

    Returns:
        包含服务状态、各组件状态、运行时间等信息
    """
    logger.info("[health_check] 健康检查被调用")

    result = {
        "status": "healthy",
        "server_name": server_name,
        "timestamp": datetime.now().isoformat(),
        "components": {},
    }

    # 1. 检查财务引擎
    try:
        engine_ok = _init_finance_engines()
        result["components"]["finance_engine"] = {
            "status": "ok" if engine_ok else "error",
            "detail": "财务引擎加载成功" if engine_ok else f"财务引擎加载失败: {_ENGINE_IMPORT_ERROR}",
        }
        if not engine_ok:
            result["status"] = "degraded"
    except Exception as e:
        result["components"]["finance_engine"] = {
            "status": "error",
            "detail": str(e),
        }
        result["status"] = "degraded"

    # 2. 检查数据库连接
    try:
        from db import get_db_path
        db_path = get_db_path()
        db_exists = os.path.exists(db_path)
        result["components"]["database"] = {
            "status": "ok" if db_exists else "warning",
            "db_path": db_path,
            "detail": "数据库文件存在" if db_exists else "数据库文件不存在，将使用Demo数据",
        }
    except Exception as e:
        result["components"]["database"] = {
            "status": "error",
            "detail": str(e),
        }
        result["status"] = "degraded"

    # 3. 检查临时目录
    try:
        temp_dir = os.path.join(tempfile.gettempdir(), "shenbaotong_mcp")
        os.makedirs(temp_dir, exist_ok=True)
        result["components"]["temp_dir"] = {
            "status": "ok",
            "path": temp_dir,
        }
    except Exception as e:
        result["components"]["temp_dir"] = {
            "status": "error",
            "detail": str(e),
        }

    # 4. 检查日志目录
    try:
        log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
        log_exists = os.path.isdir(log_dir)
        result["components"]["log_dir"] = {
            "status": "ok" if log_exists else "warning",
            "path": log_dir,
            "detail": "日志目录存在" if log_exists else "日志目录不存在",
        }
    except Exception as e:
        result["components"]["log_dir"] = {
            "status": "error",
            "detail": str(e),
        }

    # 5. 工具列表
    result["available_tools"] = [
        "health_check",
        "parse_statement",
        "calculate_metrics",
        "check_articulation",
        "generate_report",
        "get_task_progress",
        "get_financial_metrics",
        "get_conflict_list",
        "get_report_preview",
    ]

    logger.info(f"[health_check] 检查完成，状态: {result['status']}")
    return _success_response(result)


@mcp.tool(
    name="parse_statement",
    description="【财务分析第一步，必须优先调用】解析财务报表文件，识别报表结构并提取财务数据。"
                "支持本地文件路径和HTTP/HTTPS URL（URL会自动下载到本地）。"
                "适用于资产负债表、利润表、现金流量表的解析。"
                "参数: file_path (str) - 本地文件路径或文件URL, "
                "statement_type (str) - 报表类型：balance_sheet(资产负债表)/income_statement(利润表)/cash_flow_statement(现金流量表)",
)
def parse_statement(file_path: str, statement_type: str) -> Dict[str, Any]:
    """
    解析财务报表文件

    支持资产负债表、利润表、现金流量表的解析，自动识别报表结构和科目映射。
    支持本地文件路径和 HTTP/HTTPS URL（URL 文件会自动下载到本地临时目录）。

    Args:
        file_path: 财务报表文件路径或 HTTP/HTTPS URL
        statement_type: 报表类型：balance_sheet/income_statement/cash_flow_statement

    Returns:
        解析结果，包含识别的财务科目、置信度和文件信息
    """
    original_file_path = file_path
    original_file_name = os.path.basename(file_path) if not _is_url(file_path) else ""
    is_remote_file = _is_url(file_path)

    # ========== 调试日志 ==========
    logger.info("=" * 60)
    logger.info("[parse_statement] 工具被调用")
    logger.info(f"[parse_statement] file_path = {file_path[:100]}{'...' if len(file_path) > 100 else ''}")
    logger.info(f"[parse_statement] statement_type = {statement_type}")
    logger.info(f"[parse_statement] is_remote_file = {is_remote_file}")
    logger.info(f"[parse_statement] file_path长度 = {len(file_path)}")
    # 打印 URL 的域名（用于判断是哪里的文件）
    if is_remote_file:
        parsed = urllib.parse.urlparse(file_path)
        logger.info(f"[parse_statement] URL域名 = {parsed.scheme}://{parsed.netloc}")
        logger.info(f"[parse_statement] URL路径 = {parsed.path[:100]}")
    logger.info("=" * 60)
    # ==============================

    # 如果是 URL，先下载到本地
    if is_remote_file:
        download_result = _download_file_from_url(file_path)
        if not download_result["success"]:
            error_type = download_result.get("error_type", "unknown")
            error_msg = download_result["error"]
            logger.error(f"[parse_statement] 下载失败 (type={error_type}): {error_msg}")

            # 根据错误类型返回更友好的错误码和提示
            error_code_map = {
                "forbidden": 4003,       # 403 禁止访问/链接过期
                "not_found": 4004,       # 404 文件不存在
                "timeout": 4008,         # 连接超时
                "dns_error": 4009,       # DNS解析失败
                "connection_refused": 4010,  # 连接被拒绝
                "server_error": 4005,    # 服务器错误
                "html_not_file": 4006,   # 返回HTML而非文件
                "empty_file": 4007,      # 文件为空
                "ssl_error": 4011,       # SSL证书错误
            }
            error_code = error_code_map.get(error_type, 4001)

            # 构造更详细的错误信息，包含排查建议
            suggestion_map = {
                "forbidden": "文件链接可能已过期或无访问权限，请重新上传文件后再试",
                "not_found": "文件不存在或链接已失效，请重新上传文件",
                "timeout": "网络连接超时，请检查网络连接后重试",
                "dns_error": "DNS解析失败，请检查网络连接和DNS配置",
                "connection_refused": "无法连接到文件服务器，请稍后重试",
                "server_error": "文件服务器暂时不可用，请稍后重试",
                "html_not_file": "链接指向的是网页而非文件，请检查链接是否正确",
                "empty_file": "下载的文件为空，请检查文件是否有效",
                "ssl_error": "SSL证书验证失败，请检查网络环境",
            }
            suggestion = suggestion_map.get(error_type, "请检查文件链接是否正确，或稍后重试")

            full_error = f"{error_msg}。{suggestion}"
            return _error_response(full_error, code=error_code, data={"error_type": error_type, "suggestion": suggestion})
        file_path = download_result["file_path"]
        original_file_name = download_result["file_name"]
        logger.info(f"[parse_statement] 下载成功，本地路径: {file_path}")

    # 验证本地文件是否存在
    if not os.path.exists(file_path):
        return _error_response(f"文件不存在: {file_path}", code=4002)

    # 检查解析器是否可用
    if not _init_finance_engines():
        return _error_response(
            f"解析引擎不可用: {_ENGINE_IMPORT_ERROR}",
            code=4101
        )

    # 创建任务记录
    task_id = create_task(
        task_name=f"解析_{original_file_name}",
        company_name=None,
        report_period=None,
    )
    if not task_id:
        return _error_response("创建任务失败", code=4201)

    try:
        # 调用 FinanceParser 解析
        parser = FinanceParser()
        parse_result = parser.parse_file(file_path)

        # 解析失败处理
        if not parse_result.success:
            update_task_status(task_id, "failed", 0, "failed",
                               error_message=parse_result.error_message)
            return _error_response(
                f"文件解析失败: {parse_result.error_message}",
                code=4003
            )

        if not parse_result.statements or len(parse_result.statements) == 0:
            update_task_status(task_id, "failed", 0, "failed",
                               error_message="未识别到任何财务报表")
            return _error_response(
                "未识别到财务报表，请确认文件包含有效的资产负债表、利润表或现金流量表",
                code=4004
            )

        # 按 statement_type 过滤（如果指定了类型）
        valid_types = ["balance_sheet", "income_statement", "cash_flow_statement"]
        filtered_statements = parse_result.statements
        if statement_type and statement_type in valid_types:
            filtered_statements = [
                s for s in parse_result.statements
                if s.statement_type == statement_type
            ]
            if not filtered_statements:
                # 指定了类型但没匹配到，返回成功但数据为空
                update_task_status(task_id, "parsed", 25, "processing")
                return _success_response({
                    "task_id": task_id,
                    "file_path": file_path,
                    "original_file_path": original_file_path,
                    "file_name": original_file_name,
                    "is_remote_file": is_remote_file,
                    "statement_type": statement_type,
                    "statement_type_name": {
                        "balance_sheet": "资产负债表",
                        "income_statement": "利润表",
                        "cash_flow_statement": "现金流量表"
                    }.get(statement_type, statement_type),
                    "parse_status": "warning",
                    "parse_confidence": 0,
                    "detected_statement_types": [s.statement_type for s in parse_result.statements],
                    "statements_count": 0,
                    "items_count": 0,
                    "parsed_items": [],
                    "warning": f"文件中未找到{statement_type}类型的报表，实际识别到: {[s.statement_name for s in parse_result.statements]}",
                    "parsed_at": datetime.now().isoformat(),
                    "data_source": "real_parse"
                })

        # 将过滤后的报表写回 parse_result（用于保存到DB）
        parse_result.statements = filtered_statements

        # 保存解析结果到数据库
        save_result = save_parse_result(task_id, parse_result)
        if not save_result["success"]:
            update_task_status(task_id, "failed", 0, "failed",
                               error_message=f"数据保存失败: {save_result['error']}")
            return _error_response(
                f"数据保存失败: {save_result['error']}",
                code=4202
            )

        # 更新任务状态为解析完成
        update_task_status(task_id, "parsed", 25, "processing")

        # 计算整体置信度
        all_items = []
        for stmt in filtered_statements:
            all_items.extend(stmt.items)
        avg_confidence = (
            sum(item.confidence for item in all_items) / len(all_items)
            if all_items else 0
        )

        # 构造 parsed_items 摘要（前 20 条）
        parsed_items_summary = []
        item_idx = 0
        for stmt in filtered_statements:
            for item in stmt.items:
                if item_idx >= 20:
                    break
                parsed_items_summary.append({
                    "item_id": item.subject_code,
                    "subject_name": item.subject_name,
                    "subject_code": item.subject_code,
                    "subject_name_raw": item.subject_name_raw,
                    "statement_type": stmt.statement_type,
                    "value": item.value,
                    "value_display": f"{item.value:,.2f}" if item.value is not None else "-",
                    "previous_value": getattr(item, 'previous_value', None),
                    "cell_address": getattr(item, 'cell_address', ''),
                    "line_no": str(getattr(item, 'row', '')),
                    "confidence": item.confidence,
                })
                item_idx += 1
            if item_idx >= 20:
                break

        # 构造返回数据
        result_data = {
            "task_id": task_id,
            "file_path": file_path,
            "original_file_path": original_file_path,
            "file_name": original_file_name,
            "is_remote_file": is_remote_file,
            "statement_type": statement_type,
            "statement_type_name": {
                "balance_sheet": "资产负债表",
                "income_statement": "利润表",
                "cash_flow_statement": "现金流量表"
            }.get(statement_type, statement_type),
            "parse_status": "parsed",
            "parse_confidence": round(avg_confidence * 100, 1),
            "detected_statement_types": [s.statement_type for s in filtered_statements],
            "statements_count": len(filtered_statements),
            "items_count": len(all_items),
            "all_items_count": len(all_items),
            "parsed_items": parsed_items_summary,
            "statements": [
                {
                    "statement_type": s.statement_type,
                    "statement_name": s.statement_name,
                    "sheet_name": s.sheet_name,
                    "items_count": s.total_items,
                    "parse_confidence": round(s.parse_confidence * 100, 1),
                }
                for s in filtered_statements
            ],
            "uploaded_at": datetime.now().isoformat(),
            "parsed_at": datetime.now().isoformat(),
            "data_source": "real_parse"
        }

        return _success_response(result_data)

    except Exception as e:
        update_task_status(task_id, "failed", 0, "failed",
                           error_message=f"解析异常: {str(e)}")
        return _error_response(
            f"解析异常: {str(e)}",
            code=4005
        )


def _build_statements_from_db(task_id: int):
    """
    从数据库读取解析数据，构建 ParsedStatement 对象列表，供 FinanceCalculator 使用
    
    Returns:
        List[ParsedStatement] 或 None（如果没有数据）
    """
    statements_data = get_statements_data(task_id)
    if not statements_data:
        return None

    if not _init_finance_engines():
        return None

    statements = []
    for stmt_dict in statements_data:
        items = []
        for item_dict in stmt_dict["items"]:
            item = ParsedItem(
                subject_name=item_dict["subject_name"],
                subject_code=item_dict.get("subject_code", ""),
                subject_name_raw=item_dict.get("subject_name_raw", ""),
                value=item_dict.get("value"),
                previous_value=item_dict.get("previous_value"),
                cell_address=item_dict.get("cell_address", ""),
                row=item_dict.get("row") or 0,
                col=item_dict.get("col") or 0,
                confidence=item_dict.get("confidence", 0.0),
            )
            items.append(item)

        stmt = ParsedStatement(
            statement_type=stmt_dict["statement_type"],
            statement_name=stmt_dict.get("statement_name", ""),
            sheet_name=stmt_dict.get("sheet_name", ""),
            items=items,
            total_items=len(items),
            parse_confidence=0.9,
            currency_unit=stmt_dict.get("currency_unit", "元"),
        )
        statements.append(stmt)

    return statements


def _calc_real_metrics(task_id: int, metric_categories: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
    """
    使用 FinanceCalculator 真实计算指标，并保存到数据库
    
    Returns:
        构造好的结果字典（与 calculate_metrics 返回格式一致），失败返回 None
    """
    if not _init_finance_engines() or FinanceCalculator is None:
        return None

    # 从 DB 重建 ParsedStatement 列表
    statements = _build_statements_from_db(task_id)
    if not statements:
        return None

    # 更新任务状态
    update_task_status(task_id, stage="analyzing", progress=40.0)

    # 调用 FinanceCalculator 计算
    # 将中文分类转换为计算器需要的参数（计算器内部使用中文分类名）
    categories_param = None
    if metric_categories:
        # 计算器接收中文分类名，metric_categories 传的是英文key
        cat_mapping = {
            "solvency": "偿债能力",
            "profitability": "盈利能力",
            "operation": "营运效率",
            "growth": "成长能力",
            "cashflow": "现金流",
            "debt": "债务结构",
        }
        categories_param = [cat_mapping.get(c, c) for c in metric_categories]

    try:
        calc = FinanceCalculator()
        calc_result = calc.calculate(statements, categories=categories_param)
        
        if not calc_result.success:
            update_task_status(task_id, stage="analyzing", progress=40.0,
                             status="failed", error_message=calc_result.error)
            return None

        # 保存计算结果到 DB
        save_result = save_metrics_results(task_id, calc_result.metrics)
        if not save_result["success"]:
            logger.warning(f"保存指标结果到DB失败: {save_result['error']}")

        # 更新任务状态
        update_task_status(task_id, stage="analyzed", progress=50.0)

        # 构造返回数据（直接从 DB 读回，保证格式一致）
        metrics = get_metrics_by_task(task_id)
        if metric_categories:
            metrics = [
                m for m in metrics
                if m.get("metric_category_key", "") in metric_categories
                or m.get("category", "") in metric_categories
            ]
        return _build_metrics_response(task_id, metrics, data_source="real_calculated")

    except Exception as e:
        import traceback
        traceback.print_exc()
        update_task_status(task_id, stage="analyzing", progress=40.0,
                         status="failed", error_message=f"指标计算异常: {str(e)}")
        return None


def _build_metrics_response(task_id: int, metrics: List[Dict[str, Any]], data_source: str = "database") -> Dict[str, Any]:
    """
    根据指标列表构造标准响应格式
    """
    if not metrics:
        metrics = []

    # 按类别分组统计
    categories_dict: Dict[str, List[Dict[str, Any]]] = {}
    for m in metrics:
        cat_key = m.get("metric_category_key", m.get("category", "other"))
        if cat_key not in categories_dict:
            categories_dict[cat_key] = []
        categories_dict[cat_key].append(m)

    metric_categories_list = []
    category_scores = {}
    for cat_key, cat_metrics in categories_dict.items():
        cat_name = _get_category_name(cat_key)
        cat_score = _calc_composite_score(cat_metrics)
        cat_grade = _get_grade_from_score(cat_score)
        metric_categories_list.append({
            "category_key": cat_key,
            "category_name": cat_name,
            "count": len(cat_metrics)
        })
        category_scores[cat_key] = {
            "score": cat_score,
            "grade": cat_grade["grade"],
            "label": cat_grade["label"]
        }

    healthy_count = sum(1 for m in metrics if m.get("health_status") in ["good", "excellent"])
    warning_count = sum(1 for m in metrics if m.get("health_status") in ["warning", "normal"])
    poor_count = sum(1 for m in metrics if m.get("health_status") in ["poor", "danger"])

    composite_score = _calc_composite_score(metrics)
    composite_grade = _get_grade_from_score(composite_score)

    return {
        "task_id": task_id,
        "total_metrics": len(metrics),
        "healthy_count": healthy_count,
        "warning_count": warning_count,
        "poor_count": poor_count,
        "composite_score": composite_score,
        "composite_grade": composite_grade["grade"],
        "composite_grade_label": composite_grade["label"],
        "metric_categories": metric_categories_list,
        "category_scores": category_scores,
        "metrics": metrics,
        "calculated_at": datetime.now().isoformat(),
        "data_source": data_source
    }


@mcp.tool(
    name="calculate_metrics",
    description="计算财务指标，包括偿债能力、盈利能力、营运效率、成长能力、现金流、债务结构等。"
                "参数: task_id (int) - 任务ID, metric_categories (list, 可选) - 指标分类列表",
)
def calculate_metrics(task_id: int, metric_categories: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    计算财务指标

    基于解析后的财务报表数据，计算六大类财务指标，并进行健康度评估。
    优先从数据库读取已计算的指标数据；若无数据，则自动调用 FinanceCalculator 真实计算并保存到数据库。

    Args:
        task_id: 任务ID
        metric_categories: 指标分类列表，可选值：solvency/profitability/operation/growth/cashflow/debt

    Returns:
        指标计算结果，包含综合评分、分类评分和详细指标列表
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] calculate_metrics", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"  metric_categories = {metric_categories}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 1. 先尝试从数据库读取已计算的指标
        metrics = get_metrics_by_task(task_id)
        
        if metrics and len(metrics) > 0:
            # 按分类筛选
            if metric_categories:
                metrics = [
                    m for m in metrics
                    if m.get("metric_category_key", "") in metric_categories
                    or m.get("category", "") in metric_categories
                ]
            result_data = _build_metrics_response(task_id, metrics, data_source="database")
            return _success_response(result_data)
        
        # 2. 数据库无指标数据，尝试真实计算
        real_result = _calc_real_metrics(task_id, metric_categories)
        if real_result is not None:
            return _success_response(real_result)

        # 3. 真实计算也失败（引擎不可用/无解析数据），返回错误提示而非 demo 数据
        task = get_task_by_id(task_id)
        if not task:
            return _error_response(f"任务 {task_id} 不存在，请先调用 parse_statement 解析财务报表", code=4301)

        return _error_response(
            "该任务尚未解析财务报表或指标计算失败，请先调用 parse_statement 上传并解析报表文件",
            code=4302
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return _error_response(f"计算财务指标失败: {str(e)}", code=4300)


def _check_real_articulation(task_id: int) -> Optional[Dict[str, Any]]:
    """
    使用 ArticulationChecker 真实执行勾稽校验，并保存结果到数据库

    Returns:
        构造好的结果字典，失败返回 None
    """
    if not _init_finance_engines() or ArticulationChecker is None:
        return None

    # 从 DB 重建 ParsedStatement 列表
    statements = _build_statements_from_db(task_id)
    if not statements:
        return None

    # 更新任务状态
    update_task_status(task_id, stage="articulation", progress=65.0)

    try:
        checker = ArticulationChecker()
        audit_result = checker.check(statements)

        if not audit_result.success:
            update_task_status(task_id, stage="articulation", progress=65.0,
                             status="failed", error_message=audit_result.error_message)
            return None

        # 保存到 DB
        save_result = save_audit_results(task_id, audit_result)
        if not save_result["success"]:
            logger.warning(f"保存校验结果到DB失败: {save_result['error']}")

        # 更新任务状态
        update_task_status(task_id, stage="audited", progress=75.0)

        # 从 DB 读回数据，构造响应
        audits = get_audit_results_by_task(task_id)
        conflicts = get_conflicts_by_task(task_id)
        return _build_audit_response(task_id, audits, conflicts, audit_result, data_source="real_checked")

    except Exception as e:
        import traceback
        traceback.print_exc()
        update_task_status(task_id, stage="articulation", progress=65.0,
                         status="failed", error_message=f"勾稽校验异常: {str(e)}")
        return None


def _build_audit_response(
    task_id: int,
    audits: List[Dict[str, Any]],
    conflicts: List[Dict[str, Any]],
    audit_result: Any = None,
    data_source: str = "database"
) -> Dict[str, Any]:
    """
    构造勾稽校验的标准响应格式
    """
    total = len(audits)
    passed = sum(1 for a in audits if a.get("status") == "passed")
    warning = sum(1 for a in audits if a.get("status") == "warning")
    failed = sum(1 for a in audits if a.get("status") == "failed")
    pass_rate = round(passed / total * 100, 1) if total > 0 else 0

    return {
        "task_id": task_id,
        "total_checked": total,
        "passed_count": passed,
        "warning_count": warning,
        "failed_count": failed,
        "pass_rate": pass_rate,
        "audit_results": audits,
        "conflicts": conflicts,
        "summary": {
            "overall_status": "passed" if failed == 0 else ("warning" if warning > 0 else "failed"),
            "blocking_issues": sum(1 for a in audits if a.get("is_blocking") and a.get("status") == "failed"),
        },
        "checked_at": datetime.now().isoformat(),
        "data_source": data_source,
    }


def _serialize_report_to_markdown(report: Any) -> str:
    """
    将 GeneratedReport 序列化为 Markdown 文本
    """
    lines = []

    # 标题
    lines.append(f"# {report.report_title}")
    lines.append("")
    lines.append(f"> 报告编号：{report.report_no}  ")
    lines.append(f"> 生成时间：{report.generation_time}  ")
    if report.quality_score:
        lines.append(f"> 质量评分：{report.quality_score:.1f}分")
    lines.append("")

    # 摘要
    if report.summary:
        lines.append("## 摘要")
        lines.append("")
        lines.append(report.summary)
        lines.append("")

    # 章节
    for chapter in report.chapters:
        ch_no = chapter.chapter_no
        ch_title = chapter.chapter_title
        lines.append(f"## {ch_no}. {ch_title}")
        lines.append("")

        if chapter.summary:
            lines.append(f"**{chapter.summary}**")
            lines.append("")

        for section in chapter.sections:
            sec_no = section.section_no
            sec_title = section.section_title
            lines.append(f"### {sec_no} {sec_title}")
            lines.append("")
            if section.content:
                lines.append(section.content)
                lines.append("")

    return "\n".join(lines)


def _generate_real_report(task_id: int, report_type: str = "standard") -> Optional[Dict[str, Any]]:
    """
    使用 ReportGenerator 真实生成财务分析报告，并保存到数据库

    Returns:
        构造好的结果字典，失败返回 None
    """
    if not _init_finance_engines() or ReportGenerator is None:
        return None

    # 从 DB 重建 ParsedStatement 列表
    statements = _build_statements_from_db(task_id)
    if not statements:
        return None

    # 获取公司名称和报告期间
    task = get_task_by_id(task_id)
    company_name = task.get("company_name", "") if task else ""
    report_period = task.get("report_period", "") if task else ""

    # 更新任务状态
    update_task_status(task_id, stage="generating", progress=85.0)

    try:
        # 重新计算指标和校验（直接从 statements 计算，不写入 DB，快速得到 CalculationResult/ArticulationResult 对象）
        calc = FinanceCalculator()
        calc_result = calc.calculate(statements)

        checker = ArticulationChecker()
        audit_result = checker.check(statements)

        # 生成报告
        generator = ReportGenerator()
        report = generator.generate(
            calc_result, audit_result, statements,
            report_type=report_type,
            company_name=company_name,
            report_period=report_period,
        )

        if not report.success:
            update_task_status(task_id, stage="generating", progress=85.0,
                             status="failed", error_message=report.error_message)
            return None

        # 构造结构化章节数据
        chapters_data = []
        for ch in report.chapters:
            sections_data = []
            for sec in ch.sections:
                sections_data.append({
                    "section_no": sec.section_no,
                    "section_title": sec.section_title,
                    "content": sec.content,
                })
            chapters_data.append({
                "chapter_no": ch.chapter_no,
                "chapter_title": ch.chapter_title,
                "summary": ch.summary,
                "sections": sections_data,
            })

        # 序列化为 Markdown
        content_md = _serialize_report_to_markdown(report)

        # 序列化为 JSON
        chapters_json_str = json.dumps(chapters_data, ensure_ascii=False)

        # 保存到 DB
        save_result = save_report_result(task_id, report, content_md, chapters_json_str)
        if not save_result["success"]:
            logger.warning(f"保存报告到DB失败: {save_result['error']}")

        # ========== 同时生成风险分析报告 ==========
        risk_report_id = None
        try:
            if AnalysisService is not None and SessionLocal is not None:
                task_info = get_task_by_id(task_id)
                user_id = task_info.get("user_id") if task_info else None
                industry_type = task_info.get("industry_type", "") if task_info else ""
                
                db_session = SessionLocal()
                try:
                    service = AnalysisService(db=db_session)
                    risk_report_id = service._generate_risk_report(
                        db=db_session,
                        task_id=task_id,
                        calc_result=calc_result,
                        articulation_result=audit_result,
                        company_name=company_name,
                        report_period=report_period,
                        industry_type=industry_type,
                        user_id=user_id,
                    )
                    logger.info(f"[MCP] 风险报告生成成功: risk_report_id={risk_report_id}")
                finally:
                    db_session.close()
        except Exception as e:
            logger.warning(f"[MCP] 风险报告生成失败(非阻塞): {e}")
            import traceback
            traceback.print_exc()

        # 更新任务状态为完成
        update_task_status(task_id, stage="completed", progress=100.0, status="completed")

        return {
            "task_id": task_id,
            "report_id": save_result.get("report_id"),
            "report_no": report.report_no,
            "report_title": report.report_title,
            "report_type": report.report_type,
            "company_name": report.company_name,
            "report_period": report.report_period,
            "summary": report.summary,
            "content": content_md,
            "total_words": report.total_words,
            "total_citations": report.total_citations,
            "quality_score": report.quality_score,
            "chapters": chapters_data,
            "generated_at": report.generation_time,
            "data_source": "real_generated",
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        update_task_status(task_id, stage="generating", progress=85.0,
                         status="failed", error_message=f"报告生成异常: {str(e)}")
        return None


@mcp.tool(
    name="check_articulation",
    description="执行财务报表勾稽关系校验，检查G01-G08共8项核心勾稽关系。"
                "参数: task_id (int) - 任务ID",
)
def check_articulation(task_id: int) -> Dict[str, Any]:
    """
    勾稽校验

    执行G01-G08共8项核心勾稽关系校验，包括算术勾稽、恒等式校验、跨表勾稽等。
    优先从数据库读取已校验的结果；若无数据，则自动调用 ArticulationChecker 真实校验并保存到数据库。

    Args:
        task_id: 任务ID

    Returns:
        校验结果，包含G01-G08各项校验状态和冲突详情
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] check_articulation", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 1. 先尝试从数据库读取已有校验结果
        audit_results = get_audit_results_by_task(task_id)
        conflicts = get_conflicts_by_task(task_id)
        
        if audit_results and len(audit_results) > 0:
            result_data = _build_audit_response(task_id, audit_results, conflicts, data_source="database")
            return _success_response(result_data)
        
        # 2. 数据库无数据，执行真实校验
        real_result = _check_real_articulation(task_id)
        if real_result is not None:
            return _success_response(real_result)

        # 3. 校验也失败（引擎不可用/无解析数据），返回错误提示
        task = get_task_by_id(task_id)
        if not task:
            return _error_response(f"任务 {task_id} 不存在，请先调用 parse_statement 解析财务报表", code=4401)

        return _error_response(
            "该任务尚未解析财务报表或校验失败，请先调用 parse_statement 上传并解析报表文件",
            code=4402
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return _error_response(f"勾稽校验失败: {str(e)}", code=4400)


@mcp.tool(
    name="generate_report",
    description="生成财务分析报告，支持标准报告、详细报告、简版报告三种类型。"
                "报告生成需要1-3分钟，调用后立即返回处理中状态，请通过get_task_progress轮询进度。"
                "参数: task_id (int) - 任务ID, report_type (str) - 报告类型：standard/detailed/brief",
)
def generate_report(task_id: int, report_type: str = "standard") -> Dict[str, Any]:
    """
    生成报告（异步模式）

    基于财务指标计算和勾稽校验结果，生成完整的财务分析报告。
    优先从数据库读取已生成的报告；若无数据，则在后台线程中异步生成。
    会自动前置触发指标计算和勾稽校验（如果尚未执行）。

    注意：报告生成需要1-3分钟，调用后立即返回处理中状态。
    请通过 get_task_progress 工具轮询进度，完成后通过 get_report_preview 获取结果。

    Args:
        task_id: 任务ID
        report_type: 报告类型：standard/detailed/brief

    Returns:
        报告生成状态，包含任务ID、当前状态和预计时间
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] generate_report", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"  report_type = {report_type}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 1. 先尝试从数据库读取已有报告
        report = get_report_by_task(task_id)
        
        if report and report.get("content"):
            # 数据库中有完整内容，直接返回
            metrics = get_metrics_by_task(task_id)
            conflicts = get_conflicts_by_task(task_id)
            audits = get_audit_results_by_task(task_id)

            result_data = {
                "report_id": report.get("report_id", report.get("id")),
                "task_id": task_id,
                "report_no": report.get("report_no", ""),
                "report_title": report.get("report_title", report.get("title", "")),
                "report_type": report.get("report_type", report_type),
                "report_type_name": _get_report_type_name(report.get("report_type", report_type)),
                "company_name": report.get("company_name", ""),
                "report_period": report.get("report_period", ""),
                "summary": report.get("summary", report.get("report_summary", "")),
                "content": report.get("content", ""),
                "total_words": report.get("total_words", 0),
                "total_citations": report.get("total_citations", 0),
                "quality_score": report.get("quality_score"),
                "metric_count": len(metrics),
                "conflict_count": len(conflicts),
                "audit_count": len(audits),
                "chapters": report.get("chapters", []),
                "generated_at": report.get("generated_at", ""),
                "data_source": "database",
                "status": "completed"
            }
            return _success_response(result_data)
        
        # 2. 检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _error_response(f"任务 {task_id} 不存在，请先调用 parse_statement 解析财务报表", code=4501)
        
        # 3. 检查是否已经在生成中（防止重复触发）
        task_status = task.get("task_status", task.get("status", ""))
        current_stage = task.get("current_stage", "")
        if current_stage == "generating" and task_status == "processing":
            # 已经在生成中，直接返回处理中
            return _success_response({
                "task_id": task_id,
                "status": "processing",
                "current_stage": "generating",
                "progress_percent": task.get("progress_percent", 85),
                "message": "报告正在生成中，请通过 get_task_progress 轮询进度",
                "estimated_seconds": 120
            })
        
        # 4. 异步生成报告（后台线程）
        def _generate_in_background():
            """后台线程中生成报告"""
            try:
                logger.info(f"[后台生成] 任务 {task_id} 开始生成报告")
                
                # 自动前置：如果还没有指标数据，先计算
                metrics_existing = get_metrics_by_task(task_id)
                if not metrics_existing:
                    calc_res = _calc_real_metrics(task_id)
                    if calc_res is None:
                        update_task_status(task_id, stage="generating", progress=85.0,
                                         status="failed", error_message="指标计算失败")
                        return
                
                # 自动前置：如果还没有校验数据，先校验
                audits_existing = get_audit_results_by_task(task_id)
                if not audits_existing:
                    audit_res = _check_real_articulation(task_id)
                    if audit_res is None:
                        update_task_status(task_id, stage="generating", progress=85.0,
                                         status="failed", error_message="勾稽校验失败")
                        return
                
                # 生成报告
                real_result = _generate_real_report(task_id, report_type)
                if real_result is not None:
                    logger.info(f"[后台生成] 任务 {task_id} 报告生成成功")
                else:
                    logger.error(f"[后台生成] 任务 {task_id} 报告生成失败")
            except Exception as e:
                import traceback
                logger.error(f"[后台生成] 任务 {task_id} 报告生成异常: {str(e)}")
                logger.error(traceback.format_exc())
                update_task_status(task_id, stage="generating", progress=85.0,
                                 status="failed", error_message=f"报告生成异常: {str(e)}")
        
        # 先更新状态为生成中
        update_task_status(task_id, stage="generating", progress=85.0, status="processing")
        
        # 启动后台线程
        thread = threading.Thread(target=_generate_in_background, daemon=True)
        thread.start()
        
        logger.info(f"任务 {task_id} 报告生成已启动（异步模式）")
        
        # 立即返回处理中状态
        return _success_response({
            "task_id": task_id,
            "status": "processing",
            "current_stage": "generating",
            "progress_percent": 85,
            "message": "报告生成中，预计需要1-3分钟。请通过 get_task_progress 工具轮询进度，完成后使用 get_report_preview 获取报告内容。",
            "estimated_seconds": 120,
            "tip": "请每隔15-30秒调用一次 get_task_progress 查看进度，当 progress_percent=100 且 status=completed 时表示完成"
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return _error_response(f"生成报告失败: {str(e)}", code=4500)


@mcp.tool(
    name="get_task_progress",
    description="获取任务处理进度，包括解析、指标计算、勾稽校验、报告生成等阶段。"
                "参数: task_id (int) - 任务ID",
)
def get_task_progress(task_id: int) -> Dict[str, Any]:
    """
    获取任务进度

    查询财务分析任务的当前处理阶段和进度百分比。
    优先从数据库读取真实任务状态，无数据时返回 Demo 数据。

    Args:
        task_id: 任务ID

    Returns:
        任务进度状态，包含当前阶段、进度百分比和阶段历史
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] get_task_progress", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 尝试从数据库读取真实数据
        task = get_task_by_id(task_id)
        
        if task:
            task_status = task.get("task_status", task.get("status", "pending"))
            current_stage = task.get("current_stage", "pending")
            progress_percent = task.get("progress_percent", 0)
            
            # 构造阶段列表
            stages_order = ["parse", "analyze", "articulation", "report", "complete"]
            stages = []
            
            for i, stage in enumerate(stages_order):
                stage_progress = 0
                stage_status = "pending"
                stage_name = _get_stage_name(stage)
                
                # 根据整体进度计算各阶段状态
                stage_start = i * 25  # 每个阶段25%
                stage_end = (i + 1) * 25
                
                if progress_percent >= stage_end:
                    stage_progress = 100
                    stage_status = "completed"
                elif progress_percent >= stage_start:
                    stage_progress = int((progress_percent - stage_start) / 25 * 100)
                    stage_status = "processing"
                
                stages.append({
                    "stage": stage,
                    "stage_name": stage_name,
                    "status": stage_status,
                    "progress_percent": stage_progress,
                    "started_at": task.get("created_at", "") if stage_status != "pending" else "",
                    "completed_at": task.get("updated_at", "") if stage_status == "completed" else "",
                    "duration_seconds": 0
                })
            
            # 如果任务已完成，设置所有阶段为completed
            if task_status in ["completed", "complete"] or progress_percent >= 100:
                for s in stages:
                    s["status"] = "completed"
                    s["progress_percent"] = 100
            
            result_data = {
                "task_id": task_id,
                "task_status": task_status,
                "current_stage": current_stage,
                "current_stage_name": _get_stage_name(current_stage),
                "progress_percent": progress_percent if progress_percent <= 100 else 100,
                "message": _get_stage_name(current_stage),
                "stages": stages,
                "progress_events": [
                    {
                        "stage": current_stage,
                        "stage_name": _get_stage_name(current_stage),
                        "progress_percent": progress_percent,
                        "message": f"当前进度：{progress_percent}%",
                        "timestamp": task.get("updated_at", datetime.now().isoformat())
                    }
                ],
                "result_summary": {
                    "files_uploaded": task.get("file_count", 0),
                    "files_parsed": len(get_statements_data(task_id)) if progress_percent >= 25 else 0,
                    "metrics_calculated": len(get_metrics_by_task(task_id)),
                    "conflicts_found": len(get_conflicts_by_task(task_id)),
                    "audits_passed": sum(1 for a in get_audit_results_by_task(task_id) if a.get("status") == "passed"),
                    "report_generated": get_report_by_task(task_id) is not None,
                },
                "created_at": task.get("created_at", ""),
                "updated_at": task.get("updated_at", datetime.now().isoformat()),
                "data_source": "database"
            }
            
            return _success_response(result_data)
        
        # Fallback: 数据库无数据，返回 Demo 数据
        demo_data = {
            "task_id": task_id,
            "task_status": "completed",
            "current_stage": "complete",
            "current_stage_name": "已完成",
            "progress_percent": 100,
            "message": "处理完成",
            "stages": [
                {
                    "stage": "parse",
                    "stage_name": "解析文件",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:00Z",
                    "completed_at": "2025-01-15T10:38:10Z",
                    "duration_seconds": 10
                },
                {
                    "stage": "analyze",
                    "stage_name": "指标计算",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:10Z",
                    "completed_at": "2025-01-15T10:38:18Z",
                    "duration_seconds": 8
                },
                {
                    "stage": "articulation",
                    "stage_name": "勾稽校验",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:15Z",
                    "completed_at": "2025-01-15T10:38:20Z",
                    "duration_seconds": 5
                },
                {
                    "stage": "report",
                    "stage_name": "生成报告",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:20Z",
                    "completed_at": "2025-01-15T10:38:30Z",
                    "duration_seconds": 10
                },
                {
                    "stage": "complete",
                    "stage_name": "已完成",
                    "status": "completed",
                    "progress_percent": 100,
                    "started_at": "2025-01-15T10:38:30Z",
                    "completed_at": "2025-01-15T10:38:30Z",
                    "duration_seconds": 0
                }
            ],
            "progress_events": [
                {
                    "stage": "parse",
                    "stage_name": "解析文件",
                    "progress_percent": 5,
                    "message": "正在识别文件格式...",
                    "timestamp": "2025-01-15T10:38:00Z"
                },
                {
                    "stage": "parse",
                    "stage_name": "解析文件",
                    "progress_percent": 45,
                    "message": "正在执行科目智能映射...",
                    "timestamp": "2025-01-15T10:38:09Z"
                },
                {
                    "stage": "analyze",
                    "stage_name": "指标计算",
                    "progress_percent": 55,
                    "message": "正在计算盈利能力指标...",
                    "timestamp": "2025-01-15T10:38:12Z"
                },
                {
                    "stage": "complete",
                    "progress_percent": 100,
                    "message": "处理完成",
                    "report_id": 4001,
                    "timestamp": "2025-01-15T10:38:30Z"
                }
            ],
            "result_summary": {
                "files_uploaded": 3,
                "files_parsed": 3,
                "metrics_calculated": 32,
                "conflicts_found": 3,
                "report_generated": True,
                "report_id": 4001
            },
            "created_at": "2025-01-15T10:38:00Z",
            "updated_at": datetime.now().isoformat(),
            "data_source": "demo"
        }

        return _success_response(demo_data)
        
    except Exception as e:
        return _success_response({
            "error": f"获取任务进度失败: {str(e)}",
            "task_id": task_id,
            "task_status": "unknown",
            "progress_percent": 0
        })


# ============ 工具：财务指标详情查询 ============

@mcp.tool(
    name="get_financial_metrics",
    description="查询财务指标详情，按类别返回具体指标数据、评价和基准对比。"
                "支持盈利能力、偿债能力、营运能力、成长能力、现金流、债务结构六大类。"
                "参数: task_id (int) - 任务ID, category (str, 可选) - 指标类别",
)
def get_financial_metrics(task_id: int, category: Optional[str] = None) -> Dict[str, Any]:
    """
    查询财务指标详情
    
    从数据库读取指定任务的财务指标数据，支持按类别筛选。
    返回指标名称、数值、单位、评价、基准值和行业平均值。
    
    Args:
        task_id: 任务ID
        category: 指标类别，可选值：profitability/solvency/operation/growth/cashflow/debt
    
    Returns:
        指标列表，按类别分组返回
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] get_financial_metrics", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"  category = {category}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 先检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _success_response({
                "task_id": task_id,
                "total_count": 0,
                "categories": {},
                "metrics": [],
                "message": f"任务 {task_id} 不存在"
            })
        
        # 查询指标数据
        metrics = get_metrics_by_task(task_id, category)
        
        # 按类别分组
        categories = {}
        for m in metrics:
            cat = m.get("category", "other")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(m)
        
        return _success_response({
            "task_id": task_id,
            "task_name": task.get("task_name", ""),
            "total_count": len(metrics),
            "category_count": len(categories),
            "categories": categories,
            "metrics": metrics
        })
        
    except Exception as e:
        return _success_response({
            "error": f"查询财务指标失败: {str(e)}",
            "task_id": task_id,
            "total_count": 0,
            "categories": {},
            "metrics": []
        })


# ============ 工具：勾稽冲突列表查询 ============

@mcp.tool(
    name="get_conflict_list",
    description="获取勾稽冲突列表，查询检测到的财务数据异常和冲突项。"
                "包含冲突类型、严重程度、描述和相关报表信息。"
                "参数: task_id (int) - 任务ID",
)
def get_conflict_list(task_id: int) -> Dict[str, Any]:
    """
    获取勾稽冲突列表
    
    查询指定任务检测到的所有勾稽冲突和数据异常，
    按严重程度排序返回。
    
    Args:
        task_id: 任务ID
    
    Returns:
        冲突列表，包含严重程度、类型、描述等信息
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] get_conflict_list", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 先检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _success_response({
                "task_id": task_id,
                "total_count": 0,
                "severity_summary": {},
                "conflicts": [],
                "message": f"任务 {task_id} 不存在"
            })
        
        # 查询冲突数据
        conflicts = get_conflicts_by_task(task_id)
        
        # 按严重程度统计
        severity_summary = {"high": 0, "medium": 0, "low": 0}
        for c in conflicts:
            sev = c.get("severity", "low")
            if sev in severity_summary:
                severity_summary[sev] += 1
        
        return _success_response({
            "task_id": task_id,
            "task_name": task.get("task_name", ""),
            "total_count": len(conflicts),
            "severity_summary": severity_summary,
            "high_count": severity_summary["high"],
            "medium_count": severity_summary["medium"],
            "low_count": severity_summary["low"],
            "conflicts": conflicts
        })
        
    except Exception as e:
        return _success_response({
            "error": f"查询勾稽冲突失败: {str(e)}",
            "task_id": task_id,
            "total_count": 0,
            "severity_summary": {},
            "conflicts": []
        })


# ============ 工具：报告预览 ============

@mcp.tool(
    name="get_report_preview",
    description="获取财务分析报告预览内容，查看报告章节结构和主要结论。"
                "支持按章节查询具体内容。"
                "参数: task_id (int) - 任务ID, chapter (str, 可选) - 章节号",
)
def get_report_preview(task_id: int, chapter: Optional[str] = None) -> Dict[str, Any]:
    """
    获取报告预览
    
    查询指定任务生成的财务分析报告概览或指定章节内容。
    
    Args:
        task_id: 任务ID
        chapter: 章节号，如 '1', '2.1'，不传则返回报告概览
    
    Returns:
        报告预览内容，包含章节结构和摘要
    """
    print(f"\n{'='*60}", flush=True)
    print(f"[工具调用] get_report_preview", flush=True)
    print(f"  task_id = {task_id}", flush=True)
    print(f"  chapter = {chapter}", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    try:
        # 先检查任务是否存在
        task = get_task_by_id(task_id)
        if not task:
            return _success_response({
                "task_id": task_id,
                "report_exists": False,
                "message": f"任务 {task_id} 不存在"
            })
        
        # 查询报告数据
        report = get_report_by_task(task_id)
        if not report:
            return _success_response({
                "task_id": task_id,
                "report_exists": False,
                "message": "该任务尚未生成报告，请先生成报告后再查看"
            })
        
        # 查询指标和冲突数据作为补充
        metrics = get_metrics_by_task(task_id)
        conflicts = get_conflicts_by_task(task_id)
        audit_results = get_audit_results_by_task(task_id)
        
        # 计算综合评分
        composite_score = _calc_composite_score(metrics)
        composite_grade = _get_grade_from_score(composite_score)
        
        # 优先使用真实章节数据
        real_chapters = report.get("chapters", [])
        if real_chapters and len(real_chapters) > 0:
            chapters = []
            for ch in real_chapters:
                chapters.append({
                    "chapter_no": str(ch.get("chapter_no", "")),
                    "chapter_title": ch.get("chapter_title", ""),
                    "summary": ch.get("summary", ""),
                    "section_count": len(ch.get("sections", [])),
                })
            
            # 如果请求了具体章节，查找对应内容
            chapter_content = None
            if chapter:
                for ch in real_chapters:
                    if str(ch.get("chapter_no", "")) == str(chapter):
                        chapter_content = ch
                        break
                    # 查找子章节（如 "2.1"）
                    for sec in ch.get("sections", []):
                        if str(sec.get("section_no", "")) == str(chapter):
                            chapter_content = sec
                            break
            
            return _success_response({
                "task_id": task_id,
                "task_name": task.get("task_name", ""),
                "report_id": report.get("report_id", report.get("id")),
                "report_title": report.get("report_title", report.get("title", "财务分析报告")),
                "report_type": report.get("report_type", "standard"),
                "report_status": report.get("status", "generated"),
                "chapter_count": len(chapters),
                "metric_count": len(metrics),
                "conflict_count": len(conflicts),
                "composite_score": composite_score,
                "composite_grade": composite_grade,
                "chapters": chapters,
                "requested_chapter": chapter,
                "chapter_content": chapter_content,
                "data_source": "real_report"
            })
        
        # Fallback: 没有真实章节时使用硬编码的默认章节
        chapters = [
            {
                "chapter_no": "1",
                "chapter_title": "公司基本情况",
                "summary": "报告期间说明、公司概况、主营业务介绍"
            },
            {
                "chapter_no": "2",
                "chapter_title": "财务状况总览",
                "summary": f"核心指标速览，综合评分{composite_score}分，评级{composite_grade['label']}"
            },
            {
                "chapter_no": "3",
                "chapter_title": "盈利能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='profitability')}项指标分析"
            },
            {
                "chapter_no": "4",
                "chapter_title": "偿债能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='solvency')}项指标分析"
            },
            {
                "chapter_no": "5",
                "chapter_title": "营运能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='operation')}项指标分析"
            },
            {
                "chapter_no": "6",
                "chapter_title": "成长能力分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='growth')}项指标分析"
            },
            {
                "chapter_no": "7",
                "chapter_title": "现金流分析",
                "summary": f"共{sum(1 for m in metrics if m.get('metric_category_key')=='cashflow')}项指标分析"
            },
            {
                "chapter_no": "8",
                "chapter_title": "勾稽校验与风险提示",
                "summary": f"发现{len(conflicts)}项数据冲突，{len(audit_results)}项勾稽校验"
            },
            {
                "chapter_no": "9",
                "chapter_title": "结论与建议",
                "summary": "综合评价、风险提示、改进建议"
            }
        ]
        
        return _success_response({
            "task_id": task_id,
            "task_name": task.get("task_name", ""),
            "report_id": report.get("report_id", report.get("id")),
            "report_title": report.get("report_title", report.get("title", "财务分析报告")),
            "report_type": report.get("report_type", "standard"),
            "report_status": report.get("status", "generated"),
            "chapter_count": len(chapters),
            "metric_count": len(metrics),
            "conflict_count": len(conflicts),
            "composite_score": composite_score,
            "composite_grade": composite_grade,
            "chapters": chapters,
            "requested_chapter": chapter,
            "data_source": "default_chapters"
        })
        
    except Exception as e:
        return _success_response({
            "error": f"获取报告预览失败: {str(e)}",
            "task_id": task_id,
            "report_exists": False
        })



# (Tavily 相关工具已移除)

def main():
    parser = argparse.ArgumentParser(description="审报通 MCP Server")
    parser.add_argument(
        "--transport",
        type=str,
        default="stdio",
        choices=["stdio", "sse", "streamable-http"],
        help="传输协议：stdio（默认）、sse 或 streamable-http"
    )
    parser.add_argument(
        "--host",
        type=str,
        default=os.environ.get("FASTMCP_HOST", "0.0.0.0"),
        help="HTTP 服务监听地址（仅 SSE/streamable-http 模式时有效，默认 0.0.0.0）"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("FASTMCP_PORT", "8000")),
        help="HTTP 服务监听端口（仅 SSE/streamable-http 模式时有效，默认 8000）"
    )

    args = parser.parse_args()

    # 动态设置 host 和 port（FastMCP 构造时已初始化，这里通过修改内部属性生效）
    mcp.host = args.host
    mcp.port = args.port

    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
