"""
审报通统一异常处理体系

错误码分类：
- 1xxx - 通用错误
- 2xxx - 用户相关
- 3xxx - 文件/上传相关
- 4xxx - 分析/计算相关
- 5xxx - AI/Agent相关
- 6xxx - 系统/服务相关
"""

from typing import Optional


# ============================================================
# 错误码定义
# ============================================================

ERROR_CODES = {
    # ---------- 通用错误 1xxx ----------
    1001: "参数错误，请检查输入",
    1002: "未授权，请先登录",
    1003: "权限不足，无法执行此操作",
    1004: "资源不存在",
    1005: "操作过于频繁，请稍后再试",
    1006: "请求超时，请稍后重试",
    1007: "服务暂时不可用，请稍后重试",

    # ---------- 用户相关 2xxx ----------
    2001: "用户名或密码错误",
    2002: "用户名已存在",
    2003: "邮箱已被注册",
    2004: "用户不存在",
    2005: "原密码错误",
    2006: "密码长度不足，至少需要6位",
    2007: "账号已被禁用，请联系管理员",
    2008: "登录已过期，请重新登录",

    # ---------- 文件/上传相关 3xxx ----------
    3001: "文件格式不支持，请上传Excel或PDF文件",
    3002: "文件太大，请上传不超过50MB的文件",
    3003: "文件已损坏或无法读取，请重新上传",
    3004: "上传失败，请检查网络后重试",
    3005: "报表格式不规范，无法自动识别，请检查报表格式",
    3006: "任务不存在或已被删除",
    3007: "文件不存在或已被删除",
    3008: "上传文件数量超出限制",
    3009: "文件解析失败，请确认文件内容格式正确",

    # ---------- 分析/计算相关 4xxx ----------
    4001: "报表数据不完整，缺少必要的财务科目",
    4002: "计算失败，请检查数据是否正确",
    4003: "报告生成失败，请稍后重试",
    4004: "数据格式不正确，无法进行分析",
    4005: "分析任务正在处理中，请耐心等待",
    4006: "风险评估失败，请检查数据后重试",

    # ---------- AI/Agent相关 5xxx ----------
    5001: "AI服务暂时不可用，请稍后重试",
    5002: "AI响应超时，请重试",
    5003: "工具调用失败，请稍后重试",
    5004: "AI模型配置错误，请联系管理员",
    5005: "智能分析功能暂未启用",
    5006: "对话已断开，请重新发送消息",

    # ---------- 系统/服务相关 6xxx ----------
    6001: "服务器开小差了，请稍后重试",
    6002: "网络连接失败，请检查网络设置",
    6003: "数据库操作失败，请稍后重试",
    6004: "系统维护中，请稍后再试",
    6005: "第三方服务调用失败，请稍后重试",
}


# ============================================================
# 错误分类（用于前端判断处理策略）
# ============================================================

# 可重试的错误码
RETRYABLE_ERRORS = {
    1005,  # 操作过于频繁
    1006,  # 请求超时
    1007,  # 服务暂时不可用
    3004,  # 上传失败
    4002,  # 计算失败
    4003,  # 报告生成失败
    4006,  # 风险评估失败
    5001,  # AI服务不可用
    5002,  # AI响应超时
    5003,  # 工具调用失败
    6001,  # 服务器错误
    6002,  # 网络连接失败
    6003,  # 数据库操作失败
    6005,  # 第三方服务调用失败
}

# 需要联系客服的错误码
CONTACT_SUPPORT_ERRORS = {
    5004,  # AI模型配置错误
    6004,  # 系统维护中
}


# ============================================================
# 统一异常基类
# ============================================================

class AppError(Exception):
    """
    应用统一异常基类

    Attributes:
        code: 错误码
        message: 用户友好的错误信息（会返回给前端）
        detail: 技术细节（仅记录日志，不返回给前端）
    """

    def __init__(
        self,
        code: int,
        message: Optional[str] = None,
        detail: Optional[str] = None,
    ):
        # 如果没有传入 message，从错误码表中查找
        if message is None:
            message = ERROR_CODES.get(code, "未知错误")
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail

    def __str__(self) -> str:
        if self.detail:
            return f"[AppError {self.code}] {self.message} - {self.detail}"
        return f"[AppError {self.code}] {self.message}"

    def __repr__(self) -> str:
        return f"AppError(code={self.code}, message={self.message!r}, detail={self.detail!r})"


# ============================================================
# 常用异常快捷函数
# ============================================================

def bad_request(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """参数错误"""
    return AppError(1001, message=message, detail=detail)


def unauthorized(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """未授权"""
    return AppError(1002, message=message, detail=detail)


def forbidden(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """权限不足"""
    return AppError(1003, message=message, detail=detail)


def not_found(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """资源不存在"""
    return AppError(1004, message=message, detail=detail)


def too_many_requests(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """操作过于频繁"""
    return AppError(1005, message=message, detail=detail)


def file_format_error(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """文件格式错误"""
    return AppError(3001, message=message, detail=detail)


def file_too_large(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """文件过大"""
    return AppError(3002, message=message, detail=detail)


def file_corrupted(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """文件损坏"""
    return AppError(3003, message=message, detail=detail)


def ai_service_unavailable(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """AI服务不可用"""
    return AppError(5001, message=message, detail=detail)


def ai_timeout(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """AI响应超时"""
    return AppError(5002, message=message, detail=detail)


def internal_error(message: Optional[str] = None, detail: Optional[str] = None) -> AppError:
    """服务器内部错误"""
    return AppError(6001, message=message, detail=detail)


# ============================================================
# HTTP 状态码映射
# ============================================================

def get_http_status(code: int) -> int:
    """
    根据错误码获取对应的 HTTP 状态码

    Args:
        code: 业务错误码

    Returns:
        HTTP 状态码
    """
    if 1000 <= code < 2000:
        # 通用错误
        if code == 1001:
            return 400  # Bad Request
        if code == 1002:
            return 401  # Unauthorized
        if code == 1003:
            return 403  # Forbidden
        if code == 1004:
            return 404  # Not Found
        if code == 1005:
            return 429  # Too Many Requests
        if code == 1006:
            return 408  # Request Timeout
        return 400

    if 2000 <= code < 3000:
        # 用户相关
        return 400

    if 3000 <= code < 4000:
        # 文件/上传相关
        if code in (3006, 3007):
            return 404
        return 400

    if 4000 <= code < 5000:
        # 分析/计算相关
        if code == 4005:
            return 409  # Conflict
        return 400

    if 5000 <= code < 6000:
        # AI/Agent相关
        if code in (5001, 5002, 5003):
            return 503  # Service Unavailable
        return 500

    if 6000 <= code < 7000:
        # 系统/服务相关
        if code == 6002:
            return 502  # Bad Gateway
        if code == 6004:
            return 503  # Service Unavailable
        return 500

    return 500
