import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Circle, Loader2, Sparkles, FileText, BarChart3, FileCheck, Zap, ArrowRight, Check, Upload, MessageSquare, AlertTriangle, XCircle, RefreshCw, Clock, Bot, Lightbulb } from 'lucide-react';
import { useUploadStore } from '@/stores/useUploadStore';
import clsx from 'clsx';
import Progress from '@/components/common/Progress';
import Button from '@/components/common/Button';
import ParseErrorPanel from '@/components/parse/ParseErrorPanel';

const stageConfig = [
  { key: 'parse', label: '报表解析', icon: FileText, description: '识别并解析财务报表数据' },
  { key: 'metrics', label: '指标计算', icon: BarChart3, description: '计算各项财务分析指标' },
  { key: 'verify', label: '勾稽校验', icon: Zap, description: '检测数据勾稽关系与异常' },
  { key: 'generate', label: '报告生成', icon: FileCheck, description: '智能生成分析报告内容' },
];

// 后端阶段键名 → 前端阶段键名映射
const BACKEND_TO_FRONTEND_STAGE: Record<string, string> = {
  'parsing': 'parse',
  'calculating': 'metrics',
  'articulation': 'verify',
  'report': 'generate',
  'saving': 'generate',
  'complete': 'generate',
};

// 格式化剩余时间
function formatTimeRemaining(seconds: number | null): string {
  if (seconds === null || seconds <= 0) return '';
  if (seconds < 60) return `约 ${seconds} 秒`;
  const minutes = Math.floor(seconds / 60);
  const secs = seconds % 60;
  if (minutes < 60) return secs > 0 ? `约 ${minutes}分${secs}秒` : `约 ${minutes} 分钟`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return `约 ${hours}小时${mins}分`;
}

