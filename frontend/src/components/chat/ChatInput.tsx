import { useRef, useState, useEffect, useCallback } from 'react';
import { Send, Paperclip, FileText, Shield, Loader2, X, CheckCircle2, AlertCircle, Play } from 'lucide-react';
import clsx from 'clsx';
import { useUploadStore } from '@/stores/useUploadStore';
import { formatFileSize } from '@/utils/format';

const ACCEPTED_TYPES = '.pdf,.docx,.doc,.xlsx,.xls,.csv,.jpg,.jpeg,.png';

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (taskId?: number) => void;
  isLoading?: boolean;
  placeholder?: string;
  onUploadComplete?: (taskId: number) => void;
  mode?: 'chat' | 'upload';
}

function ChatInput({ value, onChange, onSubmit, isLoading, placeholder, onUploadComplete, mode = 'chat' }: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isFocused, setIsFocused] = useState(false);

  const { files, addFile, removeFile, startProcessing, currentTaskId, loading: uploadLoading, taskStatus } = useUploadStore();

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
    
    // 对话模式下，如果有已上传文件，将 taskId 传递出去
    const taskId = mode === 'chat' && currentTaskId && hasFiles ? currentTaskId : undefined;
    onSubmit(taskId);
    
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

  const handleFileChange = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      const selectedFiles = Array.from(e.target.files || []);
      for (const file of selectedFiles) {
        await addFile(file);
      }
      e.target.value = '';
    },
    [addFile]
  );

  const handleOpenFilePicker = () => {
    fileInputRef.current?.click();
  };

  const handleStartAnalysis = async () => {
    if (!currentTaskId) return;
    await startProcessing();
    onUploadComplete?.(currentTaskId);
  };

  const canSend = value.trim() && !isLoading;
  const hasFiles = files.length > 0;
  const canStartAnalysis = mode === 'upload' && hasFiles && taskStatus !== 'parsing' && taskStatus !== 'analyzing' && taskStatus !== 'generating' && taskStatus !== 'uploading';
  const showProcessingStatus = mode === 'upload' && (taskStatus === 'parsing' || taskStatus === 'analyzing' || taskStatus === 'generating');

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'parsed':
      case 'completed':
        return <CheckCircle2 className="w-4 h-4 text-emerald-500" />;
      case 'failed':
        return <AlertCircle className="w-4 h-4 text-red-500" />;
      case 'parsing':
      case 'uploading':
        return <Loader2 className="w-4 h-4 text-primary-500 animate-spin" />;
      default:
        return <FileText className="w-4 h-4 text-slate-400" />;
    }
  };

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
          {/* Hidden file input */}
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept={ACCEPTED_TYPES}
            onChange={handleFileChange}
            className="hidden"
          />

          {/* Toolbar */}
          <div className="flex items-center gap-1 px-2 py-1 border-b border-slate-100 bg-white">
            <button
              type="button"
              onClick={handleOpenFilePicker}
              disabled={uploadLoading}
              className="p-2.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors min-w-10 min-h-10 flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed"
              title="添加附件"
            >
              {uploadLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Paperclip className="w-4 h-4" />
              )}
            </button>
            <button
              type="button"
              onClick={handleOpenFilePicker}
              disabled={uploadLoading}
              className="p-2.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors min-w-10 min-h-10 flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed"
              title="上传审计报告"
            >
              <FileText className="w-4 h-4" />
            </button>
          </div>

          {/* Uploaded files list */}
          {hasFiles && (
            <div className="px-3 py-2 border-b border-slate-100 bg-slate-50/50">
              <div className="space-y-1.5">
                {files.map((file) => (
                  <div
                    key={file.file_id}
                    className="flex items-center gap-2 p-2 bg-white rounded-lg border border-slate-100 group"
                  >
                    <div className="w-8 h-8 rounded-md bg-slate-50 border border-slate-100 flex items-center justify-center flex-shrink-0">
                      {getStatusIcon(file.parse_status)}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-slate-700 truncate">
                        {file.original_filename}
                      </p>
                      <p className="text-[11px] text-slate-400">
                        {formatFileSize(file.file_size)}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        removeFile(file.file_id);
                      }}
                      className="p-1 rounded-md text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                      title="移除文件"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
              {canStartAnalysis && (
                <button
                  type="button"
                  onClick={handleStartAnalysis}
                  className="mt-2 w-full flex items-center justify-center gap-1.5 px-3 py-2 text-xs font-medium text-white bg-primary-500 rounded-lg hover:bg-primary-600 transition-colors"
                >
                  <Play className="w-3.5 h-3.5" />
                  开始分析
                </button>
              )}
              {showProcessingStatus && (
                <div className="mt-2 flex items-center justify-center gap-1.5 px-3 py-2 text-xs text-primary-600 bg-primary-50 rounded-lg">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  正在处理中...
                </div>
              )}
              {mode === 'chat' && hasFiles && !showProcessingStatus && (
                <div className="mt-2 flex items-center justify-center gap-1.5 px-3 py-2 text-xs text-emerald-600 bg-emerald-50 rounded-lg">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  已添加 {files.length} 个附件，输入问题后发送即可分析
                </div>
              )}
            </div>
          )}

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
