import { get, post, put } from './index';
import type { Conversation, ChatMessage, ChatEngine, MessageCitation, ConfidenceInfo } from '@/types';
import { parseError } from '@/utils/errors';

export interface ToolCallInfo {
  name: string;
  status: 'pending' | 'running' | 'success' | 'failed';
  params?: Record<string, any>;
  result?: string;
  error?: string;
}

export interface RagResultItem {
  title: string;
  content: string;
  source: string;
  similarity: number;
  category?: string;
}

interface SendMessageCallbacks {
  onMessage?: (content: string, isDone?: boolean) => void;
  onThinking?: (content: string, isDone?: boolean) => void;
  onRagResult?: (results: RagResultItem[]) => void;
  onToolStart?: (toolName: string) => void;
  onToolEnd?: (toolName: string, result?: string) => void;
  onToolError?: (toolName: string, error?: string) => void;
  onComplete?: (fullContent: string, toolCalls?: ToolCallInfo[], citations?: MessageCitation[], confidence?: ConfidenceInfo) => void;
  onError?: (error: any) => void;
}

export const getConversations = () => {
  return get<Conversation[]>('/chat/conversations');
};

export interface SearchResultMessage {
  id: number;
  content: string;
  role: string;
  created_at: string;
}

export interface SearchConversationResult {
  id: number;
  title: string;
  last_message: string;
  last_message_time: string;
  message_count: number;
  task_id: number | null;
  created_at: string;
  match_count: number;
  matched_messages: SearchResultMessage[];
}

export const searchConversations = (keyword: string) => {
  return get<SearchConversationResult[]>('/chat/conversations/search', {
    params: { keyword },
  });
};

export const createConversation = (data: { title?: string; task_id?: number }) => {
  return post<Conversation>('/chat/conversations', null, { params: data });
};

export const updateConversation = (conversationId: number, data: { title: string }) => {
  return put<Conversation>(`/chat/conversations/${conversationId}`, null, { params: data });
};

export const pinConversation = (conversationId: number) => {
  return put<{ id: number; is_pinned: boolean; updated_at: string }>(
    `/chat/conversations/${conversationId}/pin`
  );
};

export const unpinConversation = (conversationId: number) => {
  return put<{ id: number; is_pinned: boolean; updated_at: string }>(
    `/chat/conversations/${conversationId}/unpin`
  );
};

export const getMessages = (conversationId: number) => {
  return get<ChatMessage[]>(`/chat/conversations/${conversationId}/messages`);
};

export interface QuickQuestion {
  id: string;
  text: string;
  category: string;
}

export interface QuickQuestionsResponse {
  questions: QuickQuestion[];
  has_task_context: boolean;
  task_id: number | null;
}

export const getQuickQuestions = (taskId?: number) => {
  return get<QuickQuestionsResponse>('/chat/quick-questions', {
    params: taskId ? { task_id: taskId } : {},
  });
};

const getAuthToken = (): string | null => {
  try {
    const authStorage = localStorage.getItem('sbt-auth-storage');
    if (authStorage) {
      const parsed = JSON.parse(authStorage);
      const token = parsed.state?.token;
      return token ? `Bearer ${token}` : null;
    }
  } catch {
    // ignore
  }
  return null;
};

/**
 * 发送消息（支持 SSE 流式和工具调用）
 */
