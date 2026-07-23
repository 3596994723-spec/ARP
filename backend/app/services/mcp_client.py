"""
审报通 MCP 客户端

用于与 MCP Server 进行通信，调用工具获取财务数据。
支持 stdio 和 HTTP 两种传输模式。
可靠性特性：
- 进程崩溃自动重启
- 并发请求安全
- 请求超时控制
- 失败自动重试（指数退避）
- 熔断器保护
- stderr异步读取防止阻塞
"""

import json
import asyncio
import time
import logging
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod

from app.config import settings

logger = logging.getLogger(__name__)


class CircuitBreakerOpenError(Exception):
    """熔断器打开异常"""
    pass


class CircuitBreaker:
    """熔断器实现"""
    
    def __init__(self, threshold: int = 5, timeout: int = 30):
        self.threshold = threshold
        self.timeout = timeout
        self.failures = 0
        self.last_failure_time = 0
        self.state = "closed"  # closed, open, half-open
    
    def call_allowed(self) -> bool:
        """检查是否允许调用"""
        if self.state == "closed":
            return True
        elif self.state == "open":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "half-open"
                return True
            return False
        else:  # half-open
            return True
    
    def record_success(self):
        """记录成功"""
        self.failures = 0
        self.state = "closed"
    
    def record_failure(self):
        """记录失败"""
        self.failures += 1
        self.last_failure_time = time.time()
        if self.failures >= self.threshold:
            self.state = "open"
            logger.warning(f"[CircuitBreaker] 熔断器打开，{self.timeout}秒内拒绝调用")
    
    def reset(self):
        """重置熔断器"""
        self.failures = 0
        self.state = "closed"
        self.last_failure_time = 0


