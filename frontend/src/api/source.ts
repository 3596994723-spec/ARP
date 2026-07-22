import type { ProgressEvent, CompleteEvent, StageChangeEvent } from '@/types';

interface EventSourceCallbacks {
  onProgress?: (event: ProgressEvent) => void;
  onStageChange?: (event: StageChangeEvent) => void;
  onComplete?: (event: CompleteEvent) => void;
  onError?: (error: any) => void;
}

export const createEventSource = (taskId: number, callbacks: EventSourceCallbacks) => {
  const url = `/api/v1/source/tasks/${taskId}/progress`;
  const eventSource = new EventSource(url);

  let hasCompleted = false;
  let lastProgressPercent = 0;

  const triggerComplete = (data: any = {}) => {
    if (hasCompleted) return;
    hasCompleted = true;
    callbacks.onComplete?.({ progress_percent: 100, ...data });
    eventSource.close();
  };

  // 监听 progress 事件，更新进度
  eventSource.addEventListener('progress', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      if (data.progress_percent != null) {
        lastProgressPercent = data.progress_percent;
      }
      callbacks.onProgress?.(data);
    } catch (e) {
      console.error('Parse progress event error:', e);
    }
  });

  // 监听 stage_change 事件
  eventSource.addEventListener('stage_change', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      callbacks.onStageChange?.(data);
    } catch (e) {
      console.error('Parse stage_change event error:', e);
    }
  });

  // 监听 complete 事件（后端自定义事件名）
  eventSource.addEventListener('complete', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      triggerComplete(data);
    } catch (e) {
      console.error('Parse complete event error:', e);
      triggerComplete();
    }
  });

  // 兼容 done 事件名
  eventSource.addEventListener('done', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      triggerComplete(data);
    } catch (e) {
      console.error('Parse done event error:', e);
      triggerComplete();
    }
  });

  // 监听 error 事件
  eventSource.addEventListener('error', (event: MessageEvent) => {
    if (hasCompleted) return;
    try {
      let errorData = event.data;
      if (typeof event.data === 'string') {
        errorData = JSON.parse(event.data);
      }
      callbacks.onError?.(errorData);
    } catch (e) {
      callbacks.onError?.(event);
    }
    eventSource.close();
  });

  // onerror 全局错误处理
  eventSource.onerror = (e) => {
    if (hasCompleted) return;
    // 如果进度已经达到 100%，可能是正常结束，视为完成
    if (lastProgressPercent >= 100) {
      console.log('[SSE] 连接关闭，进度已达 100%，视为完成');
      triggerComplete();
      return;
    }
    console.error('EventSource error:', e);
    callbacks.onError?.(e);
    eventSource.close();
  };

  // 监听默认的 message 事件（部分后端可能不指定 event 类型）
  eventSource.onmessage = (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      // 根据数据内容判断事件类型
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
      // 非 JSON 数据忽略
    }
  };

  return {
    eventSource,
    close: () => {
      hasCompleted = true;
      eventSource.close();
    },
  };
};