function AgentProgressPanel() {
  const navigate = useNavigate();
  const {
    currentStage,
    stageProgress,
    showProgress,
    taskStatus,
    progressMessage,
    currentTaskId,
    currentReportId,
    reset,
    diagnostic,
    diagnosticLoading,
    error,
    fetchDiagnostic,
    progressLogs,
    estimatedTimeRemaining,
  } = useUploadStore();

  if (!showProgress) return null;

  const getStageStatus = (stageKey: string) => {
    const stages = stageConfig.map((s) => s.key);
    // 将后端阶段键名映射为前端键名
    const mappedStage = BACKEND_TO_FRONTEND_STAGE[currentStage || ''] || currentStage || '';
    const currentIndex = stages.indexOf(mappedStage);
    const thisIndex = stages.indexOf(stageKey);

    // 任务完成时所有阶段都是 done
    if (taskStatus === 'completed') return 'done';
    if (taskStatus === 'error' || taskStatus === 'failed') {
      // 错误时，当前及之前的阶段为 done，当前阶段标记为 error
      if (thisIndex < currentIndex) return 'done';
      if (thisIndex === currentIndex) return 'error';
      return 'pending';
    }

    if (thisIndex < currentIndex) return 'done';
    if (thisIndex === currentIndex) return 'active';
    return 'pending';
  };

  const isCompleted = taskStatus === 'completed';
  const isError = taskStatus === 'error' || taskStatus === 'failed';
  const isProcessing = !isCompleted && !isError;

  // 判断是否是结构化解析失败但提取到文本的情况（可以使用智能对话）
  const hasTextExtracted = error && (
    error.includes('LangChain') ||
    error.includes('文本') ||
    error.includes('结构化解析未提取到') ||
    error.includes('智能对话')
  );

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      {/* Header */}
      <div
        className={clsx(
          'px-5 py-4',
          isError
            ? 'bg-gradient-to-r from-red-500 to-orange-500'
            : isCompleted
              ? 'bg-gradient-to-r from-emerald-500 to-teal-500'
              : 'bg-gradient-to-r from-primary-500 to-accent-500'
        )}
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-white/20 backdrop-blur flex items-center justify-center">
            {isError ? (
              <XCircle className="w-5 h-5 text-white" />
            ) : isCompleted ? (
              <Check className="w-5 h-5 text-white" />
            ) : (
              <Sparkles className="w-5 h-5 text-white" />
            )}
          </div>
          <div className="text-white flex-1 min-w-0">
            <h3 className="font-semibold">
              {isError ? '解析出错' : isCompleted ? '分析已完成' : '智能分析中'}
            </h3>
            <p className="text-sm text-white/80 truncate">
              {isError
                ? error || '处理过程中发生错误，请查看诊断详情'
                : isCompleted
                  ? '分析已完成'
                  : 'AI 正在处理您的财务报表...'}
            </p>
          </div>
          {/* 预计剩余时间 */}
          {isProcessing && estimatedTimeRemaining !== null && estimatedTimeRemaining > 0 && (
            <div className="flex items-center gap-1.5 text-white/90 text-xs flex-shrink-0">
              <Clock className="w-3.5 h-3.5" />
              <span>剩余 {formatTimeRemaining(estimatedTimeRemaining)}</span>
            </div>
          )}
          {!isCompleted && !isError && (
            <div className="flex-shrink-0">
              <Loader2 className="w-5 h-5 text-white animate-spin" />
            </div>
          )}
        </div>
      </div>

      {/* Progress bar */}
      <div className="px-5 py-4 border-b border-slate-100">
        <Progress
          value={isError ? stageProgress : isCompleted ? 100 : stageProgress}
          variant={isError ? 'danger' : isCompleted ? 'success' : 'primary'}
          size="lg"
          showLabel
          label={isError ? '处理失败' : isCompleted ? '完成' : progressMessage || '处理中...'}
        />
      </div>

      {/* Stages */}
      <div className="p-5">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {stageConfig.map((stage) => {
            const status = getStageStatus(stage.key);
            const Icon = stage.icon;
            return (
              <div
                key={stage.key}
                className={clsx(
                  'flex flex-col items-center p-3 rounded-lg text-center transition-all',
                  status === 'active' && 'bg-primary-50',
                  status === 'done' && 'bg-emerald-50',
                  status === 'error' && 'bg-red-50',
                  status === 'pending' && 'opacity-50'
                )}
              >
                <div
                  className={clsx(
                    'w-10 h-10 rounded-full flex items-center justify-center mb-2',
                    status === 'done' && 'bg-emerald-500 text-white',
                    status === 'active' && 'bg-primary-500 text-white',
                    status === 'error' && 'bg-red-500 text-white',
                    status === 'pending' && 'bg-slate-200 text-slate-400'
                  )}
                >
                  {status === 'done' ? (
                    <CheckCircle2 className="w-5 h-5" />
                  ) : status === 'active' ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : status === 'error' ? (
                    <XCircle className="w-5 h-5" />
                  ) : (
                    <Circle className="w-5 h-5" />
                  )}
                </div>
                <p
                  className={clsx(
                    'text-sm font-medium',
                    status === 'done' && 'text-emerald-700',
                    status === 'active' && 'text-primary-700',
                    status === 'error' && 'text-red-700',
                    status === 'pending' && 'text-slate-500'
                  )}
                >
                  {stage.label}
                </p>
                <p className="text-xs text-slate-400 mt-0.5 hidden sm:block">
                  {stage.description}
                </p>
              </div>
            );
          })}
        </div>

        {/* 完成状态引导按钮 */}
        {isCompleted && (
          <div className="mt-6 pt-5 border-t border-slate-100">
            <div className="flex items-center justify-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-full bg-emerald-100 flex items-center justify-center">
                <Check className="w-5 h-5 text-emerald-600" />
              </div>
              <p className="text-sm font-medium text-slate-700">
                🎉 分析已完成！
              </p>
            </div>
            <p className="text-center text-sm text-slate-500 mb-5">
              您可以查看详细报告、浏览指标看板或继续对话分析
            </p>
            {/* 主要操作 */}
            <div className="flex flex-col sm:flex-row gap-3 justify-center mb-5">
              <Button
                variant="primary"
                onClick={() => {
                  if (currentReportId) {
                    navigate(`/reports/${currentReportId}`);
                  } else {
                    navigate('/reports');
                  }
                }}
                leftIcon={<FileText className="w-4 h-4" />}
                rightIcon={<ArrowRight className="w-4 h-4" />}
                className="w-full sm:w-auto"
              >
                查看报告
              </Button>
              <Button
                variant="secondary"
                onClick={() => navigate(currentTaskId ? `/dashboard/${currentTaskId}` : '/dashboard')}
                leftIcon={<BarChart3 className="w-4 h-4" />}
                className="w-full sm:w-auto"
              >
                查看指标看板
              </Button>
            </div>
            {/* 次级操作 */}
            <div className="flex flex-wrap gap-2 justify-center pt-4 border-t border-slate-100">
              <Button
                variant="ghost"
                size="sm"
                onClick={reset}
                leftIcon={<Upload className="w-4 h-4" />}
              >
                上传新文件
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => navigate(`/chat?taskId=${currentTaskId}`)}
                leftIcon={<MessageSquare className="w-4 h-4" />}
              >
                继续对话分析
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => navigate(currentTaskId ? `/conflict/${currentTaskId}` : '/conflict')}
                leftIcon={<AlertTriangle className="w-4 h-4" />}
              >
                冲突检测结果
              </Button>
            </div>
          </div>
        )}

        {/* 错误状态 - 诊断面板 */}
        {isError && (
          <div className="mt-6 pt-5 border-t border-slate-100">
            <div className="flex items-center justify-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-full bg-red-100 flex items-center justify-center">
                <AlertTriangle className="w-5 h-5 text-red-600" />
              </div>
              <p className="text-sm font-medium text-slate-700">
                处理过程中出现问题
              </p>
            </div>
            <p className="text-center text-sm text-slate-500 mb-5">
              以下是详细的诊断信息和修复建议
            </p>

            {/* 智能对话引导（当提取到文本时） */}
            {hasTextExtracted && (
              <div className="mb-5">
                <div className="bg-gradient-to-r from-primary-50 to-violet-50 border border-primary-200 rounded-xl p-4">
                  <div className="flex items-start gap-3">
                    <div className="w-9 h-9 rounded-lg bg-white flex items-center justify-center flex-shrink-0 shadow-sm">
                      <Bot className="w-5 h-5 text-primary-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-sm font-semibold text-primary-800 mb-1">
                        💡 试试智能对话
                      </h4>
                      <p className="text-sm text-primary-700 leading-relaxed">
                        虽然未能自动生成结构化报告，但文件文本已提取。
                        您可以直接在智能对话中提问，系统会基于文档内容为您解答。
                      </p>
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => navigate(`/chat?taskId=${currentTaskId}`)}
                        leftIcon={<MessageSquare className="w-4 h-4" />}
                        className="mt-3"
                      >
                        去智能对话提问
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* 诊断报告面板 */}
            {diagnosticLoading && (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="w-6 h-6 text-slate-400 animate-spin" />
                <span className="ml-2 text-sm text-slate-500">正在加载诊断报告...</span>
              </div>
            )}

            {!diagnosticLoading && diagnostic && (
              <ParseErrorPanel diagnostic={diagnostic} />
            )}

            {!diagnosticLoading && !diagnostic && (
              <div className="text-center py-6 bg-slate-50 rounded-lg border border-slate-200">
                <AlertTriangle className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                <p className="text-sm text-slate-500">暂无详细诊断信息</p>
              </div>
            )}

            {/* 操作按钮 */}
            <div className="flex flex-col sm:flex-row gap-3 justify-center mt-5">
              <Button
                variant="primary"
                onClick={reset}
                leftIcon={<RefreshCw className="w-4 h-4" />}
                className="w-full sm:w-auto"
              >
                重新上传
              </Button>
              <Button
                variant="secondary"
                onClick={() => fetchDiagnostic()}
                leftIcon={<AlertTriangle className="w-4 h-4" />}
                className="w-full sm:w-auto"
                disabled={diagnosticLoading}
              >
                刷新诊断
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* Logs */}
      {progressLogs.length > 0 && (
        <div className="px-5 pb-5">
          <div className="bg-slate-900 rounded-lg p-4 font-mono text-xs space-y-1 max-h-48 overflow-y-auto">
            {progressLogs.map((log, index) => (
              <div key={index} className="text-slate-300">
                <span className="text-slate-500">[{log.timestamp}]</span> {log.text}
              </div>
            ))}
            {isProcessing && (
              <div className="text-primary-400 animate-pulse">▊</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default AgentProgressPanel;
