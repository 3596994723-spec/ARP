from datetime import datetime
from typing import Any, Generic, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")

class ApiResponse(BaseModel, Generic[T]):
    code: int = Field(default=0, description="响应码，0表示成功")
    message: str = Field(default="success", description="响应消息")
    data: Optional[T] = Field(default=None, description="响应数据")
    request_id: str = Field(default="", description="请求ID")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="时间戳")

class PageParams(BaseModel):
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")

class PageResult(BaseModel, Generic[T]):
    items: list[T] = Field(default_factory=list, description="数据列表")
    total: int = Field(default=0, description="总数")
    page: int = Field(default=1, description="当前页码")
    page_size: int = Field(default=20, description="每页数量")
    total_pages: int = Field(default=0, description="总页数")

def success_response(data: Any = None, message: str = "success") -> dict:
    import uuid
    return {
        "code": 0,
        "message": message,
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat()
    }

def error_response(code: int, message: str, data: Any = None) -> dict:
    import uuid
    return {
        "code": code,
        "message": message,
        "data": data,
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat()
    }
