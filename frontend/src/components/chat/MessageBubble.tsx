import { useState, useMemo } from 'react';
import { Bot, User, FileText, BarChart3, AlertTriangle, ArrowRight, RefreshCw, Shield, ShieldAlert, ShieldCheck, Volume2, VolumeX, Pause, Play, Copy, Check, MessageSquarePlus, Trash2 } from 'lucide-react';
import { useSpeechSynthesis } from '@/hooks/useSpeechSynthesis';
import { formatDateTime, unescapeText, normalizeMarkdown } from '@/utils/format';
import type { MessageCitation as MessageCitationType, SuggestedAction, ChatEngine, ConfidenceInfo, QuickQuestion } from '@/types/chat';
import type { RagResultItem } from '@/api/chat';
import MessageCitation from './MessageCitation';
import ThinkingPanel from './ThinkingPanel';
import RagReference from './RagReference';
import CitationDetail from './CitationDetail';
import { ToolCallList } from './ToolCallCard';
import type { ToolCallInfo } from './ToolCallCard';
import ArticulationResult from './ArticulationResult';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import clsx from 'clsx';

interface MessageBubbleProps {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  citations?: MessageCitationType[];
  confidence?: ConfidenceInfo;
  suggestedActions?: SuggestedAction[];
  attachedFiles?: Array<{
    file_id: number;
    original_filename: string;
    file_size: number;
    file_type: string;
  }>;
  thinkingContent?: string;
  isThinking?: boolean;
  ragResults?: RagResultItem[];
  toolCalls?: ToolCallInfo[];
  isError?: boolean;
  errorCode?: number;
  errorSuggestion?: string;
  errorRetryable?: boolean;
  engine?: ChatEngine;
  isStreaming?: boolean;
  onCitationClick?: (citationId: number) => void;
  onActionClick?: (action: SuggestedAction) => void;
  onRetry?: () => void;
  relatedQuestions?: QuickQuestion[];
  onQuestionClick?: (question: string) => void;
  isLastMessage?: boolean;
  onRegenerate?: () => void;
  onDelete?: () => void;
  onFollowUp?: () => void;
  displayMetadata?: {
    response_time_ms?: number;
    tokens_used?: number;
  };
}

