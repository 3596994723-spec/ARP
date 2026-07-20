import { useRef, useState, useEffect } from 'react';
import { Send, Paperclip, FileText, Shield, Loader2 } from 'lucide-react';
import clsx from 'clsx';

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  isLoading?: boolean;
  placeholder?: string;
}

function ChatInput({ value, onChange, onSubmit, isLoading, placeholder }: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [isFocused, setIsFocused] = useState(false);

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = 'auto';
    textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
  }, [value]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!value.trim() || isLoading) return;
    onSubmit();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const canSend = value.trim() && !isLoading;

  return (
    <div className="px-6 py-4">
      <div className="max-w-3xl mx-auto">
        <div
          className={clsx(
            'relative rounded-xl border transition-all duration-200 overflow-hidden bg-white',
            isFocused
              ? 'border-primary-300 ring-2 ring-primary-500/10'
              : 'border-slate-200 hover:border-slate-300'
          )}
        >
          {/* Toolbar */}
          <div className="flex items-center gap-1 px-2 py-1 border-b border-slate-100 bg-white">
            <button
              type="button"
              className="p-1.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
              title="添加附件"
            >
              <Paperclip className="w-4 h-4" />
            </button>
            <button
              type="button"
              className="p-1.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
              title="上传审计报告"
            >
              <FileText className="w-4 h-4" />
            </button>
          </div>

          {/* Input area */}
          <form onSubmit={handleSubmit} className="relative">
            <textarea
              ref={textareaRef}
              value={value}
              onChange={(e) => onChange(e.target.value)}
              onKeyDown={handleKeyDown}
              onFocus={() => setIsFocused(true)}
              onBlur={() => setIsFocused(false)}
              placeholder={placeholder || '输入您的问题，按 Enter 发送，Shift+Enter 换行...'}
              rows={1}
              className="w-full px-4 py-3 pr-12 text-sm text-slate-700 bg-transparent resize-none focus:outline-none placeholder:text-slate-400"
              style={{ minHeight: '44px', maxHeight: '160px' }}
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={!canSend}
              className={clsx(
                'absolute right-3 bottom-2.5 w-8 h-8 rounded-lg flex items-center justify-center transition-colors duration-200',
                canSend
                  ? 'bg-primary-500 text-white hover:bg-primary-600'
                  : 'bg-slate-100 text-slate-400 cursor-not-allowed'
              )}
            >
              {isLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
            </button>
          </form>
        </div>

        {/* Footer hint */}
        <div className="flex items-center justify-center gap-1.5 mt-3 text-xs text-slate-400">
          <Shield className="w-3 h-3" />
          <span>AI 生成的内容仅供参考，请结合实际情况判断</span>
        </div>
      </div>
    </div>
  );
}

export default ChatInput;
