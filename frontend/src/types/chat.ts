// 对话消息角色
export type MessageRole = 'user' | 'assistant' | 'system';

// 引擎类型
export type ChatEngine = 'local' | 'coze';

// 可信度等级
export type ConfidenceLevel = 'high' | 'medium' | 'low';

// 溯源引用（消息内）
export interface MessageCitation {
  citation_id: number;
  citation_no: string;
  source_type: string;
  source_name: string;
  source_detail: string;
  original_value?: string;
  confidence: ConfidenceLevel;
  cell_address?: string;
  task_id?: number;
  extra?: Record<string, any>;
}

// 可信度信息
export interface ConfidenceInfo {
  level: ConfidenceLevel;
  score: number;
  label?: string;
  description?: string;
  high_count?: number;
  medium_count?: number;
  low_count?: number;
  total_citations?: number;
}

// 建议操作（分析完成后的引导按钮）
export interface SuggestedAction {
  id: string;
  label: string;
  type: 'navigate' | 'action';
  path?: string;
  icon?: string;
  variant?: 'primary' | 'secondary';
}

// 单条消息
export interface ChatMessage {
  id: number;
  role: MessageRole;
  content: string;
  timestamp: string;
  citations?: MessageCitation[];
  confidence?: ConfidenceInfo;
  isStreaming?: boolean;
  tokens_used?: number;
  response_time_ms?: number;
  error_message?: string;
  error_code?: number;
  error_suggestion?: string;
  error_retryable?: boolean;
  attachedFiles?: Array<{
    file_id: number;
    original_filename: string;
    file_size: number;
    file_type: string;
  }>;
  tool_calls?: Array<{
    name: string;
    status: 'pending' | 'running' | 'success' | 'failed';
    params?: Record<string, any>;
    result?: string;
    error?: string;
  }>;
  suggested_actions?: SuggestedAction[];
  // 消息来源引擎
  engine?: ChatEngine;
}

// 对话会话
export interface Conversation {
  id: number;
  title: string;
  last_message: string;
  last_message_time: string | null;
  message_count: number;
  task_id?: number;
  is_pinned?: boolean;
  created_at: string;
}

// 快捷问题
export interface QuickQuestion {
  id: string;
  text: string;
  category: string;
}
