// 对话消息角色
export type MessageRole = 'user' | 'assistant' | 'system';

// 溯源引用（消息内）
export interface MessageCitation {
  citation_id: number;
  citation_no: string;
  start_index: number;
  end_index: number;
}

// 单条消息
export interface ChatMessage {
  id: number;
  role: MessageRole;
  content: string;
  timestamp: string;
  citations?: MessageCitation[];
  isStreaming?: boolean;
}

// 对话会话
export interface Conversation {
  id: number;
  title: string;
  last_message: string;
  last_message_time: string;
  message_count: number;
  task_id?: number;
  created_at: string;
}

// 快捷问题
export interface QuickQuestion {
  id: string;
  text: string;
  category: string;
}
