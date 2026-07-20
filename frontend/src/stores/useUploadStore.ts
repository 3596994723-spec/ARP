import { create } from 'zustand';
import type { UploadedFile, TaskStatus, ProcessStage } from '@/types';
import { mockUploadedFiles, mockProgressEvents } from '@/mock/data/taskData';

interface UploadState {
  // 当前任务
  currentTaskId: number | null;
  taskStatus: TaskStatus;
  
  // 文件列表
  files: UploadedFile[];
  
  // 进度
  currentStage: ProcessStage | null;
  stageProgress: number;
  progressMessage: string;
  showProgress: boolean;
  
  // Actions
  addFile: (file: File) => void;
  removeFile: (fileId: number) => void;
  startProcessing: () => Promise<void>;
  reset: () => void;
  setShowProgress: (show: boolean) => void;
}

let fileIdCounter = 1000;

export const useUploadStore = create<UploadState>((set, get) => ({
  currentTaskId: 123,
  taskStatus: 'completed',
  files: mockUploadedFiles,
  currentStage: null,
  stageProgress: 0,
  progressMessage: '',
  showProgress: false,
  
  addFile: (file: File) => {
    const newFile: UploadedFile = {
      file_id: ++fileIdCounter,
      task_id: get().currentTaskId || 123,
      original_filename: file.name,
      stored_filename: file.name,
      file_size: file.size,
      file_type: file.name.split('.').pop() || '',
      statement_type_hint: null,
      parse_status: 'pending',
      uploaded_at: new Date().toISOString(),
    };
    set((state) => ({
      files: [...state.files, newFile],
      taskStatus: 'uploading',
    }));
    
    // 模拟解析
    setTimeout(() => {
      set((state) => ({
        files: state.files.map((f) =>
          f.file_id === newFile.file_id
            ? { ...f, parse_status: 'parsed', parse_confidence: 95 + Math.random() * 5 }
            : f
        ),
      }));
    }, 1000);
  },
  
  removeFile: (fileId: number) => {
    set((state) => ({
      files: state.files.filter((f) => f.file_id !== fileId),
    }));
  },
  
  startProcessing: async () => {
    set({
      taskStatus: 'parsing',
      currentStage: 'parse',
      stageProgress: 0,
      showProgress: true,
      progressMessage: '正在开始处理...',
    });
    
    // 模拟进度事件
    let index = 0;
    const events = mockProgressEvents;
    
    const processNextEvent = () => {
      if (index >= events.length) {
        set({ taskStatus: 'completed', currentStage: 'complete', stageProgress: 100 });
        return;
      }
      
      const event = events[index];
      
      if ('stage' in event && event.stage !== 'complete') {
        set({
          currentStage: event.stage as ProcessStage,
          stageProgress: (event as any).progress_percent || 0,
          progressMessage: (event as any).message || '',
        });
      }
      
      if ('new_stage' in event) {
        set({ currentStage: (event as any).new_stage as ProcessStage });
      }
      
      if ('stage' in event && event.stage === 'complete') {
        set({
          taskStatus: 'completed',
          currentStage: 'complete',
          stageProgress: 100,
          progressMessage: '处理完成',
        });
      }
      
      index++;
      setTimeout(processNextEvent, 800 + Math.random() * 400);
    };
    
    setTimeout(processNextEvent, 500);
  },
  
  reset: () => {
    set({
      files: [],
      taskStatus: 'pending',
      currentStage: null,
      stageProgress: 0,
      progressMessage: '',
      showProgress: false,
    });
  },
  
  setShowProgress: (show: boolean) => {
    set({ showProgress: show });
  },
}));
