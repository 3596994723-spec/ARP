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

  eventSource.addEventListener('progress', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      callbacks.onProgress?.(data);
    } catch (e) {
      console.error('Parse progress event error:', e);
    }
  });

  eventSource.addEventListener('stage_change', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      callbacks.onStageChange?.(data);
    } catch (e) {
      console.error('Parse stage_change event error:', e);
    }
  });

  eventSource.addEventListener('complete', (event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);
      callbacks.onComplete?.(data);
      eventSource.close();
    } catch (e) {
      console.error('Parse complete event error:', e);
    }
  });

  eventSource.addEventListener('error', (event: MessageEvent) => {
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

  eventSource.onerror = (e) => {
    console.error('EventSource error:', e);
    callbacks.onError?.(e);
    eventSource.close();
  };

  return {
    eventSource,
    close: () => {
      eventSource.close();
    },
  };
};
