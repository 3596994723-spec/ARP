"""
审报通 Agent 模块初始化
"""

from app.agents.engine import AgentEngine, get_agent_engine
from app.agents.prompts import (
    get_system_prompt,
    get_prompt_version,
    FULL_PROMPT,
    COMPACT_PROMPT,
    TOOL_ONLY_PROMPT,
    TEACHING_PROMPT,
)

__all__ = [
    "AgentEngine",
    "get_agent_engine",
    "get_system_prompt",
    "get_prompt_version",
    "FULL_PROMPT",
    "COMPACT_PROMPT",
    "TOOL_ONLY_PROMPT",
    "TEACHING_PROMPT",
]