class BaseMCPClient(ABC):
    """MCP 客户端基类"""

    @abstractmethod
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用 MCP 工具"""
        pass

    @abstractmethod
    async def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有可用工具"""
        pass

    @abstractmethod
    async def initialize(self):
        """初始化连接"""
        pass

    @abstractmethod
    async def close(self):
        """关闭连接"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        pass


class StdioMCPClient(BaseMCPClient):
    """
    基于 stdio 的 MCP 客户端
    
    通过子进程启动 MCP Server，通过标准输入输出通信。
    适用于本地部署场景。
    可靠性增强：
    - 自动重启崩溃的进程
    - 请求/响应映射支持并发
    - 异步读取stderr防止缓冲区阻塞
    - 请求超时
    - 指数退避重试
    - 熔断保护
    """

    def __init__(self, command: str, args: List[str], env: Optional[Dict[str, str]] = None):
        self.command = command
        self.args = args
        self.env = env or {}
        self.process: Optional[asyncio.subprocess.Process] = None
        self._request_id = 0
        self._initialized = False
        
        # 并发安全
        self._lock = asyncio.Lock()
        self._pending_requests: Dict[int, asyncio.Future] = {}
        
        # 读取任务
        self._stdout_task: Optional[asyncio.Task] = None
        self._stderr_task: Optional[asyncio.Task] = None
        self._stderr_buffer: List[str] = []
        self._stderr_lock = asyncio.Lock()
        
        # 熔断器
        self._circuit_breaker = CircuitBreaker(
            threshold=settings.MCP_CIRCUIT_BREAKER_THRESHOLD,
            timeout=settings.MCP_CIRCUIT_BREAKER_TIMEOUT
        )
        
        # 重连统计
        self._reconnect_count = 0

    async def initialize(self):
        """启动 MCP Server 进程并初始化"""
        if self._initialized and self._check_process_health():
            return
        
        async with self._lock:
            # 双重检查
            if self._initialized and self._check_process_health():
                return
            
            # 关闭现有进程
            await self._cleanup_process()
            
            import os
            env = os.environ.copy()
            env.update(self.env)

            # 获取MCP工作目录：从server.py路径推导
            server_path = self.args[0] if self.args else ""
            cwd = os.path.dirname(server_path) if os.path.isabs(server_path) else None
            if cwd and not os.path.exists(cwd):
                cwd = None
            
            logger.info(f"[MCPClient] 启动 MCP 进程: {self.command} {' '.join(self.args)}, cwd={cwd}")
            self.process = await asyncio.create_subprocess_exec(
                self.command,
                *self.args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                cwd=cwd
            )
            
            # 启动异步读取任务
            self._start_reader_tasks()

            # 发送 initialize 请求（注意：这里已持有锁，直接发送，不调用 _send_request_internal）
            self._request_id += 1
            request_id = self._request_id
            
            future = asyncio.get_event_loop().create_future()
            self._pending_requests[request_id] = future
            
            request = {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "shenbaotong-backend",
                        "version": "1.0.0"
                    }
                }
            }

            request_str = json.dumps(request, ensure_ascii=False) + "\n"
            
            if not self.process or not self.process.stdin:
                del self._pending_requests[request_id]
                raise ConnectionError("MCP进程未启动或已断开")
            
            try:
                self.process.stdin.write(request_str.encode("utf-8"))
                await self.process.stdin.drain()
            except (BrokenPipeError, ConnectionResetError) as e:
                del self._pending_requests[request_id]
                raise ConnectionError(f"MCP进程连接断开: {e}")
        
        # 等待响应（锁已释放）
        try:
            init_response = await asyncio.wait_for(future, timeout=settings.MCP_TIMEOUT)
        except asyncio.TimeoutError:
            if request_id in self._pending_requests:
                del self._pending_requests[request_id]
            stderr = await self._get_stderr_output()
            raise asyncio.TimeoutError(f"MCP初始化超时 ({settings.MCP_TIMEOUT}s)\nstderr: {stderr}")

        # 发送 initialized 通知（不需要锁或者单独获取锁）
        await self._send_notification("notifications/initialized", {})

        self._initialized = True
        self._reconnect_count = 0
        self._circuit_breaker.reset()
        logger.info("[MCPClient] MCP 进程初始化成功")
        return init_response

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具（带重试和熔断）"""
        if not self._circuit_breaker.call_allowed():
            raise CircuitBreakerOpenError("MCP熔断器打开，暂时拒绝调用")
        
        last_exception = None
        for attempt in range(settings.MCP_MAX_RETRIES + 1):
            try:
                if not self._initialized or not self._check_process_health():
                    await self._reconnect()
                
                result = await self._send_request_internal("tools/call", {
                    "name": tool_name,
                    "arguments": arguments
                }, timeout=settings.MCP_TIMEOUT)
                
                self._circuit_breaker.record_success()
                content = result.get("content", [{}])
                if content and isinstance(content[0], dict):
                    return json.loads(content[0].get("text", "{}"))
                return {}
                
            except (ConnectionError, asyncio.TimeoutError, json.JSONDecodeError, CircuitBreakerOpenError) as e:
                last_exception = e
                self._circuit_breaker.record_failure()
                if attempt < settings.MCP_MAX_RETRIES:
                    delay = settings.MCP_RECONNECT_DELAY * (2 ** attempt)
                    logger.warning(f"[MCPClient] 工具 {tool_name} 调用失败 (尝试 {attempt+1}/{settings.MCP_MAX_RETRIES+1}), {delay}秒后重试: {e}")
                    await asyncio.sleep(delay)
                    await self._reconnect()
                    continue
                raise
            except Exception as e:
                # 业务错误（如参数错误）不重试
                self._circuit_breaker.record_failure()
                raise
        
        raise last_exception or Exception("调用失败")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有工具（带重试）"""
        if not self._circuit_breaker.call_allowed():
            raise CircuitBreakerOpenError("MCP熔断器打开，暂时拒绝调用")
        
        last_exception = None
        for attempt in range(settings.MCP_MAX_RETRIES + 1):
            try:
                if not self._initialized or not self._check_process_health():
                    await self._reconnect()
                
                result = await self._send_request_internal("tools/list", {}, timeout=settings.MCP_TIMEOUT)
                self._circuit_breaker.record_success()
                return result.get("tools", [])
                
            except (ConnectionError, asyncio.TimeoutError, json.JSONDecodeError) as e:
                last_exception = e
                self._circuit_breaker.record_failure()
                if attempt < settings.MCP_MAX_RETRIES:
                    delay = settings.MCP_RECONNECT_DELAY * (2 ** attempt)
                    logger.warning(f"[MCPClient] 获取工具列表失败 (尝试 {attempt+1}/{settings.MCP_MAX_RETRIES+1}), {delay}秒后重试: {e}")
                    await asyncio.sleep(delay)
                    await self._reconnect()
                    continue
                raise
        
        raise last_exception or Exception("获取工具列表失败")

    async def close(self):
        """关闭进程"""
        logger.info("[MCPClient] 关闭MCP客户端")
        await self._cleanup_process()
        self._initialized = False

    async def health_check(self) -> bool:
        """健康检查"""
        try:
            if not self._check_process_health():
                return False
            # 简单的ping：尝试list_tools
            await asyncio.wait_for(self.list_tools(), timeout=5.0)
            return True
        except Exception:
            return False

    def _check_process_health(self) -> bool:
        """检查进程是否健康运行"""
        if self.process is None:
            return False
        return self.process.returncode is None

    def _start_reader_tasks(self):
        """启动异步读取任务"""
        if self._stdout_task is None or self._stdout_task.done():
            self._stdout_task = asyncio.create_task(self._stdout_reader())
        if self._stderr_task is None or self._stderr_task.done():
            self._stderr_task = asyncio.create_task(self._stderr_reader())

    async def _stdout_reader(self):
        """异步读取stdout"""
        buffer = b""
        try:
            while self.process and self.process.stdout and not self.process.stdout.at_eof():
                chunk = await self.process.stdout.read(8192)
                if not chunk:
                    break
                
                buffer += chunk
                
                # 按行分割处理
                while b'\n' in buffer:
                    line, buffer = buffer.split(b'\n', 1)
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        response = json.loads(line.decode("utf-8"))
                    except json.JSONDecodeError:
                        continue
                    
                    # 响应处理
                    if "id" in response:
                        request_id = response["id"]
                        if request_id in self._pending_requests:
                            future = self._pending_requests.pop(request_id)
                            if not future.done():
                                if "error" in response:
                                    future.set_exception(Exception(
                                        f"MCP 调用错误: {response['error'].get('message', 'Unknown error')}"
                                    ))
                                else:
                                    future.set_result(response.get("result", {}))
            
            # 处理 buffer 中剩余的内容（如果最后一行没有换行）
            if buffer.strip():
                try:
                    response = json.loads(buffer.strip().decode("utf-8"))
                    if "id" in response:
                        request_id = response["id"]
                        if request_id in self._pending_requests:
                            future = self._pending_requests.pop(request_id)
                            if not future.done():
                                if "error" in response:
                                    future.set_exception(Exception(
                                        f"MCP 调用错误: {response['error'].get('message', 'Unknown error')}"
                                    ))
                                else:
                                    future.set_result(response.get("result", {}))
                except json.JSONDecodeError:
                    pass
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[MCPClient] stdout读取异常: {e}")
            # 标记所有未完成请求为失败
            for future in self._pending_requests.values():
                if not future.done():
                    future.set_exception(ConnectionError(f"MCP进程异常: {e}"))
            self._pending_requests.clear()

    async def _stderr_reader(self):
        """异步读取stderr，防止缓冲区阻塞"""
        try:
            while self.process and self.process.stderr and not self.process.stderr.at_eof():
                line = await self.process.stderr.readline()
                if not line:
                    break
                line_str = line.decode("utf-8", errors="replace").strip()
                if line_str:
                    async with self._stderr_lock:
                        self._stderr_buffer.append(line_str)
                        # 只保留最近100行
                        if len(self._stderr_buffer) > 100:
                            self._stderr_buffer = self._stderr_buffer[-100:]
                    # 只输出错误级别的日志，避免日志过多
                    if "error" in line_str.lower() or "exception" in line_str.lower():
                        logger.debug(f"[MCP-STDERR] {line_str}")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.debug(f"[MCPClient] stderr读取结束: {e}")

    async def _get_stderr_output(self) -> str:
        """获取stderr输出"""
        async with self._stderr_lock:
            return "\n".join(self._stderr_buffer[-20:])  # 最后20行

    async def _cleanup_process(self):
        """清理进程资源"""
        # 取消读取任务
        if self._stdout_task and not self._stdout_task.done():
            self._stdout_task.cancel()
            try:
                await self._stdout_task
            except (asyncio.CancelledError, Exception):
                pass
            self._stdout_task = None
        
        if self._stderr_task and not self._stderr_task.done():
            self._stderr_task.cancel()
            try:
                await self._stderr_task
            except (asyncio.CancelledError, Exception):
                pass
            self._stderr_task = None
        
        # 标记所有未完成请求为失败
        for future in self._pending_requests.values():
            if not future.done():
                future.set_exception(ConnectionError("MCP连接已关闭"))
        self._pending_requests.clear()
        
        # 终止进程
        if self.process and self.process.returncode is None:
            try:
                self.process.terminate()
                try:
                    await asyncio.wait_for(self.process.wait(), timeout=3)
                except asyncio.TimeoutError:
                    self.process.kill()
                    await self.process.wait()
            except Exception:
                pass
        self.process = None

    async def _reconnect(self):
        """重连进程"""
        self._reconnect_count += 1
        if self._reconnect_count > settings.MCP_MAX_RECONNECT_ATTEMPTS:
            raise ConnectionError(f"MCP重连失败，已尝试{self._reconnect_count}次")
        
        logger.info(f"[MCPClient] 尝试重连 (第{self._reconnect_count}次)")
        await self._cleanup_process()
        self._initialized = False
        
        delay = settings.MCP_RECONNECT_DELAY * (2 ** (self._reconnect_count - 1))
        await asyncio.sleep(delay)
        await self.initialize()

    async def _send_request_internal(self, method: str, params: Dict[str, Any], timeout: float = 30.0) -> Dict[str, Any]:
        """发送 JSON-RPC 请求（内部方法，带超时）"""
        async with self._lock:
            self._request_id += 1
            request_id = self._request_id
            
            future = asyncio.get_event_loop().create_future()
            self._pending_requests[request_id] = future
            
            request = {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": method,
                "params": params
            }

            request_str = json.dumps(request, ensure_ascii=False) + "\n"
            
            if not self.process or not self.process.stdin:
                del self._pending_requests[request_id]
                raise ConnectionError("MCP进程未启动或已断开")
            
            try:
                self.process.stdin.write(request_str.encode("utf-8"))
                await self.process.stdin.drain()
            except (BrokenPipeError, ConnectionResetError) as e:
                del self._pending_requests[request_id]
                raise ConnectionError(f"MCP进程连接断开: {e}")
        
        try:
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            if request_id in self._pending_requests:
                del self._pending_requests[request_id]
            stderr = await self._get_stderr_output()
            raise asyncio.TimeoutError(f"MCP请求超时 ({timeout}s): {method}\nstderr: {stderr}")

    async def _send_notification(self, method: str, params: Dict[str, Any]):
        """发送 JSON-RPC 通知（无响应）"""
        async with self._lock:
            notification = {
                "jsonrpc": "2.0",
                "method": method,
                "params": params
            }

            if not self.process or not self.process.stdin:
                return
            
            try:
                request_str = json.dumps(notification, ensure_ascii=False) + "\n"
                self.process.stdin.write(request_str.encode("utf-8"))
                await self.process.stdin.drain()
            except (BrokenPipeError, ConnectionResetError):
                pass


class HttpMCPClient(BaseMCPClient):
    """
    基于 HTTP/SSE 的 MCP 客户端
    
    通过 HTTP 协议与远程 MCP Server 通信。
    适用于分布式部署场景。
    可靠性增强：
    - httpx连接池复用
    - 自动重试
    - 熔断器
    """

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self._initialized = False
        self._client: Optional[Any] = None  # httpx.AsyncClient
        self._lock = asyncio.Lock()
        
        # 熔断器
        self._circuit_breaker = CircuitBreaker(
            threshold=settings.MCP_CIRCUIT_BREAKER_THRESHOLD,
            timeout=settings.MCP_CIRCUIT_BREAKER_TIMEOUT
        )

    async def _get_client(self):
        """获取或创建httpx客户端（连接池复用）"""
        if self._client is None or self._client.is_closed:
            import httpx
            self._client = httpx.AsyncClient(
                timeout=settings.MCP_TIMEOUT,
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=5)
            )
        return self._client

    async def initialize(self):
        """初始化连接"""
        await self._get_client()
        self._initialized = True

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具（带重试和熔断）"""
        if not self._circuit_breaker.call_allowed():
            raise CircuitBreakerOpenError("MCP熔断器打开，暂时拒绝调用")
        
        client = await self._get_client()
        last_exception = None
        
        for attempt in range(settings.MCP_MAX_RETRIES + 1):
            try:
                response = await client.post(
                    f"{self.base_url}/mcp",
                    json={
                        "jsonrpc": "2.0",
                        "id": int(time.time() * 1000),
                        "method": "tools/call",
                        "params": {
                            "name": tool_name,
                            "arguments": arguments
                        }
                    }
                )
                result = response.json()
                if "error" in result:
                    raise Exception(f"MCP 调用错误: {result['error'].get('message', 'Unknown error')}")

                content = result.get("result", {}).get("content", [{}])
                self._circuit_breaker.record_success()
                if content and isinstance(content[0], dict):
                    return json.loads(content[0].get("text", "{}"))
                return {}
                
            except (httpx.TransportError, asyncio.TimeoutError, json.JSONDecodeError) as e:
                last_exception = e
                self._circuit_breaker.record_failure()
                if attempt < settings.MCP_MAX_RETRIES:
                    delay = settings.MCP_RECONNECT_DELAY * (2 ** attempt)
                    logger.warning(f"[MCPClient-HTTP] 工具 {tool_name} 调用失败 (尝试 {attempt+1}), {delay}秒后重试: {e}")
                    await asyncio.sleep(delay)
                    continue
                raise
            except Exception as e:
                self._circuit_breaker.record_failure()
                raise
        
        raise last_exception or Exception("调用失败")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有工具"""
        if not self._circuit_breaker.call_allowed():
            raise CircuitBreakerOpenError("MCP熔断器打开，暂时拒绝调用")
        
        client = await self._get_client()
        last_exception = None
        
        for attempt in range(settings.MCP_MAX_RETRIES + 1):
            try:
                response = await client.post(
                    f"{self.base_url}/mcp",
                    json={
                        "jsonrpc": "2.0",
                        "id": int(time.time() * 1000),
                        "method": "tools/list",
                        "params": {}
                    }
                )
                result = response.json()
                self._circuit_breaker.record_success()
                return result.get("result", {}).get("tools", [])
                
            except (httpx.TransportError, asyncio.TimeoutError, json.JSONDecodeError) as e:
                last_exception = e
                self._circuit_breaker.record_failure()
                if attempt < settings.MCP_MAX_RETRIES:
                    delay = settings.MCP_RECONNECT_DELAY * (2 ** attempt)
                    await asyncio.sleep(delay)
                    continue
                raise
        
        raise last_exception or Exception("获取工具列表失败")

    async def close(self):
        """关闭连接"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
        self._initialized = False

    async def health_check(self) -> bool:
        """健康检查"""
        try:
            await asyncio.wait_for(self.list_tools(), timeout=5.0)
            return True
        except Exception:
            return False


