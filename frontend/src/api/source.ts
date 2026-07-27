import type { ProgressEvent, CompleteEvent, StageChangeEvent } from '@/types';

interface EventSourceCallbacks {
  onProgress?: (event: ProgressEvent) => void;
  onStageChange?: (event: StageChangeEvent) => void;
  onComplete?: (event: CompleteEvent) => void;
  onError?: (error: any) => void;
}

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

export const createEventSource = (taskId: number, callbacks: EventSourceCallbacks) => {
  const url = `/api/v1/source/tasks/${taskId}/progress`;
  const token = getAuthToken();

  let hasCompleted = false;
  let lastProgressPercent = 0;
  let abortController: AbortController | null = null;

  const triggerComplete = (data: any = {}) => {
    if (hasCompleted) return;
    hasCompleted = true;
    callbacks.onComplete?.({ progress_percent: 100, ...data });
  };

  const processEvent = (eventType: string, dataStr: string) => {
    if (hasCompleted) return;

    try {
      const data = JSON.parse(dataStr);

      if (eventType === 'progress' || eventType === 'message') {
        if (data.progress_percent != null) {
          lastProgressPercent = data.progress_percent;
        }
        callbacks.onProgress?.(data);
      } else if (eventType === 'stage_change') {
        callbacks.onStageChange?.(data);
      } else if (eventType === 'complete' || eventType === 'done') {
        triggerComplete(data);
      } else if (eventType === 'error') {
        callbacks.onError?.(data);
        hasCompleted = true;
      }

      // 兼容 data 中自带 event 字段的情况
      if (data.event === 'complete' || data.event === 'done' || data.status === 'completed' || data.progress_percent === 100) {
        triggerComplete(data);
      } else if (data.event === 'progress' || data.progress_percent != null) {
        if (data.progress_percent != null) {
          lastProgressPercent = data.progress_percent;
        }
        callbacks.onProgress?.(data);
      } else if (data.event === 'stage_change' || data.new_stage) {
        callbacks.onStageChange?.(data);
      }
    } catch (e) {
      console.warn('Parse SSE event error:', e, dataStr);
    }
  };

  // 使用 fetch + ReadableStream 实现 SSE，支持自定义请求头
  const startFetch = async () => {
    abortController = new AbortController();

    try {
      const headers: Record<string, string> = {
        'Accept': 'text/event-stream',
      };
      if (token) {
        headers['Authorization'] = token;
      }

      const response = await fetch(url, {
        method: 'GET',
        headers,
        signal: abortController.signal,
      });

      if (!response.ok) {
        // 尝试解析错误信息
        try {
          const errorData = await response.json();
          callbacks.onError?.(errorData);
        } catch {
          callbacks.onError?.(new Error(`HTTP ${response.status}: ${response.statusText}`));
        }
        hasCompleted = true;
        return;
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        callbacks.onError?.(new Error('无法获取响应流'));
        hasCompleted = true;
        return;
      }

      let buffer = '';

      const read = async (): Promise<void> => {
        if (hasCompleted) return;

        try {
          const { done, value } = await reader.read();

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

            if (!hasCompleted) {
              if (lastProgressPercent >= 100) {
                console.log('[SSE] 连接关闭，进度已达 100%，视为完成');
                triggerComplete();
              } else {
                console.warn('[SSE] Stream ended without complete event');
              }
            }
            return;
          }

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
            if (hasCompleted) break;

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

          if (!hasCompleted) {
            await read();
          }
        } catch (error: any) {
          if (error.name === 'AbortError') {
            // 主动取消，不视为错误
            return;
          }
          if (hasCompleted) return;
          console.error('SSE fetch error:', error);
          callbacks.onError?.(error);
          hasCompleted = true;
        }
      };

      await read();
    } catch (error: any) {
      if (error.name === 'AbortError') {
        return;
      }
      if (hasCompleted) return;
      console.error('SSE connection error:', error);
      callbacks.onError?.(error);
      hasCompleted = true;
    }
  };

  // 启动连接
  startFetch();

  return {
    // 模拟 eventSource 对象，保持接口兼容
    eventSource: {
      close: () => {
        if (abortController) {
          abortController.abort();
        }
        hasCompleted = true;
      },
    } as any as EventSource,
    close: () => {
      if (abortController) {
        abortController.abort();
      }
      hasCompleted = true;
    },
  };
};
