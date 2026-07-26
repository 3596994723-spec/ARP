/**
 * 前端统一错误处理工具
 *
 * 错误码分类：
 * - 1xxx - 通用错误
 * - 2xxx - 用户相关
 * - 3xxx - 文件/上传相关
 * - 4xxx - 分析/计算相关
 * - 5xxx - AI/Agent相关
 * - 6xxx - 系统/服务相关
 */

// 错误严重程度
export type ErrorSeverity = 'info' | 'warning' | 'error' | 'critical';

// 错误分类（用于前端判断处理策略）
export type ErrorCategory =
  | 'retryable'      // 可重试：用户点击重试即可
  | 'user_action'    // 需要用户操作：如检查输入、重新上传等
  | 'contact_support' // 需要联系客服
  | 'navigate'       // 需要跳转：如登录页
  | 'info';          // 仅提示信息

// 错误信息配置
export interface ErrorInfo {
  code: number;
  message: string;
  category: ErrorCategory;
  severity: ErrorSeverity;
  suggestion?: string;       // 建议操作文本
  actionLabel?: string;      // 操作按钮文本
  actionType?: 'retry' | 'navigate' | 'contact' | 'none';
  actionPath?: string;       // 跳转路径（navigate 类型）
}

// ============================================================
// 错误码与友好信息映射
// ============================================================

