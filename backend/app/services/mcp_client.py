"""
审报通 MCP 客户端

用于与 MCP Server 进行通信，调用工具获取财务数据。
支持 stdio 和 HTTP 两种传输模式。
"""

import json
import asyncio
import subprocess
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod

from app.config import settings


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


class StdioMCPClient(BaseMCPClient):
    """
    基于 stdio 的 MCP 客户端
    
    通过子进程启动 MCP Server，通过标准输入输出通信。
    适用于本地部署场景。
    """

    def __init__(self, command: str, args: List[str], env: Optional[Dict[str, str]] = None):
        self.command = command
        self.args = args
        self.env = env or {}
        self.process: Optional[asyncio.subprocess.Process] = None
        self._request_id = 0
        self._initialized = False

    async def initialize(self):
        """启动 MCP Server 进程并初始化"""
        if self._initialized:
            return

        import os
        env = os.environ.copy()
        env.update(self.env)

        self.process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env
        )

        # 发送 initialize 请求
        response = await self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "shenbaotong-backend",
                "version": "1.0.0"
            }
        })

        # 发送 initialized 通知
        await self._send_notification("notifications/initialized", {})

        self._initialized = True
        return response

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        if not self._initialized:
            await self.initialize()

        response = await self._send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })

        return response.get("content", [{}])[0].get("text", "{}")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有工具"""
        if not self._initialized:
            await self.initialize()

        response = await self._send_request("tools/list", {})
        return response.get("tools", [])

    async def close(self):
        """关闭进程"""
        if self.process and self.process.returncode is None:
            try:
                self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=5)
            except Exception:
                self.process.kill()
                await self.process.wait()
        self._initialized = False

    async def _send_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """发送 JSON-RPC 请求"""
        self._request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": method,
            "params": params
        }

        request_str = json.dumps(request, ensure_ascii=False) + "\n"
        self.process.stdin.write(request_str.encode("utf-8"))
        await self.process.stdin.drain()

        # 读取响应
        response_line = await self.process.stdout.readline()
        if not response_line:
            # 尝试读取 stderr 错误信息
            stderr_output = await self.process.stderr.read()
            raise Exception(f"MCP Server 异常退出: {stderr_output.decode('utf-8', errors='replace')}")

        response = json.loads(response_line.decode("utf-8"))

        if "error" in response:
            raise Exception(f"MCP 调用错误: {response['error'].get('message', 'Unknown error')}")

        return response.get("result", {})

    async def _send_notification(self, method: str, params: Dict[str, Any]):
        """发送 JSON-RPC 通知（无响应）"""
        notification = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params
        }

        request_str = json.dumps(notification, ensure_ascii=False) + "\n"
        self.process.stdin.write(request_str.encode("utf-8"))
        await self.process.stdin.drain()


class HttpMCPClient(BaseMCPClient):
    """
    基于 HTTP/SSE 的 MCP 客户端
    
    通过 HTTP 协议与远程 MCP Server 通信。
    适用于分布式部署场景。
    """

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self._initialized = False

    async def initialize(self):
        """初始化连接"""
        self._initialized = True

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        import httpx

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/mcp",
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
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
            if content and isinstance(content[0], dict):
                return content[0].get("text", "{}")
            return "{}"

    async def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有工具"""
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/mcp",
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/list",
                    "params": {}
                }
            )
            result = response.json()
            return result.get("result", {}).get("tools", [])

    async def close(self):
        """关闭连接（HTTP 模式无需特殊处理）"""
        self._initialized = False


# 全局 MCP 客户端实例
_mcp_client: Optional[BaseMCPClient] = None


def get_mcp_client() -> BaseMCPClient:
    """
    获取 MCP 客户端单例
    
    根据配置自动选择 stdio 或 HTTP 模式
    """
    global _mcp_client

    if _mcp_client is None:
        if settings.MCP_TRANSPORT == "http":
            _mcp_client = HttpMCPClient(settings.MCP_HTTP_URL)
        else:
            # 解析 MCP_ARGS：支持逗号分隔的字符串或 JSON 数组字符串
            mcp_args = settings.MCP_ARGS
            if isinstance(mcp_args, str):
                # 尝试解析为 JSON 数组
                try:
                    import json
                    parsed_args = json.loads(mcp_args)
                    if isinstance(parsed_args, list):
                        mcp_args = parsed_args
                    else:
                        mcp_args = [mcp_args]
                except (json.JSONDecodeError, ValueError):
                    # 不是 JSON，按空格分割（但要小心路径中的空格）
                    # 这里简单处理：如果是单个文件路径，直接作为单元素列表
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
            
            _mcp_client = StdioMCPClient(
                command=settings.MCP_COMMAND,
                args=mcp_args,
                env={"DATABASE_PATH": db_path}
            )

    return _mcp_client


async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：调用 MCP 工具
    
    Args:
        tool_name: 工具名称
        arguments: 工具参数字典
    
    Returns:
        工具调用结果（解析为字典）
    """
    client = get_mcp_client()
    result_str = await client.call_tool(tool_name, arguments)

    try:
        return json.loads(result_str)
    except json.JSONDecodeError:
        return {"raw_result": result_str}
