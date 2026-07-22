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

  const isSubmittingRef = useRef(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmittingRef.current) return;
    if (!value.trim() || isLoading) return;
    
    isSubmittingRef.current = true;
    onSubmit();
    
    setTimeout(() => {
      isSubmittingRef.current = false;
    }, 100);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      e.stopPropagation();
      handleSubmit(e);
    }
  };

  const canSend = value.trim() && !isLoading;

  return (
    <div className="px-3 md:px-6 py-3 md:py-4">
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
              className="p-2.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors min-w-10 min-h-10 flex items-center justify-center"
              title="添加附件"
            >
              <Paperclip className="w-4 h-4" />
            </button>
            <button
              type="button"
              className="p-2.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors min-w-10 min-h-10 flex items-center justify-center"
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
              className="w-full px-3 md:px-4 py-3 pr-14 text-sm text-slate-700 bg-transparent resize-none focus:outline-none placeholder:text-slate-400"
              style={{ minHeight: '44px', maxHeight: '160px' }}
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={!canSend}
              className={clsx(
                'absolute right-2.5 bottom-2.5 w-10 h-10 rounded-lg flex items-center justify-center transition-colors duration-200',
                canSend
                  ? 'bg-primary-500 text-white hover:bg-primary-600'
                  : 'bg-slate-100 text-slate-400 cursor-not-allowed'
              )}
            >
              {isLoading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Send className="w-5 h-5" />
              )}
            </button>
          </form>
        </div>

        {/* Footer hint */}
        <div className="flex items-center justify-center gap-1.5 mt-2 md:mt-3 text-xs text-slate-400 px-2 text-center">
          <Shield className="w-3 h-3 flex-shrink-0" />
          <span className="hidden sm:inline">AI 生成的内容仅供参考，请结合实际情况判断</span>
          <span className="sm:hidden">AI 内容仅供参考</span>
        </div>
      </div>
    </div>
  );
}

export default ChatInput;
