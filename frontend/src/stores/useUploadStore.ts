import { create } from 'zustand';
import type { UploadedFile, TaskStatus, ProcessStage, ParseDiagnosticReport } from '@/types';
import * as uploadApi from '@/api/upload';
import * as parseApi from '@/api/parse';
import { createEventSource } from '@/api/source';

interface UploadState {
  currentTaskId: number | null;
  currentReportId: number | null;
  taskStatus: TaskStatus;
  files: UploadedFile[];
  currentStage: ProcessStage | null;
  stageProgress: number;
  progressMessage: string;
  showProgress: boolean;
  loading: boolean;
  error: string | null;
  diagnostic: ParseDiagnosticReport | null;
  diagnosticLoading: boolean;
  initialized: boolean;
  eventSourceClose: (() => void) | null;

  initDemoTask: () => Promise<void>;
  addFile: (file: File) => Promise<void>;
  removeFile: (fileId: number) => Promise<void>;
  startProcessing: () => Promise<void>;
  fetchDiagnostic: () => Promise<void>;
  reset: () => void;
  setShowProgress: (show: boolean) => void;
}

export const useUploadStore = create<UploadState>((set, get) => ({
  currentTaskId: null,
  currentReportId: null,
  taskStatus: 'pending',
  files: [],
  currentStage: null,
  stageProgress: 0,
  progressMessage: '',
  showProgress: false,
  loading: false,
  error: null,
  diagnostic: null,
  diagnosticLoading: false,
  initialized: false,
  eventSourceClose: null,

  initDemoTask: async () => {
    if (get().initialized) return;
    set({ loading: true, error: null });
    try {
      const taskList = await uploadApi.getTaskList({ page: 1, page_size: 10 });
      const items = taskList?.items || [];
      // 优先选择 completed，其次 processing，最后 pending
      const completedTask = items.find((t: any) => t.task_status === 'completed');
      const processingTask = items.find((t: any) => t.task_status === 'processing');
      const targetTask = completedTask || processingTask || items[0];
      if (targetTask) {
        const filesResult = await uploadApi.getFiles(targetTask.task_id);
        const files = Array.isArray(filesResult) ? filesResult : (filesResult as any)?.files || [];
        set({
          currentTaskId: targetTask.task_id,
          taskStatus: targetTask.task_status,
          files,
          initialized: true,
          loading: false,
        });
      } else {
        set({
          taskStatus: 'pending',
          initialized: true,
          loading: false,
        });
      }
    } catch (error: any) {
      console.error('初始化演示任务失败:', error);
      set({
        error: error.message || '加载任务失败',
        initialized: true,
        loading: false,
      });
    }
  },

  addFile: async (file: File) => {
    const state = get();
    set({ loading: true, error: null });
    try {
      let taskId = state.currentTaskId;
      if (!taskId) {
        const newTask = await uploadApi.createTask({
          task_name: file.name,
        });
        taskId = newTask.task_id;
        set({ currentTaskId: taskId });
      }
      const uploadedFile = await uploadApi.uploadFile(taskId, file);
      set((state) => ({
        files: [...state.files, uploadedFile],
        taskStatus: 'uploading',
        loading: false,
      }));
    } catch (error: any) {
      console.error('上传文件失败:', error);
      set({
        error: error.message || '上传文件失败',
        loading: false,
      });
    }
  },

  removeFile: async (fileId: number) => {
    set({ loading: true, error: null });
    try {
      await uploadApi.deleteFile(fileId);
      set((state) => ({
        files: state.files.filter((f) => f.file_id !== fileId),
        loading: false,
      }));
    } catch (error: any) {
      console.error('删除文件失败:', error);
      set({
        error: error.message || '删除文件失败',
        loading: false,
      });
    }
  },

  startProcessing: async () => {
    const state = get();
    const taskId = state.currentTaskId;
    if (!taskId) return;

    if (state.eventSourceClose) {
      state.eventSourceClose();
    }

    set({
      taskStatus: 'parsing',
      currentStage: 'parse',
      stageProgress: 0,
      showProgress: true,
      progressMessage: '正在开始处理...',
      error: null,
    });

    try {
      await uploadApi.startProcess(taskId);

      let completed = false;

      const { close } = createEventSource(taskId, {
        onProgress: (event) => {
          if (completed) return;
          set({
            currentStage: event.stage,
            stageProgress: event.progress_percent,
            progressMessage: event.message,
          });
        },
        onStageChange: (event) => {
          if (completed) return;
          set({
            currentStage: event.new_stage,
            progressMessage: event.new_stage_name || event.message || '',
          });
        },
        onComplete: (event) => {
          if (completed) return;
          completed = true;
          set({
            taskStatus: 'completed',
            currentStage: 'verify',
            stageProgress: 100,
            progressMessage: '处理完成',
            showProgress: true,
            currentReportId: (event as any).report_id || null,
          });
        },
        onError: (error) => {
          if (completed) return;
          console.error('SSE error:', error);
          set({
            taskStatus: 'error',
            error: '处理过程中发生错误',
          });
          // 尝试获取诊断报告
          get().fetchDiagnostic();
        },
      });

      set({ eventSourceClose: close });
    } catch (error: any) {
      console.error('启动处理失败:', error);
      set({
        taskStatus: 'error',
        error: error.message || '启动处理失败',
        showProgress: false,
      });
    }
  },

  fetchDiagnostic: async () => {
    const state = get();
    const taskId = state.currentTaskId;
    if (!taskId) return;

    set({ diagnosticLoading: true });
    try {
      const result = await parseApi.getParseDiagnostic(taskId);
      set({ diagnostic: result as ParseDiagnosticReport });
    } catch (err: any) {
      console.error('获取诊断报告失败:', err);
    } finally {
      set({ diagnosticLoading: false });
    }
  },

  reset: () => {
    if (get().eventSourceClose) {
      get().eventSourceClose!();
    }
    set({
      currentTaskId: null,
      currentReportId: null,
      files: [],
      taskStatus: 'pending',
      currentStage: null,
      stageProgress: 0,
      progressMessage: '',
      showProgress: false,
      error: null,
      diagnostic: null,
      diagnosticLoading: false,
      eventSourceClose: null,
    });
  },

  setShowProgress: (show: boolean) => {
    set({ showProgress: show });
  },
}));