const ERROR_MAP: Record<number, Omit<ErrorInfo, 'code'>> = {
  // ---------- 通用错误 1xxx ----------
  1001: {
    message: '参数错误，请检查输入',
    category: 'user_action',
    severity: 'warning',
    suggestion: '请检查您填写的内容是否完整、格式是否正确',
    actionLabel: '重新输入',
    actionType: 'none',
  },
  1002: {
    message: '未授权，请先登录',
    category: 'navigate',
    severity: 'warning',
    suggestion: '您的登录状态已失效，请重新登录后继续操作',
    actionLabel: '去登录',
    actionType: 'navigate',
    actionPath: '/login',
  },
  1003: {
    message: '权限不足，无法执行此操作',
    category: 'contact_support',
    severity: 'warning',
    suggestion: '您的账号没有执行此操作的权限，请联系管理员开通',
    actionLabel: '联系客服',
    actionType: 'contact',
  },
  1004: {
    message: '资源不存在',
    category: 'user_action',
    severity: 'warning',
    suggestion: '您访问的内容可能已被删除或不存在，请检查后重试',
    actionType: 'none',
  },
  1005: {
    message: '操作过于频繁，请稍后再试',
    category: 'retryable',
    severity: 'warning',
    suggestion: '您的操作太频繁啦，休息一下再试试吧',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },
  1006: {
    message: '请求超时，请稍后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '网络有点慢，您可以检查一下网络连接后重试',
    actionLabel: '重新尝试',
    actionType: 'retry',
  },
  1007: {
    message: '服务暂时不可用，请稍后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '服务器正在休息，请稍后再试',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },

  // ---------- 用户相关 2xxx ----------
  2001: {
    message: '用户名或密码错误',
    category: 'user_action',
    severity: 'warning',
    suggestion: '请检查用户名和密码是否输入正确，注意区分大小写',
    actionLabel: '重新输入',
    actionType: 'none',
  },
  2002: {
    message: '用户名已存在',
    category: 'user_action',
    severity: 'warning',
    suggestion: '该用户名已被注册，请换一个试试',
    actionType: 'none',
  },
  2003: {
    message: '邮箱已被注册',
    category: 'user_action',
    severity: 'warning',
    suggestion: '该邮箱已被注册，您可以直接登录或使用其他邮箱',
    actionLabel: '去登录',
    actionType: 'navigate',
    actionPath: '/login',
  },
  2004: {
    message: '用户不存在',
    category: 'user_action',
    severity: 'warning',
    suggestion: '未找到该用户，请检查账号是否正确',
    actionType: 'none',
  },
  2005: {
    message: '原密码错误',
    category: 'user_action',
    severity: 'warning',
    suggestion: '请确认原密码是否输入正确',
    actionType: 'none',
  },
  2006: {
    message: '密码长度不足，至少需要6位',
    category: 'user_action',
    severity: 'warning',
    suggestion: '为了账号安全，密码长度至少需要6位字符',
    actionType: 'none',
  },
  2007: {
    message: '账号已被禁用，请联系管理员',
    category: 'contact_support',
    severity: 'error',
    suggestion: '您的账号已被禁用，如有疑问请联系客服或管理员',
    actionLabel: '联系客服',
    actionType: 'contact',
  },
  2008: {
    message: '登录已过期，请重新登录',
    category: 'navigate',
    severity: 'warning',
    suggestion: '您的登录状态已过期，请重新登录',
    actionLabel: '去登录',
    actionType: 'navigate',
    actionPath: '/login',
  },

  // ---------- 文件/上传相关 3xxx ----------
  3001: {
    message: '文件格式不支持，请上传Excel或PDF文件',
    category: 'user_action',
    severity: 'warning',
    suggestion: '目前支持 .xlsx、.xls 和 .pdf 格式的文件，请检查文件格式后重新上传',
    actionLabel: '重新上传',
    actionType: 'none',
  },
  3002: {
    message: '文件太大，请上传不超过50MB的文件',
    category: 'user_action',
    severity: 'warning',
    suggestion: '单个文件不能超过50MB，请压缩文件或拆分后重新上传',
    actionLabel: '重新上传',
    actionType: 'none',
  },
  3003: {
    message: '文件已损坏或无法读取，请重新上传',
    category: 'user_action',
    severity: 'error',
    suggestion: '文件可能已损坏，或者不是有效的Excel/PDF文件，请检查后重新上传',
    actionLabel: '重新上传',
    actionType: 'none',
  },
  3004: {
    message: '上传失败，请检查网络后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '网络连接不稳定导致上传失败，请检查网络后重试',
    actionLabel: '重新上传',
    actionType: 'retry',
  },
  3005: {
    message: '报表格式不规范，无法自动识别，请检查报表格式',
    category: 'user_action',
    severity: 'warning',
    suggestion: '请确保报表包含标准的财务科目名称和数据格式，必要时可参考模板调整',
    actionType: 'none',
  },
  3006: {
    message: '任务不存在或已被删除',
    category: 'user_action',
    severity: 'warning',
    suggestion: '该任务可能已被删除，请返回任务列表查看',
    actionType: 'none',
  },
  3007: {
    message: '文件不存在或已被删除',
    category: 'user_action',
    severity: 'warning',
    suggestion: '该文件可能已被删除，请重新上传',
    actionLabel: '重新上传',
    actionType: 'none',
  },
  3008: {
    message: '上传文件数量超出限制',
    category: 'user_action',
    severity: 'warning',
    suggestion: '每个任务最多支持上传10个文件，请减少文件数量后重试',
    actionType: 'none',
  },
  3009: {
    message: '文件解析失败，请确认文件内容格式正确',
    category: 'user_action',
    severity: 'error',
    suggestion: '系统无法解析该文件内容，请确认文件没有加密、没有损坏，并且格式正确',
    actionLabel: '重新上传',
    actionType: 'none',
  },

  // ---------- 分析/计算相关 4xxx ----------
  4001: {
    message: '报表数据不完整，缺少必要的财务科目',
    category: 'user_action',
    severity: 'warning',
    suggestion: '报表中缺少部分必要的财务科目，导致无法完整分析，请补充数据后重试',
    actionType: 'none',
  },
  4002: {
    message: '计算失败，请检查数据是否正确',
    category: 'retryable',
    severity: 'error',
    suggestion: '计算过程中出现异常，请检查报表数据是否正确后重试',
    actionLabel: '重新计算',
    actionType: 'retry',
  },
  4003: {
    message: '报告生成失败，请稍后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '报告生成时出现问题，请稍后重试，如多次失败请联系客服',
    actionLabel: '重新生成',
    actionType: 'retry',
  },
  4004: {
    message: '数据格式不正确，无法进行分析',
    category: 'user_action',
    severity: 'warning',
    suggestion: '数据格式不符合分析要求，请检查数据格式后重试',
    actionType: 'none',
  },
  4005: {
    message: '分析任务正在处理中，请耐心等待',
    category: 'info',
    severity: 'info',
    suggestion: '任务正在后台处理中，请稍候...',
    actionType: 'none',
  },
  4006: {
    message: '风险评估失败，请检查数据后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '风险评估过程中出现异常，请检查数据后重试',
    actionLabel: '重新评估',
    actionType: 'retry',
  },

  // ---------- AI/Agent相关 5xxx ----------
  5001: {
    message: 'AI服务暂时不可用，请稍后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: 'AI分析服务暂时无法响应，请稍后再试，如持续失败请联系客服',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },
  5002: {
    message: 'AI响应超时，请重试',
    category: 'retryable',
    severity: 'warning',
    suggestion: 'AI处理时间较长导致超时，请重试，复杂问题建议拆分成多个小问题',
    actionLabel: '重新发送',
    actionType: 'retry',
  },
  5003: {
    message: '工具调用失败，请稍后重试',
    category: 'retryable',
    severity: 'warning',
    suggestion: '调用分析工具时出现问题，请稍后重试',
    actionLabel: '重新尝试',
    actionType: 'retry',
  },
  5004: {
    message: 'AI模型配置错误，请联系管理员',
    category: 'contact_support',
    severity: 'critical',
    suggestion: '系统AI模型配置存在问题，请联系管理员或客服处理',
    actionLabel: '联系客服',
    actionType: 'contact',
  },
  5005: {
    message: '智能分析功能暂未启用',
    category: 'info',
    severity: 'info',
    suggestion: '智能分析功能尚未启用，请联系管理员开通',
    actionLabel: '联系客服',
    actionType: 'contact',
  },
  5006: {
    message: '对话已断开，请重新发送消息',
    category: 'retryable',
    severity: 'warning',
    suggestion: '对话连接已断开，请重新发送您的问题',
    actionLabel: '重新发送',
    actionType: 'retry',
  },

  // ---------- 扣子 Coze 相关 51xx ----------
  5101: {
    message: '扣子智能体API密钥未配置',
    category: 'contact_support',
    severity: 'error',
    suggestion: '管理员尚未配置扣子API密钥，请联系管理员开通扣子智能体服务',
    actionLabel: '联系客服',
    actionType: 'contact',
  },
  5102: {
    message: '扣子智能体服务异常',
    category: 'retryable',
    severity: 'warning',
    suggestion: '扣子云端服务暂时不可用，您可以稍后重试，或切换到本地TRAE智能体继续使用',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },
  5103: {
    message: '扣子智能体未配置',
    category: 'contact_support',
    severity: 'error',
    suggestion: '管理员尚未配置扣子智能体ID，请联系管理员完成配置',
    actionLabel: '联系客服',
    actionType: 'contact',
  },

  // ---------- 系统/服务相关 6xxx ----------
  6001: {
    message: '服务器开小差了，请稍后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '服务器遇到了一点小问题，请稍后再试，给您带来不便非常抱歉',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },
  6002: {
    message: '网络连接失败，请检查网络设置',
    category: 'retryable',
    severity: 'error',
    suggestion: '无法连接到服务器，请检查您的网络连接是否正常',
    actionLabel: '重新连接',
    actionType: 'retry',
  },
  6003: {
    message: '数据操作失败，请稍后重试',
    category: 'retryable',
    severity: 'error',
    suggestion: '数据操作时出现异常，请稍后重试，如多次失败请联系客服',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },
  6004: {
    message: '系统维护中，请稍后再试',
    category: 'contact_support',
    severity: 'warning',
    suggestion: '系统正在维护升级中，请稍后再试，感谢您的理解',
    actionType: 'none',
  },
  6005: {
    message: '第三方服务调用失败，请稍后重试',
    category: 'retryable',
    severity: 'warning',
    suggestion: '依赖的第三方服务暂时不可用，请稍后重试',
    actionLabel: '稍后重试',
    actionType: 'retry',
  },
};

// 默认错误配置（未知错误码时使用）
const DEFAULT_ERROR: Omit<ErrorInfo, 'code'> = {
  message: '发生未知错误，请稍后重试',
  category: 'retryable',
  severity: 'error',
  suggestion: '抱歉，发生了未知错误，请稍后重试，如多次出现请联系客服',
  actionLabel: '稍后重试',
  actionType: 'retry',
};

// ============================================================
// 网络错误映射
// ============================================================

const NETWORK_ERROR_MAP: Record<string, Omit<ErrorInfo, 'code'>> = {
  'Network Error': {
    message: '网络连接失败，请检查网络设置',
    category: 'retryable',
    severity: 'error',
    suggestion: '无法连接到服务器，请检查您的网络连接是否正常',
    actionLabel: '重新连接',
    actionType: 'retry',
  },
  'timeout': {
    message: '请求超时，请稍后重试',
    category: 'retryable',
    severity: 'warning',
    suggestion: '网络有点慢，请求超时了，请检查网络后重试',
    actionLabel: '重新尝试',
    actionType: 'retry',
  },
  'ECONNABORTED': {
    message: '请求已取消',
    category: 'info',
    severity: 'info',
    suggestion: '请求已被取消',
    actionType: 'none',
  },
};

// ============================================================
// 错误处理核心函数
// ============================================================

/**
 * 根据错误码获取友好的错误信息
 */
export function getErrorInfo(code: number): ErrorInfo {
  const info = ERROR_MAP[code];
  if (info) {
    return { code, ...info };
  }
  return { code, ...DEFAULT_ERROR };
}

/**
 * 从错误对象中提取错误码和信息
 * 支持多种错误格式：
 * - 后端返回的 ApiError（有 code 和 message）
 * - Axios 错误
 * - 普通 Error 对象
 * - 字符串
 */
export function parseError(error: any): ErrorInfo {
  // 1. 有 code 字段的情况（后端返回的业务错误）
  if (error && typeof error.code === 'number') {
    return getErrorInfo(error.code);
  }

  // 2. 有 response 的情况（Axios 错误）
  if (error?.response?.data) {
    const data = error.response.data;
    if (typeof data.code === 'number') {
      return getErrorInfo(data.code);
    }
    if (data.message) {
      return {
        ...DEFAULT_ERROR,
        code: error.response.status || 6001,
        message: data.message,
      };
    }
  }

  // 3. 网络错误
  if (error?.message) {
    const msg = error.message;
    for (const [key, info] of Object.entries(NETWORK_ERROR_MAP)) {
      if (msg.includes(key) || msg.toLowerCase().includes(key.toLowerCase())) {
        return { code: 6002, ...info };
      }
    }
    // 超时
    if (error.code === 'ECONNABORTED' || msg.includes('timeout')) {
      return { code: 1006, ...NETWORK_ERROR_MAP['timeout'] };
    }
  }

  // 4. 字符串错误
  if (typeof error === 'string') {
    return {
      ...DEFAULT_ERROR,
      code: 6001,
      message: error,
    };
  }

  // 5. 兜底
  return { code: 6001, ...DEFAULT_ERROR };
}

/**
 * 判断错误是否可重试
 */
export function isRetryable(error: any): boolean {
  const info = parseError(error);
  return info.category === 'retryable';
}

/**
 * 获取错误的建议操作文本
 */
export function getErrorSuggestion(error: any): string {
  const info = parseError(error);
  return info.suggestion || info.message;
}

/**
 * 格式化错误用于显示（标题 + 建议）
 */
export function formatErrorForDisplay(error: any): { title: string; suggestion: string } {
  const info = parseError(error);
  return {
    title: info.message,
    suggestion: info.suggestion || '',
  };
}

// ============================================================
// 错误分类辅助函数
// ============================================================

/**
 * 判断是否是认证相关错误（需要跳转登录）
 */
export function isAuthError(error: any): boolean {
  const info = parseError(error);
  return info.code === 1002 || info.code === 2008;
}

/**
 * 判断是否是文件相关错误
 */
export function isFileError(error: any): boolean {
  const info = parseError(error);
  return info.code >= 3000 && info.code < 4000;
}

/**
 * 判断是否是 AI 相关错误
 */
export function isAIError(error: any): boolean {
  const info = parseError(error);
  return info.code >= 5000 && info.code < 6000;
}

/**
 * 获取错误的图标名称（用于UI展示）
 */
export function getErrorIcon(severity: ErrorSeverity): string {
  switch (severity) {
    case 'info':
      return 'info';
    case 'warning':
      return 'alert-triangle';
    case 'error':
      return 'x-circle';
    case 'critical':
      return 'alert-octagon';
    default:
      return 'alert-triangle';
  }
}