# 全局 MCP 客户端实例
_mcp_client: Optional[BaseMCPClient] = None
_mcp_client_lock = asyncio.Lock()


async def get_mcp_client_async() -> BaseMCPClient:
    """
    获取 MCP 客户端单例（异步版本，确保初始化）
    带10秒超时保护，避免MCP启动失败阻塞整个服务
    """
    global _mcp_client
    
    if _mcp_client is None:
        async with _mcp_client_lock:
            if _mcp_client is None:
                _mcp_client = _create_mcp_client()
                try:
                    await asyncio.wait_for(_mcp_client.initialize(), timeout=10.0)
                except asyncio.TimeoutError:
                    logger.error("[MCPClient] MCP初始化超时（10秒），将降级为无工具模式")
                    await _mcp_client.close()
                    _mcp_client = None
                    raise ConnectionError("MCP初始化超时")
    
    if _mcp_client is None:
        raise ConnectionError("MCP客户端不可用")
    return _mcp_client


def get_mcp_client() -> BaseMCPClient:
    """
    获取 MCP 客户端单例（同步版本，不保证初始化）
    注意：首次使用前建议调用 get_mcp_client_async() 确保初始化
    """
    global _mcp_client

    if _mcp_client is None:
        _mcp_client = _create_mcp_client()

    return _mcp_client


