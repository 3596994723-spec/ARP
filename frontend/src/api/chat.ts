import { get, post } from './index';
import type { Conversation, ChatMessage } from '@/types';

export interface ToolCallInfo {
  name: string;
  status: 'pending' | 'running' | 'success' | 'failed';
  params?: Record<string, any>;
  result?: string;
  error?: string;
}

interface SendMessageCallbacks {
  onMessage?: (content: string, isDone?: boolean) => void;
  onToolStart?: (toolName: string) => void;
  onToolEnd?: (toolName: string, result?: string) => void;
  onToolError?: (toolName: string, error?: string) => void;
  onComplete?: (fullContent: string, toolCalls?: ToolCallInfo[]) => void;
  onError?: (error: any) => void;
}

export const getConversations = () => {
  return get<Conversation[]>('/chat/conversations');
};

export const createConversation = (data: { title?: string; task_id?: number }) => {
  return post<Conversation>('/chat/conversations', data);
};

export const getMessages = (conversationId: number) => {
  return get<ChatMessage[]>(`/chat/conversations/${conversationId}/messages`);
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
  callbacks: SendMessageCallbacks
) => {
  return new Promise<ChatMessage>((resolve, reject) => {
    const requestId = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const COMPLETION_TIMEOUT = 120000;
    const url = `/api/v1/chat/conversations/${conversationId}/messages`;
    const token = getAuthToken();

    console.debug(`[SSE ${requestId}] Starting request, conversation: ${conversationId}`);

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    if (token) {
      headers['Authorization'] = token;
    }

    let hasCompleted = false;
    let hasError = false;
    let fullContent = '';
    let toolCalls: ToolCallInfo[] = [];
    let completionTimer: number | null = null;
    let doneEventReceived = false;

    const resetCompletionTimer = () => {
      if (completionTimer) {
        clearTimeout(completionTimer);
      }
      completionTimer = window.setTimeout(() => {
        if (!hasCompleted && !hasError) {
          console.warn(`[SSE ${requestId}] Completion timeout after ${COMPLETION_TIMEOUT}ms`);
          handleError(new Error('响应超时，请稍后重试'));
        }
      }, COMPLETION_TIMEOUT);
    };

    const complete = () => {
      if (hasCompleted || hasError) {
        console.debug(`[SSE ${requestId}] complete() called but already completed/error, skipping`);
        return;
      }

      doneEventReceived = true;
      hasCompleted = true;
      console.debug(`[SSE ${requestId}] Completing successfully, content length: ${fullContent.length}, tool calls: ${toolCalls.length}`);

      if (completionTimer) {
        clearTimeout(completionTimer);
        completionTimer = null;
      }

      callbacks.onComplete?.(fullContent, toolCalls);
      const msg: ChatMessage = {
        id: Date.now(),
        role: 'assistant',
        content: fullContent,
        timestamp: new Date().toISOString(),
        tool_calls: toolCalls,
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
      body: JSON.stringify({ content }),
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`请求失败: ${response.status}`);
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
              const contentPiece = data.content || '';
              fullContent += contentPiece;
              callbacks.onMessage?.(fullContent, false);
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
              if (data.tool_calls) {
                toolCalls = data.tool_calls;
              }
              complete();
            } else if (eventType === 'error') {
              handleError(new Error(data.message || '未知错误'));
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
                if (!hasCompleted && !hasError) {
                  if (doneEventReceived) {
                    console.debug(`[SSE ${requestId}] Stream ended after done event, normal close`);
                  } else if (fullContent.length > 0) {
                    console.warn(`[SSE ${requestId}] Stream ended without 'done' event, but has partial content (${fullContent.length} chars), treating as complete`);
                    complete();
                  } else {
                    console.warn(`[SSE ${requestId}] Stream ended without 'done' event and no content`);
                    handleError(new Error('连接已断开，请重试'));
                  }
                }
                return;
              }

              resetCompletionTimer();
              buffer += decoder.decode(value, { stream: true });
              const lines = buffer.split('\n');
              buffer = lines.pop() || '';

              let currentEvent = '';
              let currentData = '';

              for (const line of lines) {
                if (hasCompleted || hasError) break;

                if (line.startsWith('event: ')) {
                  currentEvent = line.slice(7).trim();
                } else if (line.startsWith('data: ')) {
                  currentData = line.slice(6).trim();
                  if (currentEvent) {
                    processEvent(currentEvent, currentData);
                    currentEvent = '';
                    currentData = '';
                  }
                } else if (line === '') {
                  if (currentEvent && currentData) {
                    processEvent(currentEvent, currentData);
                  }
                  currentEvent = '';
                  currentData = '';
                }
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