export const sendMessage = (
  conversationId: number,
  content: string,
  callbacks: SendMessageCallbacks,
  engine: ChatEngine = 'coze',
  taskId?: number,
  streamMode: 'standard' | 'delta' = 'delta',
  regenerate?: boolean
) => {
  return new Promise<ChatMessage>((resolve, reject) => {
    const requestId = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const COMPLETION_TIMEOUT = 120000;
    const url = `/api/v1/chat/conversations/${conversationId}/messages`;
    const token = getAuthToken();

    console.debug(`[SSE ${requestId}] Starting request, conversation: ${conversationId}, taskId: ${taskId || 'none'}, streamMode: ${streamMode}`);

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    if (token) {
      headers['Authorization'] = token;
    }

    let hasCompleted = false;
    let hasError = false;
    let fullContent = '';
    let fullThinking = '';
    let toolCalls: ToolCallInfo[] = [];
    let citations: MessageCitation[] = [];
    let confidence: ConfidenceInfo | undefined;
    let completionTimer: number | null = null;
    let doneEventReceived = false;

    const resetCompletionTimer = () => {
      if (completionTimer) {
        clearTimeout(completionTimer);
      }
      completionTimer = window.setTimeout(() => {
        if (!hasCompleted && !hasError) {
          console.warn(`[SSE ${requestId}] Completion timeout after ${COMPLETION_TIMEOUT}ms`);
          // 使用友好的超时错误
          const errorInfo = parseError({ code: 5002 });
          const err = new Error(errorInfo.message) as any;
          err.bizCode = errorInfo.code;
          err.friendlyMessage = errorInfo.message;
          err.suggestion = errorInfo.suggestion;
          err.isRetryable = errorInfo.category === 'retryable';
          handleError(err);
        }
      }, COMPLETION_TIMEOUT);
    };

    const complete = (source: string = 'unknown') => {
      // 先设置标志，再检查，确保幂等性
      if (hasCompleted || hasError) {
        console.debug(`[SSE ${requestId}] complete() called from [${source}] but already completed/error, skipping`);
        return;
      }
      hasCompleted = true;
      doneEventReceived = true;
      console.debug(`[SSE ${requestId}] Completing from [${source}], content length: ${fullContent.length}, tool calls: ${toolCalls.length}`);

      if (completionTimer) {
        clearTimeout(completionTimer);
        completionTimer = null;
      }

      // 标记思考完成
      if (fullThinking) {
        callbacks.onThinking?.(fullThinking, true);
      }

      callbacks.onComplete?.(fullContent, toolCalls, citations, confidence);
      const msg: ChatMessage = {
        id: Date.now(),
        role: 'assistant',
        content: fullContent,
        timestamp: new Date().toISOString(),
        tool_calls: toolCalls,
        citations: citations.length > 0 ? citations : undefined,
        confidence,
      };
      resolve(msg);
    };

    const handleError = (error: any) => {
      if (hasCompleted || hasError) {
        console.debug(`[SSE ${requestId}] handleError() called but already completed/error, skipping`);
        return;
      }

      hasError = true;
      console.error(`[SSE ${requestId}] Error:`, error);

      if (completionTimer) {
        clearTimeout(completionTimer);
        completionTimer = null;
      }

      callbacks.onError?.(error);
      reject(error);
    };

    fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        content,
        engine,
        stream_mode: streamMode,
        ...(taskId ? { task_id: taskId } : {}),
        ...(regenerate ? { regenerate: true } : {}),
      }),
    })
      .then((response) => {
        if (!response.ok) {
          // 尝试从响应中解析错误信息
          response.json().then((data) => {
            const errorInfo = parseError(data);
            const err = new Error(errorInfo.message) as any;
            err.bizCode = errorInfo.code;
            err.friendlyMessage = errorInfo.message;
            err.suggestion = errorInfo.suggestion;
            err.isRetryable = errorInfo.category === 'retryable';
            handleError(err);
          }).catch(() => {
            // 无法解析响应体，使用状态码生成友好错误
            const errorInfo = parseError({ code: response.status === 401 ? 1002 : 6001 });
            const err = new Error(errorInfo.message) as any;
            err.bizCode = errorInfo.code;
            err.friendlyMessage = errorInfo.message;
            err.suggestion = errorInfo.suggestion;
            err.isRetryable = errorInfo.category === 'retryable';
            handleError(err);
          });
          return;
        }

        const reader = response.body?.getReader();
        const decoder = new TextDecoder();

        if (!reader) {
          handleError(new Error('无法获取响应流'));
          return;
        }

        resetCompletionTimer();
        let buffer = '';

        const processEvent = (eventType: string, dataStr: string) => {
          if (hasCompleted || hasError) return;

          try {
            const data = JSON.parse(dataStr);

            if (eventType === 'message') {
              const delta = data.delta || '';
              const contentPiece = data.content || '';
              if (delta) {
                // Delta模式：追加单个字符/片段
                fullContent += delta;
              } else {
                // 标准模式：追加内容块
                fullContent += contentPiece;
              }
              callbacks.onMessage?.(fullContent, false);
            } else if (eventType === 'thinking') {
              const thinkingPiece = data.content || '';
              fullThinking += thinkingPiece;
              callbacks.onThinking?.(fullThinking, false);
            } else if (eventType === 'rag_result') {
              const results = data.results || [];
              callbacks.onRagResult?.(results);
            } else if (eventType === 'tool_start') {
              const toolName = data.tool || '';
              toolCalls.push({
                name: toolName,
                status: 'running',
              });
              callbacks.onToolStart?.(toolName);
            } else if (eventType === 'tool_running') {
              // 工具执行中，UI 可选择显示进度
            } else if (eventType === 'tool_end') {
              const toolName = data.tool || '';
              const result = data.result || '';
              const existing = toolCalls.find((t) => t.name === toolName);
              if (existing) {
                existing.status = 'success';
                existing.result = result;
              }
              callbacks.onToolEnd?.(toolName, result);
            } else if (eventType === 'tool_error') {
              const toolName = data.tool || '';
              const error = data.error || '';
              const existing = toolCalls.find((t) => t.name === toolName);
              if (existing) {
                existing.status = 'failed';
                existing.error = error;
              }
              callbacks.onToolError?.(toolName, error);
            } else if (eventType === 'done') {
              // 如果有完整内容，使用完整内容覆盖（确保Delta模式下内容一致）
              if (data.content && data.content.length > fullContent.length) {
                fullContent = data.content;
              }
              if (data.tool_calls) {
                toolCalls = data.tool_calls;
              }
              if (data.citations) {
                citations = data.citations;
              }
              if (data.confidence) {
                confidence = data.confidence;
              }
              complete('done_event');
            } else if (eventType === 'error') {
              // 使用统一错误处理
              const errorInfo = parseError(data);
              const err = new Error(errorInfo.message) as any;
              err.bizCode = errorInfo.code;
              err.friendlyMessage = errorInfo.message;
              err.suggestion = errorInfo.suggestion;
              err.isRetryable = errorInfo.category === 'retryable';
              handleError(err);
            }
          } catch (e) {
            console.warn(`[SSE ${requestId}] 解析 SSE 事件失败:`, e, dataStr);
          }
        };

        const read = () => {
          if (hasCompleted || hasError) {
            console.debug(`[SSE ${requestId}] read() stopped, completed=${hasCompleted}, error=${hasError}`);
            return;
          }

          reader
            .read()
            .then(({ done, value }) => {
              if (done) {
                // 处理缓冲区中剩余的数据
                if (buffer.trim()) {
                  const lines = buffer.split('\n');
                  let currentEvent = '';
                  let currentData = '';
                  for (const line of lines) {
                    const trimmedLine = line.replace(/\r$/, '');
                    if (trimmedLine.startsWith('event: ')) {
                      currentEvent = trimmedLine.slice(7).trim();
                    } else if (trimmedLine.startsWith('data: ')) {
                      currentData = trimmedLine.slice(6);
                    }
                  }
                  if (currentEvent && currentData) {
                    processEvent(currentEvent, currentData);
                  }
                }

                if (!hasCompleted && !hasError) {
                  if (doneEventReceived) {
                    console.debug(`[SSE ${requestId}] Stream ended after done event, normal close`);
                  } else if (fullContent.length > 0) {
                    console.warn(`[SSE ${requestId}] Stream ended without 'done' event, but has partial content (${fullContent.length} chars), treating as complete`);
                    complete('stream_end_fallback');
                  } else {
                    console.warn(`[SSE ${requestId}] Stream ended without 'done' event and no content`);
                    // 对话已断开，使用友好错误
                    const errorInfo = parseError({ code: 5006 });
                    const err = new Error(errorInfo.message) as any;
                    err.bizCode = errorInfo.code;
                    err.friendlyMessage = errorInfo.message;
                    err.suggestion = errorInfo.suggestion;
                    err.isRetryable = errorInfo.category === 'retryable';
                    handleError(err);
                  }
                }
                return;
              }

              resetCompletionTimer();
              buffer += decoder.decode(value, { stream: true });
              const lines = buffer.split('\n');
              buffer = lines.pop() || '';

              let currentEvent = '';
              let currentDataLines: string[] = [];

              const dispatchEvent = () => {
                if (currentEvent && currentDataLines.length > 0) {
                  const dataStr = currentDataLines.join('\n');
                  processEvent(currentEvent, dataStr);
                }
                currentEvent = '';
                currentDataLines = [];
              };

              for (const line of lines) {
                if (hasCompleted || hasError) break;
                
                // 去掉行尾的 \r
                const trimmedLine = line.replace(/\r$/, '');

                if (trimmedLine === '') {
                  // 空行表示事件结束
                  dispatchEvent();
                } else if (trimmedLine.startsWith('event: ')) {
                  // 新的事件类型，如果之前有未分发的事件先分发
                  if (currentEvent || currentDataLines.length > 0) {
                    dispatchEvent();
                  }
                  currentEvent = trimmedLine.slice(7).trim();
                } else if (trimmedLine.startsWith('data: ')) {
                  currentDataLines.push(trimmedLine.slice(6));
                } else if (trimmedLine.startsWith('data')) {
                  // 处理data后面直接跟内容的情况（无空格）
                  currentDataLines.push(trimmedLine.slice(4));
                }
                // 忽略注释行（以:开头）和其他行
              }

              if (!hasCompleted && !hasError) {
                read();
              }
            })
            .catch((error) => {
              handleError(error);
            });
        };

        read();
      })
      .catch((error) => {
        handleError(error);
      });
  });
};