def _create_mcp_client() -> BaseMCPClient:
    """创建MCP客户端实例"""
    if settings.MCP_TRANSPORT == "http":
        return HttpMCPClient(settings.MCP_HTTP_URL)
    else:
        # 解析 MCP_ARGS：支持逗号分隔的字符串或 JSON 数组字符串
        mcp_args = settings.MCP_ARGS
        if isinstance(mcp_args, str):
            # 尝试解析为 JSON 数组
            try:
                parsed_args = json.loads(mcp_args)
                if isinstance(parsed_args, list):
                    mcp_args = parsed_args
                else:
                    mcp_args = [mcp_args]
            except (json.JSONDecodeError, ValueError):
                mcp_args = [mcp_args]
        
        # 获取数据库路径（去掉 sqlite:/// 前缀）
        db_path = settings.DATABASE_URL
        if db_path.startswith("sqlite:///"):
            db_path = db_path.replace("sqlite:///", "")
            # 转换为绝对路径
            import os
            if not os.path.isabs(db_path):
                db_path = os.path.abspath(os.path.join(
                    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                    db_path
                ))
        
        return StdioMCPClient(
            command=settings.MCP_COMMAND,
            args=mcp_args,
            env={"DATABASE_PATH": db_path}
        )


async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：调用 MCP 工具
    
    Args:
        tool_name: 工具名称
        arguments: 工具参数字典
    
    Returns:
        工具调用结果（解析为字典）
    """
    client = await get_mcp_client_async()
    return await client.call_tool(tool_name, arguments)


async def cleanup_mcp_client():
    """清理MCP客户端资源（应用关闭时调用）"""
    global _mcp_client
    if _mcp_client is not None:
        await _mcp_client.close()
        _mcp_client = None
