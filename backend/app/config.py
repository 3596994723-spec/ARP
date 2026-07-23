import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / '.env')


class Settings:
    API_PREFIX: str = "/api/v1"
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "审报通"
    VERSION: str = "1.0.0"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'data' / 'shenbaotong.db'}"
    )

    CORS_ORIGINS: list = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")

    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
    MAX_FILE_SIZE: int = MAX_FILE_SIZE_MB * 1024 * 1024
    ALLOWED_EXTENSIONS: list = ["xlsx", "xls", "pdf"]
    MAX_FILES_PER_TASK: int = int(os.getenv("MAX_FILES_PER_TASK", "10"))

    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    OUTPUT_DIR: Path = BASE_DIR / "output"
    DATA_DIR: Path = BASE_DIR / "data"

    # ========== LLM 基础配置 ==========
    LLM_ENABLED: bool = os.getenv("LLM_ENABLED", "false").lower() == "true"
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")

    # 当前模型模式：primary / v32 / dev
    LLM_MODEL_MODE: str = os.getenv("LLM_MODEL_MODE", "dev")

    # ========== 提示词配置 ==========
    # 提示词版本：full / compact / tool_only / teaching
    # 为空则根据模型模式自动选择
    PROMPT_VERSION: str = os.getenv("PROMPT_VERSION", "")

    # ========== 主力模型：DeepSeek-V4-Flash ==========
    LLM_MODEL_PRIMARY: str = os.getenv(
        "LLM_MODEL_PRIMARY", "deepseek-ai/DeepSeek-V4-Flash"
    )
    LLM_MODEL_PRIMARY_NAME: str = os.getenv(
        "LLM_MODEL_PRIMARY_NAME", "DeepSeek-V4-Flash（主力）"
    )
    LLM_MODEL_PRIMARY_TEMPERATURE: float = float(
        os.getenv("LLM_MODEL_PRIMARY_TEMPERATURE", "0.3")
    )
    LLM_MODEL_PRIMARY_MAX_TOKENS: int = int(
        os.getenv("LLM_MODEL_PRIMARY_MAX_TOKENS", "8192")
    )

    # ========== 高端模型：DeepSeek-V3.2 ==========
    LLM_MODEL_V32: str = os.getenv(
        "LLM_MODEL_V32", "deepseek-ai/DeepSeek-V3.2"
    )
    LLM_MODEL_V32_NAME: str = os.getenv(
        "LLM_MODEL_V32_NAME", "DeepSeek-V3.2（高端）"
    )
    LLM_MODEL_V32_TEMPERATURE: float = float(
        os.getenv("LLM_MODEL_V32_TEMPERATURE", "0.3")
    )
    LLM_MODEL_V32_MAX_TOKENS: int = int(
        os.getenv("LLM_MODEL_V32_MAX_TOKENS", "4096")
    )

    # ========== 开发测试模型：Qwen2.5-7B（免费）==========
    LLM_MODEL_DEV: str = os.getenv(
        "LLM_MODEL_DEV", "Qwen/Qwen2.5-7B-Instruct"
    )
    LLM_MODEL_DEV_NAME: str = os.getenv(
        "LLM_MODEL_DEV_NAME", "Qwen2.5-7B（开发测试-免费）"
    )
    LLM_MODEL_DEV_TEMPERATURE: float = float(
        os.getenv("LLM_MODEL_DEV_TEMPERATURE", "0.7")
    )
    LLM_MODEL_DEV_MAX_TOKENS: int = int(
        os.getenv("LLM_MODEL_DEV_MAX_TOKENS", "2048")
    )

    @property
    def current_llm_model(self) -> dict:
        """
        获取当前使用的模型配置
        
        Returns:
            包含 model, name, temperature, max_tokens 的字典
        """
        mode = self.LLM_MODEL_MODE.lower()
        
        if mode == "primary":
            return {
                "model": self.LLM_MODEL_PRIMARY,
                "name": self.LLM_MODEL_PRIMARY_NAME,
                "temperature": self.LLM_MODEL_PRIMARY_TEMPERATURE,
                "max_tokens": self.LLM_MODEL_PRIMARY_MAX_TOKENS,
            }
        elif mode == "v32":
            return {
                "model": self.LLM_MODEL_V32,
                "name": self.LLM_MODEL_V32_NAME,
                "temperature": self.LLM_MODEL_V32_TEMPERATURE,
                "max_tokens": self.LLM_MODEL_V32_MAX_TOKENS,
            }
        else:  # dev
            return {
                "model": self.LLM_MODEL_DEV,
                "name": self.LLM_MODEL_DEV_NAME,
                "temperature": self.LLM_MODEL_DEV_TEMPERATURE,
                "max_tokens": self.LLM_MODEL_DEV_MAX_TOKENS,
            }

    # 兼容旧字段（保留向后兼容）
    @property
    def LLM_MODEL(self) -> str:
        return self.current_llm_model["model"]

    @property
    def LLM_MODEL_NAME(self) -> str:
        return self.current_llm_model["name"]

    # MCP 配置
    MCP_DISABLED: bool = os.getenv("MCP_DISABLED", "false").lower() == "true"
    MCP_TRANSPORT: str = os.getenv("MCP_TRANSPORT", "stdio")  # stdio 或 http
    MCP_COMMAND: str = os.getenv("MCP_COMMAND", "python")
    MCP_ARGS: str = os.getenv("MCP_ARGS", "../mcp-server/server.py")
    MCP_HTTP_URL: str = os.getenv("MCP_HTTP_URL", "http://localhost:8080/sse")
    
    # MCP 可靠性配置
    MCP_TIMEOUT: int = int(os.getenv("MCP_TIMEOUT", "30"))  # 单次请求超时秒数
    MCP_MAX_RETRIES: int = int(os.getenv("MCP_MAX_RETRIES", "2"))  # 最大重试次数
    MCP_RECONNECT_DELAY: float = float(os.getenv("MCP_RECONNECT_DELAY", "1.0"))  # 重连延迟秒数
    MCP_MAX_RECONNECT_ATTEMPTS: int = int(os.getenv("MCP_MAX_RECONNECT_ATTEMPTS", "3"))  # 最大重连次数
    MCP_CIRCUIT_BREAKER_THRESHOLD: int = int(os.getenv("MCP_CIRCUIT_BREAKER_THRESHOLD", "5"))  # 熔断阈值（连续失败次数）
    MCP_CIRCUIT_BREAKER_TIMEOUT: int = int(os.getenv("MCP_CIRCUIT_BREAKER_TIMEOUT", "30"))  # 熔断恢复时间秒数
    
    # LLM 可靠性配置
    LLM_TIMEOUT: int = int(os.getenv("LLM_TIMEOUT", "120"))  # LLM请求超时秒数
    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))  # LLM最大重试次数
    
    AUTH_ENABLED: bool = os.getenv("AUTH_ENABLED", "true").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    @classmethod
    def init_dirs(cls):
        for d in [cls.UPLOAD_DIR, cls.OUTPUT_DIR, cls.DATA_DIR]:
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
