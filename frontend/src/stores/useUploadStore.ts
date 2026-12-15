import { create } from 'zustand';
import type { UploadedFile, TaskStatus, ProcessStage, ParseDiagnosticReport, PendingConfirmation } from '@/types';
import * as uploadApi from '@/api/upload';
import * as parseApi from '@/api/parse';
import * as reportApi from '@/api/report';
import { createEventSource } from '@/api/source';
import { useUIStore } from '@/stores/useUIStore';
import { useReportStore } from '@/stores/useReportStore';

interface ProgressLog {
  text: string;
  timestamp: string;
}

/**
 * 按当前文件列表过滤待确认冲突：
 * 只在 source_statements 中仍有至少 2 个文件存在时保留；
 * 源文件全部（或仅剩 1 个）被删除的冲突视为已消失。
 */
function filterActiveConfirmations(
  pending: PendingConfirmation[] | undefined,
  files: UploadedFile[]
): PendingConfirmation[] {
  if (!pending?.length) return [];
  const fileIds = new Set(files.map((f) => f.file_id));
  return pending.filter((item) => {
    const sources = item.source_statements || [];
    // 无来源信息时无法判断，保持原样
    if (sources.length === 0) return true;
    const aliveCount = sources.filter((s) => fileIds.has(s.file_id)).length;
    return sources.length === 1 ? aliveCount === 1 : aliveCount >= 2;
  });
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
  /** 是否存在解析失败的文件 */
  hasFileErrors: boolean;
  /** 待确认冲突（存在时暂停生成报告） */
  pendingConfirmations: PendingConfirmation[];

  initDemoTask: () => Promise<void>;
  addFile: (file: File) => Promise<void>;
  addFiles: (files: File[]) => Promise<void>;
  removeFile: (fileId: number) => Promise<void>;
  startProcessing: () => Promise<void>;
  refreshTaskState: () => Promise<void>;
  generateReport: () => Promise<void>;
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
  hasFileErrors: false,
  pendingConfirmations: [],

  initDemoTask: async () => {
    if (get().initialized) return;
    set({ loading: true, error: null });
    try {
      const taskList = await uploadApi.getTaskList({ page: 1, page_size: 10 });
      // 兼容后端返回数组和对象两种格式
      const items = Array.isArray(taskList) ? taskList : (taskList?.items || []);
      // 优先选择 completed，其次 processing，最后 pending
      const completedTask = items.find((t: any) => t.task_status === 'completed');
      const processingTask = items.find((t: any) => t.task_status === 'processing');
      const targetTask = completedTask || processingTask || items[0];
      if (targetTask) {
        const [detail, filesResult] = await Promise.all([
          uploadApi.getTaskDetail(targetTask.task_id).catch(() => null),
          uploadApi.getFiles(targetTask.task_id),
        ]);
        const files: UploadedFile[] = Array.isArray(filesResult)
          ? filesResult
          : (filesResult as any)?.files || [];
        set({
          currentTaskId: targetTask.task_id,
          taskStatus: targetTask.task_status,
          files,
          hasFileErrors: detail?.has_file_errors ?? files.some((f) => f.parse_status === 'failed'),
          pendingConfirmations: filterActiveConfirmations(detail?.pending_confirmations, files),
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
    await get().addFiles([file]);
  },

  addFiles: async (selectedFiles: File[]) => {
    if (!selectedFiles.length) return;
    const state = get();
    set({ loading: true, error: null });

    // 一次批次只创建一个任务（先 await），避免并发创建触发 task_no 唯一约束
    const canReuseTask =
      !!state.currentTaskId &&
      !['parsing', 'analyzing', 'generating', 'completed'].includes(state.taskStatus);
    let taskId = state.currentTaskId;
    if (!canReuseTask) {
      try {
        const newTask = await uploadApi.createTask({ task_name: selectedFiles[0].name });
        taskId = newTask.task_id;
        // currentTaskId 只在建任务时设置一次
        set({
          currentTaskId: taskId,
          files: [],
          hasFileErrors: false,
          pendingConfirmations: [],
        });
      } catch (error: any) {
        console.error('创建任务失败:', error);
        set({
          error: error?.message || '创建任务失败，请重试',
          loading: false,
        });
        return;
      }
    }

    // 串行上传同一批次的全部文件，单个失败不静默丢弃
    const failedNames: string[] = [];
    for (const file of selectedFiles) {
      try {
        const uploadedFile = await uploadApi.uploadFile(taskId as number, file);
        set((prev) => ({
          files: [...prev.files, uploadedFile],
          taskStatus: 'uploading',
        }));
      } catch (error: any) {
        console.error(`上传文件失败: ${file.name}`, error);
        failedNames.push(file.name);
      }
    }

    set({
      loading: false,
      error: failedNames.length
        ? `${failedNames.length} 个文件上传失败：${failedNames.join('、')}，请重新上传`
        : null,
    });
  },

  removeFile: async (fileId: number) => {
    set({ loading: true, error: null });
    try {
      await uploadApi.deleteFile(fileId);
      set((state) => ({
        files: state.files.filter((f) => f.file_id !== fileId),
        loading: false,
      }));
      // 删除文件后刷新任务状态（待确认冲突/文件失败标记可能已变化）
      await get().refreshTaskState();
    } catch (error: any) {
      console.error('删除文件失败:', error);
      set({
        error: error.message || '删除文件失败',
        loading: false,
      });
    }
  },

  refreshTaskState: async () => {
    const taskId = get().currentTaskId;
    if (!taskId) return;
    try {
      const [detail, filesResult] = await Promise.all([
        uploadApi.getTaskDetail(taskId),
        uploadApi.getFiles(taskId),
      ]);
      const files: UploadedFile[] = Array.isArray(filesResult)
        ? filesResult
        : (filesResult as any)?.files || [];
      set({
        files,
        taskStatus: detail?.task_status ?? get().taskStatus,
        hasFileErrors: detail?.has_file_errors ?? files.some((f) => f.parse_status === 'failed'),
        pendingConfirmations: filterActiveConfirmations(detail?.pending_confirmations, files),
      });
    } catch (error: any) {
      console.error('刷新任务状态失败:', error);
    }
  },

  generateReport: async () => {
    const taskId = get().currentTaskId;
    if (!taskId) return;
    try {
      const result = await reportApi.generateReport(taskId);
      set({
        currentReportId: result.report_id ?? get().currentReportId,
        taskStatus: 'completed',
        progressMessage: result.message || '报告已生成',
      });
      get().addProgressLog(result.message || '报告已生成');
      window.dispatchEvent(new CustomEvent('analysis-complete', {
        detail: { taskId, reportId: result.report_id }
      }));
    } catch (error: any) {
      // 待确认冲突：后端返回 409 + 业务码 4005
      const isPendingConflict = error?.bizCode === 4005 || error?.response?.status === 409;
      if (isPendingConflict) {
        useUIStore.getState().showToast('请先处理待确认冲突', 'warning');
        set({
          taskStatus: 'pending',
          progressMessage: '存在待确认冲突，报告生成已暂停',
        });
        get().addProgressLog('报告生成已暂停：请先处理待确认冲突');
        // 刷新任务与报告状态，避免继续展示"报告已生成"
        await get().refreshTaskState();
        void useReportStore.getState().fetchReportList();
        window.dispatchEvent(new CustomEvent('report-states-changed', { detail: { taskId } }));
        return;
      }
      console.error('生成报告失败:', error);
      set({ error: error?.message || '报告生成失败' });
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

    // 存在待确认冲突时暂停生成，引导用户先处理冲突
    if (state.pendingConfirmations.length > 0) {
      useUIStore.getState().showToast('请先处理待确认冲突', 'warning');
      set({
        showProgress: true,
        progressMessage: '存在待确认冲突，报告生成已暂停',
        taskStatus: 'pending',
      });
      return;
    }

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

    // 通知其他视图：分析已开始，请刷新列表以显示"生成中"状态
    window.dispatchEvent(new CustomEvent('analysis-started', {
      detail: { taskId }
    }));

    try {
      await uploadApi.startProcess(taskId);

      let completed = false;

      // 各阶段预估耗时（秒）- 基于实际经验值，报告生成阶段占主要时间
      const STAGE_ESTIMATED_SECONDS: Record<string, number> = {
        'parsing': 20,       // 报表解析约 15-30 秒
        'calculating': 15,   // 指标计算约 10-20 秒
        'articulation': 15,  // 勾稽校验约 10-20 秒
        'report': 120,       // 报告生成约 60-180 秒（LLM 调用，实际可能需要 2-4 分钟）
        'saving': 10,        // 保存数据约 5-15 秒
      };

      // 记录每个阶段的实际开始时间，用于动态调整估算
      const stageStartTimes: Record<string, number> = {};
      let currentStageKey = 'parsing';
      let lastStageDuration = 0; // 上一个已完成阶段的实际耗时

      // 计算剩余时间：基于已完成阶段的实际耗时 + 剩余阶段的预估耗时
      // 采用保守估算策略：宁可多估，也不要出现"剩余3秒"但实际还有很久的情况
      const calculateRemaining = (stage: string, progress: number): number | null => {
        const stageOrder = ['parsing', 'calculating', 'articulation', 'report', 'saving'];
        const currentIdx = stageOrder.indexOf(stage);
        if (currentIdx === -1) return null;

        let remaining = 0;
        const now = Date.now();

        // 当前阶段剩余时间
        const stageStartTime = stageStartTimes[stage] || now;
        const stageElapsed = (now - stageStartTime) / 1000;
        const stageEstimate = STAGE_ESTIMATED_SECONDS[stage] || 10;

        if (progress > 10 && progress < 100) {
          // 基于当前阶段进度的动态估算，但乘以 1.3 安全系数避免低估
          const stageTotalEstimate = (stageElapsed / (progress / 100)) * 1.3;
          remaining += Math.max(0, stageTotalEstimate - stageElapsed);
        } else if (progress <= 10) {
          // 刚开始，直接使用预估时间的 1.2 倍
          remaining += Math.max(0, stageEstimate * 1.2 - stageElapsed);
        }

        // 后续阶段的预估时间，全部乘以 1.2 安全系数
        for (let i = currentIdx + 1; i < stageOrder.length; i++) {
          const nextStage = stageOrder[i];
          remaining += (STAGE_ESTIMATED_SECONDS[nextStage] || 5) * 1.2;
        }

        // 最少显示 10 秒，避免秒数跳动太频繁
        return Math.max(10, Math.round(remaining));
      };

      const { close } = createEventSource(taskId, {
        onProgress: (event) => {
          if (completed) return;
          const stageMap: Record<string, string> = {
            'parsing': 'parse', 'calculating': 'metrics',
            'articulation': 'verify', 'report': 'generate', 'saving': 'generate',
          };
          const progress = event.progress_percent || 0;
          const stage = event.stage || currentStageKey;

          // 记录阶段开始时间
          if (!stageStartTimes[stage]) {
            // 如果上一个阶段有记录，计算实际耗时并微调后续估算
            if (currentStageKey && currentStageKey !== stage) {
              const prevStartTime = stageStartTimes[currentStageKey];
              if (prevStartTime) {
                lastStageDuration = (Date.now() - prevStartTime) / 1000;
              }
            }
            stageStartTimes[stage] = Date.now();
            currentStageKey = stage;
          }

          // 计算预计剩余时间（基于阶段而非整体进度百分比）
          const estimated = calculateRemaining(stage, progress);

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
          const newStage = event.new_stage || 'parsing';
          const message = event.new_stage_name || event.message || '';

          // 记录新阶段开始时间
          if (!stageStartTimes[newStage]) {
            if (currentStageKey && currentStageKey !== newStage) {
              const prevStartTime = stageStartTimes[currentStageKey];
              if (prevStartTime) {
                lastStageDuration = (Date.now() - prevStartTime) / 1000;
              }
            }
            stageStartTimes[newStage] = Date.now();
            currentStageKey = newStage;
          }

          set({
            currentStage: (stageMap[newStage] || newStage) as ProcessStage,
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
            progressMessage: '处理完成，正在确认报告状态',
            showProgress: true,
            estimatedTimeRemaining: 0,
          });
          get().addProgressLog('分析完成');
          // 先刷新任务状态（含待确认冲突），再决定是否可以生成报告
          void (async () => {
            await get().refreshTaskState();
            if (get().pendingConfirmations.length > 0) {
              set({
                taskStatus: 'pending',
                progressMessage: '存在待确认冲突，报告生成已暂停',
              });
              get().addProgressLog('存在待确认冲突，报告生成已暂停');
              useUIStore.getState().showToast('检测到待确认冲突，请先处理后再生成报告', 'warning');
              window.dispatchEvent(new CustomEvent('report-states-changed', {
                detail: { taskId: get().currentTaskId }
              }));
              return;
            }
            await get().generateReport();
          })();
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
      initialized: false,
      eventSourceClose: null,
      estimatedTimeRemaining: null,
      hasFileErrors: false,
      pendingConfirmations: [],
    });
  },

  setShowProgress: (show: boolean) => {
    set({ showProgress: show });
  },
}));
