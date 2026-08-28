import { useState, useMemo } from 'react';
import {
  ChevronDown,
  ChevronRight,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Brain,
  Zap,
  RefreshCw,
  Lightbulb,
  Target,
  FileSearch,
  Calculator,
  ShieldCheck,
  GitBranch,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import clsx from 'clsx';

export interface ReasoningStep {
  id: string;
  type: 'analysis' | 'search' | 'calculation' | 'verification' | 'conclusion' | 'hypothesis';
  title: string;
  content: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'verified' | 'rejected';
  timestamp?: string;
  duration?: number;
  confidence?: number;
  parentId?: string;
  children?: string[];
}

export interface SelfVerificationResult {
  passed: boolean;
  checks: {
    name: string;
    passed: boolean;
    details?: string;
  }[];
  finalConfidence: number;
}

interface EnhancedThinkingPanelProps {
  content: string;
  isThinking: boolean;
  defaultOpen?: boolean;
  steps?: ReasoningStep[];
  verificationResult?: SelfVerificationResult;
  showStepDetail?: boolean;
}

const stepTypeConfig: Record<string, { icon: any; color: string; bgColor: string; label: string }> = {
  analysis: { icon: Brain, color: 'text-blue-600', bgColor: 'bg-blue-50', label: '分析' },
  search: { icon: FileSearch, color: 'text-purple-600', bgColor: 'bg-purple-50', label: '检索' },
  calculation: { icon: Calculator, color: 'text-emerald-600', bgColor: 'bg-emerald-50', label: '计算' },
  verification: { icon: ShieldCheck, color: 'text-amber-600', bgColor: 'bg-amber-50', label: '验证' },
  conclusion: { icon: Target, color: 'text-rose-600', bgColor: 'bg-rose-50', label: '结论' },
  hypothesis: { icon: Lightbulb, color: 'text-indigo-600', bgColor: 'bg-indigo-50', label: '假设' },
};

const stepStatusConfig: Record<string, { icon: any; color: string; spin?: boolean }> = {
  pending: { icon: Zap, color: 'text-slate-400' },
  running: { icon: RefreshCw, color: 'text-blue-500', spin: true },
  completed: { icon: CheckCircle2, color: 'text-emerald-500' },
  failed: { icon: XCircle, color: 'text-red-500' },
  verified: { icon: ShieldCheck, color: 'text-emerald-600' },
  rejected: { icon: XCircle, color: 'text-amber-500' },
};

function EnhancedThinkingPanel({
  content,
  isThinking,
  defaultOpen = true,
  steps,
  verificationResult,
  showStepDetail = true,
}: EnhancedThinkingPanelProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const [expandedStepId, setExpandedStepId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'timeline' | 'tree' | 'text'>('timeline');

  const parsedSteps = useMemo(() => {
    if (steps && steps.length > 0) return steps;
    
    if (!content) return [];
    
    const autoSteps: ReasoningStep[] = [];
    const lines = content.split('\n');
    let currentStep: Partial<ReasoningStep> | null = null;
    let stepIndex = 0;

    for (const line of lines) {
      const trimmed = line.trim();
      
      if (!trimmed) continue;

      if (/^(#+|\d+\.|[一二三四五六七八九十]、)/.test(trimmed) || 
          /^(分析|思考|检索|计算|验证|结论|假设|步骤)/.test(trimmed)) {
        
        if (currentStep && currentStep.content) {
          autoSteps.push(currentStep as ReasoningStep);
          stepIndex++;
        }

        let stepType: ReasoningStep['type'] = 'analysis';
        if (/检索|搜索|查询|查找/.test(trimmed)) stepType = 'search';
        else if (/计算|演算|公式/.test(trimmed)) stepType = 'calculation';
        else if (/验证|校验|检查|确认/.test(trimmed)) stepType = 'verification';
        else if (/结论|总结|最终|因此/.test(trimmed)) stepType = 'conclusion';
        else if (/假设|猜想|可能|或许/.test(trimmed)) stepType = 'hypothesis';

        currentStep = {
          id: `auto-${stepIndex}`,
          type: stepType,
          title: trimmed.replace(/^(#+|\d+\.|[一二三四五六七八九十]、)\s*/, '').slice(0, 30),
          content: '',
          status: isThinking ? (stepIndex === 0 ? 'running' : 'pending') : 'completed',
        };
      } else if (currentStep) {
        currentStep.content += (currentStep.content ? '\n' : '') + trimmed;
      }
    }

    if (currentStep && currentStep.content) {
      autoSteps.push(currentStep as ReasoningStep);
    }

    return autoSteps;
  }, [content, steps, isThinking]);

  const toggleStep = (stepId: string) => {
    setExpandedStepId(expandedStepId === stepId ? null : stepId);
  };

  if (!content || content.trim().length === 0) {
    return null;
  }

  const title = isThinking ? '思考中...' : '思考过程';

  return (
    <div
      className={clsx(
        'mb-3 rounded-lg overflow-hidden border border-slate-200',
        'bg-slate-50/80 backdrop-blur-sm',
        'transition-all duration-200'
      )}
    >
      {/* Header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={clsx(
          'w-full flex items-center gap-2 px-3 py-2',
          'text-left text-sm font-medium',
          'text-slate-600 hover:text-slate-700',
          'hover:bg-slate-100/60 transition-colors',
          'select-none'
        )}
      >
        <span className="flex items-center justify-center w-5 h-5 flex-shrink-0">
          {isOpen ? (
            <ChevronDown className="w-4 h-4 text-slate-400" />
          ) : (
            <ChevronRight className="w-4 h-4 text-slate-400" />
          )}
        </span>
        <span className="flex items-center gap-1.5 flex-1">
          <span className="text-base">{isThinking ? '🤔' : '💡'}</span>
          <span className="text-slate-600">{title}</span>
          {parsedSteps.length > 0 && (
            <span className="text-xs bg-slate-200/60 text-slate-600 px-1.5 py-0.5 rounded-full">
              {parsedSteps.length} 步
            </span>
          )}
          {isThinking && (
            <span className="flex gap-0.5 ml-1">
              <span className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: '300ms' }} />
            </span>
          )}
        </span>
      </button>

      {/* Content */}
      {isOpen && (
        <div className="px-4 pb-3 pt-1">
          <div className="border-l-2 border-slate-300 pl-3">
            {/* 视图切换 */}
            {parsedSteps.length > 1 && (
              <div className="flex items-center gap-1 mb-3 pb-2 border-b border-slate-200">
                <button
                  onClick={() => setViewMode('timeline')}
                  className={clsx(
                    'px-2 py-1 text-xs rounded transition-colors',
                    viewMode === 'timeline'
                      ? 'bg-primary-50 text-primary-600 font-medium'
                      : 'text-slate-500 hover:bg-slate-100'
                  )}
                >
                  时间线
                </button>
                <button
                  onClick={() => setViewMode('tree')}
                  className={clsx(
                    'px-2 py-1 text-xs rounded transition-colors',
                    viewMode === 'tree'
                      ? 'bg-primary-50 text-primary-600 font-medium'
                      : 'text-slate-500 hover:bg-slate-100'
                  )}
                >
                  <span className="flex items-center gap-1">
                    <GitBranch className="w-3 h-3" />
                    推理树
                  </span>
                </button>
                <button
                  onClick={() => setViewMode('text')}
                  className={clsx(
                    'px-2 py-1 text-xs rounded transition-colors',
                    viewMode === 'text'
                      ? 'bg-primary-50 text-primary-600 font-medium'
                      : 'text-slate-500 hover:bg-slate-100'
                  )}
                >
                  纯文本
                </button>
              </div>
            )}

            {/* 时间线视图 */}
            {viewMode === 'timeline' && parsedSteps.length > 0 && (
              <div className="space-y-2">
                {parsedSteps.map((step, index) => {
                  const typeConfig = stepTypeConfig[step.type] || stepTypeConfig.analysis;
                  const statusConfig = stepStatusConfig[step.status] || stepStatusConfig.completed;
                  const StepIcon = typeConfig.icon;
                  const StatusIcon = statusConfig.icon;
                  const isExpanded = expandedStepId === step.id;
                  const hasContent = step.content && step.content.trim().length > 0;

                  return (
                    <div key={step.id} className="relative">
                      {/* 连接线 */}
                      {index < parsedSteps.length - 1 && (
                        <div className="absolute left-[11px] top-6 w-0.5 h-full bg-slate-200" />
                      )}

                      <div className="flex gap-3">
                        {/* 步骤指示器 */}
                        <div className="flex flex-col items-center flex-shrink-0">
                          <div className={clsx(
                            'w-6 h-6 rounded-full flex items-center justify-center',
                            typeConfig.bgColor
                          )}>
                            <StepIcon className={clsx('w-3.5 h-3.5', typeConfig.color)} />
                          </div>
                        </div>

                        {/* 步骤内容 */}
                        <div className="flex-1 min-w-0">
                          <div
                            className={clsx(
                              'flex items-center gap-2 cursor-pointer py-0.5',
                              hasContent && 'hover:bg-slate-100/50 -mx-1 px-1 rounded'
                            )}
                            onClick={() => hasContent && toggleStep(step.id)}
                          >
                            <div className="flex items-center gap-1.5 flex-1 min-w-0">
                              <StatusIcon className={clsx(
                                'w-3.5 h-3.5 flex-shrink-0',
                                statusConfig.color,
                                statusConfig.spin && 'animate-spin'
                              )} />
                              <span className="text-xs font-medium text-slate-700 truncate">
                                {step.title}
                              </span>
                              <span className={clsx(
                                'text-[10px] px-1 rounded flex-shrink-0',
                                typeConfig.bgColor,
                                typeConfig.color
                              )}>
                                {typeConfig.label}
                              </span>
                            </div>
                            {hasContent && showStepDetail && (
                              isExpanded ? (
                                <ChevronDown className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                              ) : (
                                <ChevronRight className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                              )
                            )}
                          </div>

                          {/* 展开的详细内容 */}
                          {isExpanded && hasContent && showStepDetail && (
                            <div className="mt-1.5 mb-2 ml-0.5 pl-2 border-l border-slate-200">
                              <div className="text-[11px] leading-relaxed text-slate-500">
                                <ReactMarkdown
                                  remarkPlugins={[remarkGfm]}
                                  components={{
                                    p: ({ children }) => <p className="mb-1.5 last:mb-0">{children}</p>,
                                    ul: ({ children }) => <ul className="list-disc pl-3 mb-1.5 space-y-0.5">{children}</ul>,
                                    ol: ({ children }) => <ol className="list-decimal pl-3 mb-1.5 space-y-0.5">{children}</ol>,
                                    li: ({ children }) => <li className="text-[11px] leading-relaxed">{children}</li>,
                                    strong: ({ children }) => <strong className="font-semibold text-slate-600">{children}</strong>,
                                    code: ({ className, children }) => {
                                      const isInline = !className;
                                      if (isInline) {
                                        return <code className="bg-slate-200/70 px-1 rounded text-[10px] font-mono">{children}</code>;
                                      }
                                      return (
                                        <pre className="bg-slate-200/50 p-1.5 rounded overflow-x-auto text-[10px] my-1.5">
                                          <code className="font-mono">{children}</code>
                                        </pre>
                                      );
                                    },
                                  }}
                                >
                                  {step.content}
                                </ReactMarkdown>
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* 纯文本视图 */}
            {(viewMode === 'text' || parsedSteps.length === 0) && (
              <div className="text-xs leading-relaxed text-slate-500 markdown-content-thinking">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    p: ({ children }) => <p className="mb-2 last:mb-0 text-slate-500">{children}</p>,
                    ul: ({ children }) => <ul className="list-disc pl-4 mb-2 space-y-0.5">{children}</ul>,
                    ol: ({ children }) => <ol className="list-decimal pl-4 mb-2 space-y-0.5">{children}</ol>,
                    li: ({ children }) => <li className="text-xs leading-relaxed text-slate-500">{children}</li>,
                    strong: ({ children }) => <strong className="font-semibold text-slate-600">{children}</strong>,
                    code: ({ className, children }) => {
                      const isInline = !className;
                      if (isInline) {
                        return <code className="bg-slate-200/70 px-1 py-0.5 rounded text-[10px] font-mono text-slate-600">{children}</code>;
                      }
                      return (
                        <pre className="bg-slate-200/50 text-slate-600 p-2 rounded overflow-x-auto text-[10px] my-2">
                          <code className="font-mono">{children}</code>
                        </pre>
                      );
                    },
                  }}
                >
                  {content}
                </ReactMarkdown>
                {isThinking && (
                  <span className="inline-block w-0.5 h-3 bg-slate-400 ml-0.5 align-middle animate-pulse" />
                )}
              </div>
            )}

            {/* 自我验证结果 */}
            {verificationResult && (
              <div className="mt-3 pt-3 border-t border-slate-200">
                <div className="flex items-center gap-2 mb-2">
                  <ShieldCheck className={clsx(
                    'w-4 h-4',
                    verificationResult.passed ? 'text-emerald-500' : 'text-amber-500'
                  )} />
                  <span className="text-xs font-medium text-slate-700">自我验证</span>
                  <span className={clsx(
                    'text-[10px] px-1.5 py-0.5 rounded-full',
                    verificationResult.passed
                      ? 'bg-emerald-50 text-emerald-600'
                      : 'bg-amber-50 text-amber-600'
                  )}>
                    {verificationResult.passed ? '通过' : '待确认'}
                  </span>
                  <span className="text-[10px] text-slate-400 ml-auto">
                    置信度 {Math.round(verificationResult.finalConfidence * 100)}%
                  </span>
                </div>
                <div className="space-y-1">
                  {verificationResult.checks.map((check, idx) => (
                    <div key={idx} className="flex items-start gap-2">
                      {check.passed ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0 mt-0.5" />
                      ) : (
                        <AlertTriangle className="w-3.5 h-3.5 text-amber-500 flex-shrink-0 mt-0.5" />
                      )}
                      <span className="text-[11px] text-slate-600">{check.name}</span>
                      {check.details && (
                        <span className="text-[10px] text-slate-400 ml-auto">{check.details}</span>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default EnhancedThinkingPanel;
