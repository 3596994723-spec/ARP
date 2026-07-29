import { create } from 'zustand';
import type { UploadedFile, TaskStatus, ProcessStage, ParseDiagnosticReport } from '@/types';
import * as uploadApi from '@/api/upload';
import * as parseApi from '@/api/parse';
import { createEventSource } from '@/api/source';

interface ProgressLog {
  text: string;
  timestamp: string;
}

interface UploadState {
  currentTaskId: number | null;
  currentReportId: number | null;
  taskStatus: TaskStatus;
  files: UploadedFile[];
  currentStage: ProcessStage | null;
  stageProgress: number;
  progressMessage: string;
  progressLogs: ProgressLog[];
  showProgress: boolean;
  loading: boolean;
  error: string | null;
  diagnostic: ParseDiagnosticReport | null;
  diagnosticLoading: boolean;
  initialized: boolean;
  eventSourceClose: (() => void) | null;
  estimatedTimeRemaining: number | null;

  initDemoTask: () => Promise<void>;
  addFile: (file: File) => Promise<void>;
  removeFile: (fileId: number) => Promise<void>;
  startProcessing: () => Promise<void>;
  fetchDiagnostic: () => Promise<void>;
  reset: () => void;
  clearFiles: () => void;
  setShowProgress: (show: boolean) => void;
  addProgressLog: (text: string) => void;
}

export const useUploadStore = create<UploadState>((set, get) => ({
  currentTaskId: null,
  currentReportId: null,
  taskStatus: 'pending',
  files: [],
  currentStage: null,
  stageProgress: 0,
  progressMessage: '',
  progressLogs: [],
  showProgress: false,
  loading: false,
  error: null,
  diagnostic: null,
  diagnosticLoading: false,
  initialized: false,
  eventSourceClose: null,
  estimatedTimeRemaining: null,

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
      // 每次上传新文件都创建新任务，避免复用旧任务导致数据被覆盖
      const newTask = await uploadApi.createTask({
        task_name: file.name,
      });
      const taskId = newTask.task_id;
      set({ currentTaskId: taskId });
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

  addProgressLog: (text: string) => {
    const state = get();
    // 去除连续重复
    if (state.progressLogs.length > 0 && state.progressLogs[state.progressLogs.length - 1].text === text) {
      return;
    }
    const timestamp = new Date().toLocaleTimeString();
    set({
      progressLogs: [...state.progressLogs.slice(-49), { text, timestamp }],
    });
  },

  startProcessing: async () => {
    const state = get();
    const taskId = state.currentTaskId;
    if (!taskId) return;

    if (state.eventSourceClose) {
      state.eventSourceClose();
    }

    const startTime = Date.now();

    set({
      taskStatus: 'parsing',
      currentStage: 'parse',
      stageProgress: 0,
      showProgress: true,
      progressMessage: '正在启动分析引擎...',
      progressLogs: [],
      error: null,
      estimatedTimeRemaining: null,
    });

    // 记录初始日志
    get().addProgressLog('正在启动分析引擎...');

    try {
      await uploadApi.startProcess(taskId);

      let completed = false;

      const { close } = createEventSource(taskId, {
        onProgress: (event) => {
          if (completed) return;
          const stageMap: Record<string, string> = {
            'parsing': 'parse', 'calculating': 'metrics',
            'articulation': 'verify', 'report': 'generate', 'saving': 'generate',
          };
          const progress = event.progress_percent || 0;
          // 计算预计剩余时间
          let estimated: number | null = null;
          if (progress > 5) {
            const elapsed = (Date.now() - startTime) / 1000;
            const totalEstimated = elapsed / (progress / 100);
            estimated = Math.max(0, Math.round(totalEstimated - elapsed));
          }
          set({
            currentStage: (stageMap[event.stage] || event.stage) as ProcessStage,
            stageProgress: progress,
            progressMessage: event.message,
            estimatedTimeRemaining: estimated,
          });
          if (event.message) {
            get().addProgressLog(event.message);
          }
        },
        onStageChange: (event) => {
          if (completed) return;
          const stageMap: Record<string, string> = {
            'parsing': 'parse', 'calculating': 'metrics',
            'articulation': 'verify', 'report': 'generate', 'saving': 'generate',
          };
          const message = event.new_stage_name || event.message || '';
          set({
            currentStage: (stageMap[event.new_stage] || event.new_stage) as ProcessStage,
            progressMessage: message,
          });
          if (message) {
            get().addProgressLog(message);
          }
        },
        onComplete: (event) => {
          if (completed) return;
          completed = true;
          set({
            taskStatus: 'completed',
            currentStage: 'generate',
            stageProgress: 100,
            progressMessage: '处理完成',
            showProgress: true,
            currentReportId: (event as any).report_id || null,
            estimatedTimeRemaining: 0,
          });
          get().addProgressLog('分析完成，报告已生成');
          // 通知其他视图刷新数据
          window.dispatchEvent(new CustomEvent('analysis-complete', {
            detail: { taskId: get().currentTaskId, reportId: (event as any).report_id }
          }));
        },
        onError: (error) => {
          if (completed) return;
          console.error('SSE error:', error);
          // 从 SSE 事件中提取实际的错误消息和诊断数据
          const errorMessage = error.message || '处理过程中发生错误';
          const diagnostic = error.diagnostic || null;
          set({
            taskStatus: 'error',
            error: errorMessage,
            diagnostic: diagnostic,
            estimatedTimeRemaining: null,
          });
          get().addProgressLog('处理失败：' + errorMessage);
          // 如果 SSE 事件中没有诊断数据，再尝试通过 API 获取
          if (!diagnostic) {
            get().fetchDiagnostic();
          }
        },
      });

      set({ eventSourceClose: close });
    } catch (error: any) {
      console.error('启动处理失败:', error);
      set({
        taskStatus: 'error',
        error: error.message || '启动处理失败',
        showProgress: false,
        estimatedTimeRemaining: null,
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

  clearFiles: () => {
    set({ files: [] });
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
      progressLogs: [],
      showProgress: false,
      error: null,
      diagnostic: null,
      diagnosticLoading: false,
      eventSourceClose: null,
      estimatedTimeRemaining: null,
    });
  },

  setShowProgress: (show: boolean) => {
    set({ showProgress: show });
  },
}));
