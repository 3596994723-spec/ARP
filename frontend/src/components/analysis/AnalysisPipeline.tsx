import { useState, useEffect, useCallback } from 'react';
import {
  Workflow,
  Play,
  Pause,
  RefreshCw,
  CheckCircle2,
  Clock,
  Zap,
  Layers,
  GitBranch,
  ChevronRight,
  Settings,
  Gauge,
  Activity,
} from 'lucide-react';
import clsx from 'clsx';

export interface PipelineStage {
  id: string;
  name: string;
  description: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped';
  progress: number;
  duration?: number;
  parallel?: boolean;
  subtasks?: PipelineSubtask[];
}

export interface PipelineSubtask {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  workerId?: string;
}

interface AnalysisPipelineProps {
  stages?: PipelineStage[];
  isRunning?: boolean;
  totalDuration?: number;
  parallelWorkers?: number;
  onStart?: () => void;
  onPause?: () => void;
  onReset?: () => void;
}

const defaultStages: PipelineStage[] = [
  {
    id: 'parse',
    name: '报表解析',
    description: '解析财务报表数据，提取关键指标',
    status: 'completed',
    progress: 100,
    duration: 2.5,
    parallel: false,
  },
  {
    id: 'validation',
    name: '数据校验',
    description: '校验数据完整性和一致性',
    status: 'completed',
    progress: 100,
    duration: 1.8,
    parallel: true,
    subtasks: [
      { id: 'v1', name: '资产负债表校验', status: 'completed', progress: 100, workerId: 'worker-1' },
      { id: 'v2', name: '利润表校验', status: 'completed', progress: 100, workerId: 'worker-2' },
      { id: 'v3', name: '现金流量表校验', status: 'completed', progress: 100, workerId: 'worker-3' },
    ],
  },
  {
    id: 'analysis',
    name: '指标分析',
    description: '并行计算各项财务指标',
    status: 'running',
    progress: 65,
    parallel: true,
    subtasks: [
      { id: 'a1', name: '盈利能力分析', status: 'running', progress: 80, workerId: 'worker-1' },
      { id: 'a2', name: '偿债能力分析', status: 'completed', progress: 100, workerId: 'worker-2' },
      { id: 'a3', name: '营运能力分析', status: 'running', progress: 45, workerId: 'worker-3' },
      { id: 'a4', name: '成长能力分析', status: 'pending', progress: 0, workerId: 'worker-4' },
    ],
  },
  {
    id: 'conflict',
    name: '冲突检测',
    description: '检测报表间的数据冲突',
    status: 'pending',
    progress: 0,
    parallel: true,
  },
  {
    id: 'report',
    name: '报告生成',
    description: '生成最终审计报告',
    status: 'pending',
    progress: 0,
    parallel: false,
  },
];