function MessageBubble({ role, content, timestamp, citations, confidence, suggestedActions, attachedFiles, thinkingContent, isThinking, ragResults, toolCalls, isError, errorCode, errorSuggestion, errorRetryable, engine, isStreaming, onCitationClick, onActionClick, onRetry, relatedQuestions, onQuestionClick, isLastMessage, onRegenerate, onDelete, onFollowUp, displayMetadata }: MessageBubbleProps) {
  const isUser = role === 'user';
  const displayContent = normalizeMarkdown(unescapeText(content));
  const [showCitationDetail, setShowCitationDetail] = useState(false);
  const [copied, setCopied] = useState(false);

  // (articulation 检测逻辑已移至 ArticulationResult 组件内部)

  const { isSpeaking, isPaused, isSupported: ttsSupported, speak, pause, resume, stop } = useSpeechSynthesis({
    lang: 'zh-CN',
    rate: 1,
  });

  const handleSpeak = () => {
    if (isSpeaking) {
      if (isPaused) {
        resume();
      } else {
        pause();
      }
    } else {
      const plainText = content.replace(/[#*`>\[\]()\-_]/g, '').replace(/\n+/g, '，');
      speak(plainText);
    }
  };

  const handleStop = () => {
    stop();
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(unescapeText(content));
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // 剪贴板不可用时降级
      const ta = document.createElement('textarea');
      ta.value = content;
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); } catch { /* ignore */ }
      document.body.removeChild(ta);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  };

  const getActionIcon = (iconName?: string) => {
    switch (iconName) {
      case 'report': return <FileText className="w-4 h-4" />;
      case 'chart': return <BarChart3 className="w-4 h-4" />;
      case 'alert': return <AlertTriangle className="w-4 h-4" />;
      default: return <ArrowRight className="w-4 h-4" />;
    }
  };

  const getConfidenceIcon = (level?: string) => {
    switch (level) {
      case 'high':
        return <ShieldCheck className="w-3 h-3" />;
      case 'medium':
        return <Shield className="w-3 h-3" />;
      case 'low':
        return <ShieldAlert className="w-3 h-3" />;
      default:
        return <Shield className="w-3 h-3" />;
    }
  };

  const getConfidenceStyle = (level?: string) => {
    switch (level) {
      case 'high':
        return 'bg-emerald-50 text-emerald-600 border-emerald-200 hover:bg-emerald-100';
      case 'medium':
        return 'bg-amber-50 text-amber-600 border-amber-200 hover:bg-amber-100';
      case 'low':
        return 'bg-red-50 text-red-600 border-red-200 hover:bg-red-100';
      default:
        return 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100';
    }
  };

  const getConfidenceLabel = (level?: string) => {
    switch (level) {
      case 'high':
        return '数据可信';
      case 'medium':
        return '部分推导';
      case 'low':
        return 'AI分析';
      default:
        return '可信度';
    }
  };

  return (
    <div
      className={clsx(
        'flex gap-3 w-full',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      {/* AI avatar */}
      {!isUser && (
        <div className="flex flex-col items-center flex-shrink-0">
          <div className="w-8 h-8 rounded-lg bg-primary-500 flex items-center justify-center">
            <Bot className="w-4 h-4 text-white" />
          </div>
        </div>
      )}

      {/* Message content */}
      <div
        className={clsx(
          'min-w-[60px]',
          isUser ? 'max-w-[75%] sm:max-w-[70%]' : 'max-w-[85%] sm:max-w-[80%]'
        )}
      >
        {isUser ? (
          /* User message - file attachments */
          <>
            {attachedFiles && attachedFiles.length > 0 && (
              <div className="flex justify-end mb-1.5">
                <div className="flex flex-col gap-1">
                  {attachedFiles.map((file) => (
                    <div
                      key={file.file_id}
                      className="flex items-center gap-2 px-3 py-2 bg-white rounded-lg border border-slate-200 shadow-sm"
                    >
                      <FileText className="w-4 h-4 text-green-600 flex-shrink-0" />
                      <span className="text-xs text-slate-700 truncate max-w-[200px]">
                        {file.original_filename}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {/* User message - bubble style */}
            <div className="bg-primary-500 text-white rounded-2xl rounded-tr-md px-4 py-3">
            <div className="text-sm leading-relaxed whitespace-pre-wrap">{displayContent}</div>
            {citations && citations.length > 0 && (
              <div className="mt-2 pt-2 border-t border-white/20 flex flex-wrap gap-1">
                {citations.map((c) => (
                  <MessageCitation
                    key={c.citation_id}
                    citationNo={c.citation_no}
                    onClick={() => onCitationClick?.(c.citation_id)}
                    className="!bg-white/25 !text-white hover:!bg-white/35"
                  />
                ))}
              </div>
            )}
          </div>
          </>
        ) : (
          /* AI message - Markdown rendered or error bubble */
          <div>
            {/* 标签行：可信度 + 语音播放 */}
            <div className="flex items-center gap-2 mb-2 flex-wrap">
              {confidence && citations && citations.length > 0 && !isError && (
                <button
                  onClick={() => setShowCitationDetail(true)}
                  className={clsx(
                    'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium border transition-colors',
                    getConfidenceStyle(confidence.level)
                  )}
                >
                  {getConfidenceIcon(confidence.level)}
                  <span>{getConfidenceLabel(confidence.level)}</span>
                  <span className="opacity-70">·</span>
                  <span className="opacity-80">{citations.length}条引用</span>
                </button>
              )}
              {ttsSupported && !isUser && !isError && content && (
                <div className="flex items-center gap-1">
                  <button
                    onClick={handleSpeak}
                    className={clsx(
                      'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium border transition-colors',
                      isSpeaking
                        ? 'bg-primary-50 text-primary-600 border-primary-200 hover:bg-primary-100'
                        : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                    )}
                  >
                    {isSpeaking ? (
                      isPaused ? (
                        <><Play className="w-3 h-3" /><span>继续</span></>
                      ) : (
                        <><Pause className="w-3 h-3" /><span>暂停</span></>
                      )
                    ) : (
                      <><Volume2 className="w-3 h-3" /><span>朗读</span></>
                    )}
                  </button>
                  {isSpeaking && (
                    <button
                      onClick={handleStop}
                      className="inline-flex items-center justify-center w-5 h-5 rounded-full text-[10px] font-medium text-slate-500 hover:text-red-500 hover:bg-red-50 transition-colors"
                      title="停止"
                    >
                      <VolumeX className="w-3 h-3" />
                    </button>
                  )}
                </div>
              )}
            </div>

            {/* 思考过程面板 */}
            {thinkingContent && (
              <ThinkingPanel
                content={thinkingContent}
                isThinking={isThinking || false}
              />
            )}

            {/* 工具调用卡片 */}
            {toolCalls && toolCalls.length > 0 && (
              <div className="mb-3">
                <ToolCallList tools={toolCalls} />
              </div>
            )}

            {/* 勾稽校验结构化结果卡片 */}
            {role === 'assistant' && !isError && (
              <div className="mb-3">
                <ArticulationResult
                  toolCalls={toolCalls}
                  content={content}
                  isLast={isLastMessage}
                />
              </div>
            )}

            {/* 参考资料面板 */}
            {ragResults && ragResults.length > 0 && (
              <RagReference results={ragResults} />
            )}

            {/* 错误消息气泡 */}
            {isError ? (
              <div className="bg-red-50 border border-red-200 rounded-2xl rounded-tl-md px-4 py-3">
                <div className="flex items-start gap-2">
                  <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <div className="text-sm font-medium text-red-800 mb-1">
                      {displayContent}
                    </div>
                    {errorSuggestion && (
                      <div className="text-sm text-red-600 leading-relaxed">
                        {errorSuggestion}
                      </div>
                    )}
                    {errorRetryable && onRetry && (
                      <button
                        onClick={onRetry}
                        className="mt-3 inline-flex items-center gap-1.5 px-3 py-1.5 bg-red-500 hover:bg-red-600 text-white text-xs font-medium rounded-lg transition-colors"
                      >
                        <RefreshCw className="w-3.5 h-3.5" />
                        重新发送
                      </button>
                    )}
                    {errorCode && (
                      <div className="mt-2 text-xs text-red-400">
                        错误码: {errorCode}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              /* 正常消息 - Markdown rendered */
              <div className="text-sm leading-relaxed text-slate-700 markdown-content">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    p: ({ children }) => <p className="mb-3 last:mb-0 leading-relaxed">{children}</p>,
                    h1: ({ children }) => <h1 className="text-lg font-bold mb-3 mt-5 first:mt-0 text-slate-900">{children}</h1>,
                    h2: ({ children }) => <h2 className="text-base sm:text-[17px] font-bold mb-2.5 mt-5 first:mt-0 text-slate-900 leading-snug">{children}</h2>,
                    h3: ({ children }) => <h3 className="text-[15px] font-bold mb-2 mt-4 first:mt-0 text-slate-800 leading-snug">{children}</h3>,
                    h4: ({ children }) => <h4 className="text-sm font-semibold mb-2 mt-3 first:mt-0 text-slate-800">{children}</h4>,
                    ul: ({ children }) => <ul className="list-disc pl-5 mb-3 space-y-1.5 marker:text-primary-400">{children}</ul>,
                    ol: ({ children }) => <ol className="list-decimal pl-5 mb-3 space-y-1.5 marker:text-slate-400">{children}</ol>,
                    li: ({ children }) => <li className="text-sm leading-relaxed pl-1 marker:font-semibold">{children}</li>,
                    strong: ({ children }) => <strong className="font-semibold text-slate-900">{children}</strong>,
                    em: ({ children }) => <em className="italic text-slate-700">{children}</em>,
                    code: ({ className, children }) => {
                      const isInline = !className;
                      if (isInline) {
                        return <code className="bg-slate-100 px-1.5 py-0.5 rounded text-xs font-mono text-primary-700">{children}</code>;
                      }
                      return (
                        <pre className="bg-slate-800 text-slate-100 p-3 rounded-lg overflow-x-auto text-xs my-3">
                          <code className="font-mono">{children}</code>
                        </pre>
                      );
                    },
                    blockquote: ({ children }) => (
                      <blockquote className="border-l-4 border-primary-300 pl-4 py-1 my-3 text-slate-600 bg-primary-50/50 rounded-r">
                        {children}
                      </blockquote>
                    ),
                    a: ({ href, children }) => (
                      <a href={href} target="_blank" rel="noopener noreferrer" className="text-primary-600 hover:text-primary-700 underline">
                        {children}
                      </a>
                    ),
                    table: ({ children }) => (
                      <div className="overflow-x-auto my-3">
                        <table className="min-w-full border-collapse border border-slate-200 text-sm">
                          {children}
                        </table>
                      </div>
                    ),
                    thead: ({ children }) => <thead className="bg-slate-50">{children}</thead>,
                    th: ({ children }) => <th className="border border-slate-200 px-3 py-2 text-left font-semibold">{children}</th>,
                    td: ({ children }) => <td className="border border-slate-200 px-3 py-2">{children}</td>,
                  }}
                >
                  {displayContent}
                </ReactMarkdown>
              </div>
            )}
            {citations && citations.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {citations.map((c) => (
                  <MessageCitation
                    key={c.citation_id}
                    citationNo={c.citation_no}
                    onClick={() => onCitationClick?.(c.citation_id)}
                  />
                ))}
              </div>
            )}

            {/* 建议操作按钮 */}
            {suggestedActions && suggestedActions.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {suggestedActions.map((action) => (
                  <button
                    key={action.id}
                    onClick={() => onActionClick?.(action)}
                    className={clsx(
                      'inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 min-h-10',
                      action.variant === 'primary'
                        ? 'bg-primary-500 text-white hover:bg-primary-600 shadow-sm hover:shadow'
                        : 'bg-white text-primary-600 border border-primary-200 hover:bg-primary-50'
                    )}
                  >
                    {getActionIcon(action.icon)}
                    <span>{action.label}</span>
                  </button>
                ))}
              </div>
            )}

            {/* 操作小组件 + 元信息 + 相关快捷问题（仅在完整回答时展示） */}
            {!isError && !isStreaming && (
              <MessageActions
                copied={copied}
                onCopy={handleCopy}
                isLastMessage={!!isLastMessage}
                onRegenerate={onRegenerate}
                onDelete={onDelete}
                onFollowUp={onFollowUp}
                displayMetadata={displayMetadata}
              />
            )}

            {/* 与当前回答相关的快捷问题 */}
            {!isError && relatedQuestions && relatedQuestions.length > 0 && (
              <div className="mt-4 flex flex-col gap-2.5">
                {relatedQuestions.map((q) => (
                  <button
                    key={q.id}
                    onClick={() => onQuestionClick?.(q.text)}
                    className="group self-start max-w-full inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-slate-200 text-sm text-slate-700 hover:border-primary-300 hover:bg-primary-50/60 hover:text-primary-700 transition-all duration-150 active:scale-[0.98] shadow-sm"
                  >
                    <MessageSquarePlus className="w-4 h-4 text-slate-300 group-hover:text-primary-400 flex-shrink-0 transition-colors" />
                    <span className="text-left font-medium leading-snug">{q.text}</span>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Timestamp */}
        <div
          className={clsx(
            'text-xs mt-1.5',
            isUser ? 'text-right text-slate-400' : 'text-left text-slate-400'
          )}
        >
          {formatDateTime(timestamp)}
        </div>
      </div>

      {/* User avatar */}
      {isUser && (
        <div className="flex flex-col items-center flex-shrink-0">
          <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center">
            <User className="w-4 h-4 text-slate-500" />
          </div>
        </div>
      )}

      {/* Citation Detail Modal */}
      {showCitationDetail && citations && citations.length > 0 && (
        <CitationDetail
          citations={citations}
          onClose={() => setShowCitationDetail(false)}
        />
      )}
    </div>
  );
}

interface MessageActionsProps {
  copied: boolean;
  onCopy: () => void;
  isLastMessage: boolean;
  onRegenerate?: () => void;
  onDelete?: () => void;
  onFollowUp?: () => void;
  displayMetadata?: MessageBubbleProps['displayMetadata'];
}

function MessageActions({ copied, onCopy, isLastMessage, onRegenerate, onDelete, onFollowUp, displayMetadata }: MessageActionsProps) {
  const metaParts: string[] = [];
  if (displayMetadata?.response_time_ms != null) {
    const s = (displayMetadata.response_time_ms / 1000).toFixed(1);
    metaParts.push(`${s}s`);
  }
  if (displayMetadata?.tokens_used != null) {
    metaParts.push(`${displayMetadata.tokens_used} Tokens`);
  }

  return (
    <div className="mt-3 flex items-center justify-end gap-3 select-none">
      {metaParts.length > 0 && (
        <div className="text-[11px] text-slate-400 order-1">
          {metaParts.join(' | ')}
        </div>
      )}
      <div className="flex items-center gap-1 order-2">
        <button
          onClick={onCopy}
          title="复制"
          className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
        >
          {copied ? <Check className="w-4 h-4 text-emerald-500" /> : <Copy className="w-4 h-4" />}
        </button>
        <button
          onClick={onFollowUp}
          title="追问"
          className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
        >
          <MessageSquarePlus className="w-4 h-4" />
        </button>
        <button
          onClick={onRegenerate}
          disabled={!isLastMessage}
          title={isLastMessage ? '重新生成' : '仅最后一条可重新生成'}
          className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed disabled:hover:bg-transparent transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
        <button
          onClick={onDelete}
          title="删除"
          className="inline-flex items-center justify-center w-8 h-8 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-50 transition-colors"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

export default MessageBubble;
