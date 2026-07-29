"""
LLM同步客户端 - 用于报告生成（后台线程中同步调用）
"""
import logging
import time
import httpx
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM同步客户端，支持重试和降级"""
    
    def __init__(self):
        self.enabled = settings.LLM_ENABLED
        self.base_url = settings.LLM_BASE_URL.rstrip("/")
        self.api_key = settings.LLM_API_KEY
        self.timeout = settings.LLM_TIMEOUT
        self.max_retries = settings.LLM_MAX_RETRIES
        self.model = self._get_model_name()
    
    def _get_model_name(self) -> str:
        """根据配置获取当前模型名称"""
        mode = settings.LLM_MODEL_MODE
        if mode == "primary":
            return settings.LLM_MODEL_PRIMARY
        elif mode == "v32":
            return settings.LLM_MODEL_V32
        elif mode == "pro":
            return settings.LLM_MODEL_PRO
        else:
            return settings.LLM_MODEL_DEV
    
    def is_available(self) -> bool:
        """检查LLM是否可用"""
        return (
            self.enabled and 
            bool(self.api_key) and 
            self.api_key != "your-api-key-here" and
            bool(self.base_url)
        )
    
    def chat(
        self, 
        system_prompt: str, 
        user_prompt: str, 
        temperature: float = None,
        max_tokens: int = None
    ) -> str:
        """
        同步调用LLM Chat Completions API
        
        Returns:
            LLM返回的文本内容
            
        Raises:
            Exception: 调用失败（所有重试均失败）
        """
        if temperature is None:
            temperature = getattr(settings, f"LLM_MODEL_{self._current_mode_suffix()}_TEMPERATURE", 0.3)
        if max_tokens is None:
            max_tokens = getattr(settings, f"LLM_MODEL_{self._current_mode_suffix()}_MAX_TOKENS", 4096)
        
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }
        
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.post(url, json=payload, headers=headers)
                    response.raise_for_status()
                    data = response.json()
                    
                    if "choices" in data and len(data["choices"]) > 0:
                        content = data["choices"][0]["message"]["content"]
                        return content.strip()
                    else:
                        raise ValueError(f"LLM返回格式异常: {data}")
                        
            except Exception as e:
                last_error = e
                logger.warning(f"[LLM] 第{attempt+1}次调用失败: {e}")
                if attempt < self.max_retries:
                    time.sleep(2 ** attempt)  # 指数退避
        
        raise last_error or RuntimeError("LLM调用失败")
    
    def _current_mode_suffix(self) -> str:
        mode = settings.LLM_MODEL_MODE
        if mode == "primary":
            return "PRIMARY"
        elif mode == "v32":
            return "V32"
        elif mode == "pro":
            return "PRO"
        else:
            return "DEV"


# 全局单例
_llm_client = None

def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
