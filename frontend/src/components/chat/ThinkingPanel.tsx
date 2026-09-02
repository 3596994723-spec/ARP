import { useEffect, useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import clsx from 'clsx';
import { normalizeMarkdown } from '@/utils/format';

interface ThinkingPanelProps {
  content: string;
  isThinking: boolean;
  defaultOpen?: boolean;
}

function ThinkingPanel({ content, isThinking, defaultOpen = true }: ThinkingPanelProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  // 思考完成后自动收起，减少正文区域的视觉噪音（思考中保持展开展示进度）
  useEffect(() => {
    if (!isThinking) {
      setIsOpen(false);
    }
  }, [isThinking]);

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
        <span className="flex items-center gap-1.5">
          <span className="text-base">{isThinking ? '🤔' : '💡'}</span>
          <span className="text-slate-600">{title}</span>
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
                {normalizeMarkdown(content)}
              </ReactMarkdown>
              {/* 打字机光标效果：仅在思考中且内容不为空时显示 */}
              {isThinking && (
                <span className="inline-block w-0.5 h-3 bg-slate-400 ml-0.5 align-middle animate-pulse" />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default ThinkingPanel;
