import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Circle, Loader2, Sparkles, FileText, BarChart3, FileCheck, Zap, ArrowRight, Check, Upload, MessageSquare, AlertTriangle, XCircle, RefreshCw } from 'lucide-react';
import { useUploadStore } from '@/stores/useUploadStore';
import clsx from 'clsx';
import Progress from '@/components/common/Progress';
import Button from '@/components/common/Button';
import ParseErrorPanel from '@/components/parse/ParseErrorPanel';

const stageConfig = [
  { key: 'parse', label: '报表解析', icon: FileText, description: '识别并解析财务报表数据' },
  { key: 'metrics', label: '指标计算', icon: BarChart3, description: '计算各项财务分析指标' },
  { key: 'generate', label: '报告生成', icon: FileCheck, description: '智能生成分析报告内容' },
  { key: 'verify', label: '冲突检测', icon: Zap, description: '检测数据冲突与异常' },
];

function AgentProgressPanel() {
  const navigate = useNavigate();
  const { currentStage, stageProgress, showProgress, taskStatus, progressMessage, currentTaskId, currentReportId, reset, diagnostic, diagnosticLoading, error, fetchDiagnostic } = useUploadStore();
  const [displayedLogs, setDisplayedLogs] = useState<string[]>([]);

  useEffect(() => {
    if (progressMessage && showProgress) {
      setDisplayedLogs((prev) => [...prev.slice(-9), progressMessage]);
    }
  }, [progressMessage, showProgress]);

  // 当任务状态变为错误时，自动获取诊断报告
  useEffect(() => {
    if ((taskStatus === 'error' || taskStatus === 'failed') && !diagnostic && !diagnosticLoading) {
      fetchDiagnostic();
    }
  }, [taskStatus, diagnostic, diagnosticLoading, fetchDiagnostic]);

  if (!showProgress) return null;

  const getStageStatus = (stageKey: string) => {
    const stages = stageConfig.map((s) => s.key);
    const currentIndex = stages.indexOf(currentStage || '');
    const thisIndex = stages.indexOf(stageKey);
    
    if (thisIndex < currentIndex) return 'done';
    if (thisIndex === currentIndex) return 'active';
    return 'pending';
  };

  const isCompleted = taskStatus === 'completed';
  const isError = taskStatus === 'error' || taskStatus === 'failed';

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
          <div className="text-white">
            <h3 className="font-semibold">
              {isError ? '解析出错' : isCompleted ? '分析已完成' : '智能分析中'}
            </h3>
            <p className="text-sm text-white/80">
              {isError
                ? error || '处理过程中发生错误，请查看诊断详情'
                : isCompleted
                  ? '分析已完成'
                  : 'AI 正在处理您的财务报表...'}
            </p>
          </div>
          {!isCompleted && !isError && (
            <div className="ml-auto">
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
            const status = isError ? 'error' : getStageStatus(stage.key);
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
      {displayedLogs.length > 0 && (
        <div className="px-5 pb-5">
          <div className="bg-slate-900 rounded-lg p-4 font-mono text-xs space-y-1 max-h-40 overflow-y-auto">
            {displayedLogs.map((log, index) => (
              <div key={index} className="text-slate-300">
                <span className="text-slate-500">[{new Date().toLocaleTimeString()}]</span> {log}
              </div>
            ))}
            {!isCompleted && (
              <div className="text-primary-400 animate-pulse">▊</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default AgentProgressPanel;
