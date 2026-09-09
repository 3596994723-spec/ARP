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
    ENV: str = os.getenv("ENV", "development")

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
    ALLOWED_EXTENSIONS: list = ["xlsx", "xls", "csv", "pdf"]
    MAX_FILES_PER_TASK: int = int(os.getenv("MAX_FILES_PER_TASK", "10"))

    # 是否使用真实财务分析引擎（否则使用模拟模式）
    USE_REAL_ENGINE: bool = os.getenv("USE_REAL_ENGINE", "true").lower() == "true"

    # 是否启用demo数据（开发环境true，生产环境false）
    ENABLE_DEMO_DATA: bool = os.getenv("ENABLE_DEMO_DATA", "false").lower() == "true"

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

    # ========== Pro 旗舰模型：DeepSeek-V4-Pro ==========
    LLM_MODEL_PRO: str = os.getenv(
        "LLM_MODEL_PRO", "deepseek-ai/DeepSeek-V4-Pro"
    )
    LLM_MODEL_PRO_NAME: str = os.getenv(
        "LLM_MODEL_PRO_NAME", "DeepSeek-V4-Pro（旗舰）"
    )
    LLM_MODEL_PRO_TEMPERATURE: float = float(
        os.getenv("LLM_MODEL_PRO_TEMPERATURE", "0.3")
    )
    LLM_MODEL_PRO_MAX_TOKENS: int = int(
        os.getenv("LLM_MODEL_PRO_MAX_TOKENS", "8192")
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
        elif mode == "pro":
            return {
                "model": self.LLM_MODEL_PRO,
                "name": self.LLM_MODEL_PRO_NAME,
                "temperature": self.LLM_MODEL_PRO_TEMPERATURE,
                "max_tokens": self.LLM_MODEL_PRO_MAX_TOKENS,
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

    # ========== 扣子 Coze 配置 ==========
    # 是否启用扣子智能体（否则使用本地Agent引擎）
    COZE_ENABLED: bool = os.getenv("COZE_ENABLED", "false").lower() == "true"
    # 扣子API基础地址
    COZE_API_BASE: str = os.getenv("COZE_API_BASE", "https://api.coze.cn")
    # 扣子API密钥（PAT令牌）
    COZE_API_KEY: str = os.getenv("COZE_API_KEY", "")
    # 扣子智能体Bot ID
    COZE_BOT_ID: str = os.getenv("COZE_BOT_ID", "")
    # 扣子API超时秒数
    COZE_TIMEOUT: int = int(os.getenv("COZE_TIMEOUT", "120"))
    # 扣子最大重试次数
    COZE_MAX_RETRIES: int = int(os.getenv("COZE_MAX_RETRIES", "2"))

    # ========== RAG 知识库配置 ==========
    RAG_ENABLED: bool = os.getenv("RAG_ENABLED", "true").lower() == "true"
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-zh-v1.5")
    EMBEDDING_BASE_URL: str = os.getenv("EMBEDDING_BASE_URL", "")  # 为空则复用 LLM_BASE_URL
    EMBEDDING_API_KEY: str = os.getenv("EMBEDDING_API_KEY", "")  # 为空则复用 LLM_API_KEY
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "3"))
    FAISS_INDEX_PATH: str = os.getenv("FAISS_INDEX_PATH", "data/faiss/index.faiss")
    KNOWLEDGE_BASE_PATH: str = os.getenv("KNOWLEDGE_BASE_PATH", "data/knowledge_base.json")

    @property
    def embedding_base_url(self) -> str:
        """获取Embedding API Base URL，优先使用EMBEDDING_BASE_URL，否则复用LLM_BASE_URL"""
        return self.EMBEDDING_BASE_URL or self.LLM_BASE_URL

    @property
    def embedding_api_key(self) -> str:
        """获取Embedding API Key，优先使用EMBEDDING_API_KEY，否则复用LLM_API_KEY"""
        return self.EMBEDDING_API_KEY or self.LLM_API_KEY

    @property
    def faiss_index_path_abs(self) -> Path:
        """获取FAISS索引文件的绝对路径"""
        p = Path(self.FAISS_INDEX_PATH)
        if p.is_absolute():
            return p
        return BASE_DIR / self.FAISS_INDEX_PATH

    @property
    def knowledge_base_path_abs(self) -> Path:
        """获取知识库JSON文件的绝对路径"""
        p = Path(self.KNOWLEDGE_BASE_PATH)
        if p.is_absolute():
            return p
        return BASE_DIR / self.KNOWLEDGE_BASE_PATH

    # ========== 性能优化配置 ==========
    # 是否启用 LLM 并发生成（各章节LLM调用并行，显著提升报告生成速度）
    PERF_LLM_PARALLEL: bool = os.getenv("PERF_LLM_PARALLEL", "true").lower() == "true"
    # LLM 并发最大线程数（建议 3-5，避免触发API限流）
    PERF_LLM_MAX_WORKERS: int = int(os.getenv("PERF_LLM_MAX_WORKERS", "4"))
    # 是否启用数据库批量插入优化
    PERF_BULK_INSERT: bool = os.getenv("PERF_BULK_INSERT", "true").lower() == "true"
    # 是否启用指标计算与勾稽校验并行
    PERF_CALC_ARTIC_PARALLEL: bool = os.getenv("PERF_CALC_ARTIC_PARALLEL", "true").lower() == "true"

    AUTH_ENABLED: bool = os.getenv("AUTH_ENABLED", "true").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    @classmethod
    def init_dirs(cls):
        for d in [cls.UPLOAD_DIR, cls.OUTPUT_DIR, cls.DATA_DIR]:
            d.mkdir(parents=True, exist_ok=True)
        # 创建 FAISS 索引目录
        faiss_dir = settings.faiss_index_path_abs.parent
        faiss_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