function AnalysisPipeline({
  stages: customStages,
  isRunning: externalRunning,
  totalDuration,
  parallelWorkers = 4,
  onStart,
  onPause,
  onReset,
}: AnalysisPipelineProps) {
  const [stages, setStages] = useState<PipelineStage[]>(customStages || defaultStages);
  const [isRunning, setIsRunning] = useState(externalRunning ?? false);
  const [expandedStageId, setExpandedStageId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'list' | 'flow'>('list');

  const overallProgress = useCallback(() => {
    const total = stages.length;
    const completed = stages.filter(s => s.status === 'completed').length;
    const running = stages.find(s => s.status === 'running');
    if (running) {
      return Math.round((completed + running.progress / 100) / total * 100);
    }
    return Math.round(completed / total * 100);
  }, [stages]);

  const completedStages = stages.filter(s => s.status === 'completed').length;
  const totalStages = stages.length;

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'text-emerald-500';
      case 'running': return 'text-blue-500';
      case 'failed': return 'text-red-500';
      case 'skipped': return 'text-slate-400';
      default: return 'text-slate-300';
    }
  };

  const getStatusBg = (status: string) => {
    switch (status) {
      case 'completed': return 'bg-emerald-500';
      case 'running': return 'bg-blue-500';
      case 'failed': return 'bg-red-500';
      case 'skipped': return 'bg-slate-300';
      default: return 'bg-slate-200';
    }
  };

  const StatusIcon = ({ status }: { status: string }) => {
    switch (status) {
      case 'completed':
        return <CheckCircle2 className={clsx('w-5 h-5', getStatusColor(status))} />;
      case 'running':
        return <RefreshCw className={clsx('w-5 h-5 animate-spin', getStatusColor(status))} />;
      case 'failed':
        return <div className={clsx('w-5 h-5 rounded-full flex items-center justify-center text-white text-xs font-bold bg-red-500')}>!</div>;
      case 'skipped':
        return <div className={clsx('w-5 h-5 rounded-full border-2 border-slate-300')} />;
      default:
        return <div className={clsx('w-5 h-5 rounded-full border-2 border-slate-200')} />;
    }
  };

  const toggleStage = (stageId: string) => {
    setExpandedStageId(expandedStageId === stageId ? null : stageId);
  };

  const handleToggleRun = () => {
    if (isRunning) {
      setIsRunning(false);
      onPause?.();
    } else {
      setIsRunning(true);
      onStart?.();
    }
  };

  const handleReset = () => {
    setIsRunning(false);
    setStages(stages.map(s => ({
      ...s,
      status: 'pending' as const,
      progress: 0,
      subtasks: s.subtasks?.map(st => ({ ...st, status: 'pending' as const, progress: 0 })),
    })));
    onReset?.();
  };

  const estimatedTimeRemaining = () => {
    const remaining = stages.filter(s => s.status !== 'completed').length;
    const avgDuration = 2.5;
    return Math.round(remaining * avgDuration * (1 - overallProgress() / 100));
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      {/* 头部 */}
      <div className="px-5 py-4 border-b border-slate-100">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center">
              <Workflow className="w-5 h-5 text-white" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-800">分析流水线</h3>
              <p className="text-xs text-slate-500">并行处理 · 加速分析</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex items-center bg-slate-100 rounded-lg p-0.5">
              <button
                onClick={() => setViewMode('list')}
                className={clsx(
                  'px-2 py-1 text-xs rounded-md transition-colors',
                  viewMode === 'list'
                    ? 'bg-white text-slate-700 shadow-sm'
                    : 'text-slate-500 hover:text-slate-700'
                )}
              >
                列表
              </button>
              <button
                onClick={() => setViewMode('flow')}
                className={clsx(
                  'px-2 py-1 text-xs rounded-md transition-colors',
                  viewMode === 'flow'
                    ? 'bg-white text-slate-700 shadow-sm'
                    : 'text-slate-500 hover:text-slate-700'
                )}
              >
                <span className="flex items-center gap-1">
                  <GitBranch className="w-3 h-3" />
                  流程
                </span>
              </button>
            </div>
            <button className="p-1.5 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors">
              <Settings className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* 统计卡片 */}
        <div className="grid grid-cols-4 gap-3 mb-4">
          <div className="bg-slate-50 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              <span className="text-xs text-slate-500">已完成</span>
            </div>
            <div className="text-lg font-semibold text-slate-800">
              {completedStages}<span className="text-sm font-normal text-slate-400">/{totalStages}</span>
            </div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Zap className="w-4 h-4 text-blue-500" />
              <span className="text-xs text-slate-500">并行 worker</span>
            </div>
            <div className="text-lg font-semibold text-slate-800">
              {parallelWorkers}<span className="text-sm font-normal text-slate-400"> 个</span>
            </div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Gauge className="w-4 h-4 text-purple-500" />
              <span className="text-xs text-slate-500">整体进度</span>
            </div>
            <div className="text-lg font-semibold text-slate-800">{overallProgress()}%</div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1">
              <Clock className="w-4 h-4 text-amber-500" />
              <span className="text-xs text-slate-500">预计剩余</span>
            </div>
            <div className="text-lg font-semibold text-slate-800">
              {estimatedTimeRemaining()}s
            </div>
          </div>
        </div>

        {/* 整体进度条 */}
        <div className="mb-4">
          <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-blue-500 to-indigo-500 rounded-full transition-all duration-500"
              style={{ width: `${overallProgress()}%` }}
            />
          </div>
        </div>

        {/* 控制按钮 */}
        <div className="flex items-center gap-2">
          <button
            onClick={handleToggleRun}
            className={clsx(
              'flex-1 inline-flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium rounded-lg transition-colors',
              isRunning
                ? 'bg-amber-50 text-amber-600 hover:bg-amber-100'
                : 'bg-primary-500 text-white hover:bg-primary-600'
            )}
          >
            {isRunning ? (
              <><Pause className="w-4 h-4" />暂停</>
            ) : (
              <><Play className="w-4 h-4" />开始分析</>
            )}
          </button>
          <button
            onClick={handleReset}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium text-slate-600 bg-slate-50 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            重置
          </button>
        </div>
      </div>

      {/* 阶段列表 */}
      <div className="divide-y divide-slate-100">
        {stages.map((stage, index) => {
          const isExpanded = expandedStageId === stage.id;
          const hasSubtasks = stage.subtasks && stage.subtasks.length > 0;

          return (
            <div key={stage.id} className="relative">
              {/* 阶段行 */}
              <div
                className={clsx(
                  'px-5 py-3 cursor-pointer transition-colors',
                  stage.status === 'running' && 'bg-blue-50/50',
                  stage.status === 'completed' && 'bg-emerald-50/30',
                  'hover:bg-slate-50/50'
                )}
                onClick={() => hasSubtasks && toggleStage(stage.id)}
              >
                <div className="flex items-center gap-3">
                  {/* 状态图标 */}
                  <div className="relative flex-shrink-0">
                    <StatusIcon status={stage.status} />
                    {index < stages.length - 1 && (
                      <div className={clsx(
                        'absolute left-1/2 -translate-x-1/2 top-6 w-0.5 h-6',
                        stage.status === 'completed' ? 'bg-emerald-300' : 'bg-slate-200'
                      )} />
                    )}
                  </div>

                  {/* 阶段信息 */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-slate-800">{stage.name}</span>
                      {stage.parallel && (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 text-[10px] font-medium bg-indigo-50 text-indigo-600 rounded">
                          <Layers className="w-3 h-3" />
                          并行
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-500 mt-0.5">{stage.description}</p>
                  </div>

                  {/* 进度条 */}
                  <div className="w-24 flex-shrink-0">
                    <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={clsx('h-full rounded-full transition-all duration-300', getStatusBg(stage.status))}
                        style={{ width: `${stage.progress}%` }}
                      />
                    </div>
                  </div>

                  {/* 时长 */}
                  {stage.duration && (
                    <span className="text-xs text-slate-400 w-12 text-right flex-shrink-0">
                      {stage.duration}s
                    </span>
                  )}

                  {/* 展开按钮 */}
                  {hasSubtasks && (
                    <ChevronRight className={clsx(
                      'w-4 h-4 text-slate-400 flex-shrink-0 transition-transform',
                      isExpanded && 'rotate-90'
                    )} />
                  )}
                </div>
              </div>

              {/* 子任务展开 */}
              {isExpanded && hasSubtasks && (
                <div className="px-5 pb-3 pl-14">
                  <div className="grid grid-cols-2 gap-2">
                    {stage.subtasks!.map(subtask => (
                      <div
                        key={subtask.id}
                        className={clsx(
                          'flex items-center gap-2 px-3 py-2 rounded-lg border',
                          subtask.status === 'running'
                            ? 'bg-blue-50 border-blue-200'
                            : subtask.status === 'completed'
                            ? 'bg-emerald-50/50 border-emerald-100'
                            : 'bg-slate-50 border-slate-100'
                        )}
                      >
                        <div className={clsx(
                          'w-2 h-2 rounded-full flex-shrink-0',
                          subtask.status === 'running' && 'bg-blue-500 animate-pulse',
                          subtask.status === 'completed' && 'bg-emerald-500',
                          subtask.status === 'pending' && 'bg-slate-300',
                        )} />
                        <span className="text-xs text-slate-600 flex-1 truncate">{subtask.name}</span>
                        {subtask.workerId && (
                          <span className="text-[10px] text-slate-400">{subtask.workerId}</span>
                        )}
                        <span className="text-xs font-medium text-slate-500">{subtask.progress}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* 底部性能指标 */}
      <div className="px-5 py-3 bg-slate-50/50 border-t border-slate-100">
        <div className="flex items-center justify-between text-xs text-slate-500">
          <div className="flex items-center gap-4">
            <span className="flex items-center gap-1">
              <Activity className="w-3.5 h-3.5" />
              吞吐量: <span className="font-medium text-slate-700">128 项/秒</span>
            </span>
            <span className="flex items-center gap-1">
              <Zap className="w-3.5 h-3.5" />
              加速比: <span className="font-medium text-slate-700">3.2x</span>
            </span>
          </div>
          {totalDuration && (
            <span>总耗时: {totalDuration}s</span>
          )}
        </div>
      </div>
    </div>
  );
}

export default AnalysisPipeline;
