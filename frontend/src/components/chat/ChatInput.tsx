import { useRef, useState, useEffect, useCallback } from 'react';
import { Send, Paperclip, FileText, Shield, Loader2, X, CheckCircle2, AlertCircle, Play, FileSearch, XCircle, Mic, MicOff, Image as ImageIcon, Eye, Quote } from 'lucide-react';
import clsx from 'clsx';
import { useUploadStore } from '@/stores/useUploadStore';
import { useReportStore } from '@/stores/useReportStore';
import { formatFileSize, unescapeText } from '@/utils/format';
import Modal from '@/components/common/Modal';
import Button from '@/components/common/Button';
import { useSpeechRecognition } from '@/hooks/useSpeechRecognition';
import { useOcr } from '@/hooks/useOcr';
import type { ReportItem } from '@/types';

const ACCEPTED_TYPES = '.pdf,.docx,.doc,.xlsx,.xls,.csv,.jpg,.jpeg,.png';

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (taskId?: number) => void;
  isLoading?: boolean;
  placeholder?: string;
  onUploadComplete?: (taskId: number) => void;
  mode?: 'chat' | 'upload';
  quote?: string | null;
  onClearQuote?: () => void;
}

function ChatInput({ value, onChange, onSubmit, isLoading, placeholder, onUploadComplete, mode = 'chat', quote, onClearQuote }: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isFocused, setIsFocused] = useState(false);
  const [reportPickerOpen, setReportPickerOpen] = useState(false);
  const [reportSearchQuery, setReportSearchQuery] = useState('');
  const [referencedReports, setReferencedReports] = useState<ReportItem[]>([]);

  const { files, addFile, removeFile, startProcessing, currentTaskId, loading: uploadLoading, taskStatus } = useUploadStore();
  const { reportList, fetchReportList, listLoading } = useReportStore();

  const { isRecognizing: ocrRecognizing, progress: ocrProgress, recognizedText, recognizeImage, error: ocrError } = useOcr({
    lang: 'chi_sim+eng',
  });

  const [ocrImages, setOcrImages] = useState<Array<{ id: string; name: string; preview: string; text: string; status: 'pending' | 'recognizing' | 'done' | 'error'; progress: number }>>([]);
  const [showOcrResult, setShowOcrResult] = useState(false);
  const [currentOcrImage, setCurrentOcrImage] = useState<string | null>(null);

  const {
    isListening,
    transcript,
    interimTranscript,
    isSupported: speechSupported,
    startListening,
    stopListening,
    error: speechError,
  } = useSpeechRecognition({
    lang: 'zh-CN',
    continuous: true,
    interimResults: true,
    onResult: (text, isFinal) => {
      if (isFinal && text) {
        onChange(value ? value + text : text);
      }
    },
  });

  const handleToggleVoice = () => {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = 'auto';
    textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
  }, [value]);

  // 打开报告选择器时获取报告列表
  useEffect(() => {
    if (reportPickerOpen) {
      fetchReportList({ page: 1 });
    }
  }, [reportPickerOpen, fetchReportList]);

  const isSubmittingRef = useRef(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmittingRef.current) return;
    if (!value.trim() || isLoading) return;
    
    isSubmittingRef.current = true;
    
    // 对话模式下，只要有关联任务就传递 taskId（无论文件是否还在列表中）
    const taskId = mode === 'chat' && currentTaskId ? currentTaskId : undefined;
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
        if (file.type.startsWith('image/')) {
          const imageId = `img_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
          const preview = URL.createObjectURL(file);
          
          setOcrImages(prev => [...prev, {
            id: imageId,
            name: file.name,
            preview,
            text: '',
            status: 'pending',
            progress: 0,
          }]);

          setOcrImages(prev => prev.map(img =>
            img.id === imageId ? { ...img, status: 'recognizing' as const } : img
          ));

          try {
            const text = await recognizeImage(file);
            setOcrImages(prev => prev.map(img =>
              img.id === imageId ? { ...img, text, status: 'done' as const, progress: 100 } : img
            ));
          } catch (err) {
            setOcrImages(prev => prev.map(img =>
              img.id === imageId ? { ...img, status: 'error' as const } : img
            ));
          }
        } else {
          await addFile(file);
        }
      }
      e.target.value = '';
    },
    [addFile, recognizeImage]
  );

  const handleInsertOcrText = (text: string) => {
    const insertText = text ? `\n${text}\n` : '';
    onChange(value ? value + insertText : text);
  };

  const handleInsertAllOcrText = () => {
    const allText = ocrImages
      .filter(img => img.status === 'done' && img.text)
      .map(img => `【${img.name}】\n${img.text}`)
      .join('\n\n');
    if (allText) {
      onChange(value ? value + '\n' + allText : allText);
    }
  };

  const handleRemoveOcrImage = (id: string) => {
    setOcrImages(prev => {
      const img = prev.find(i => i.id === id);
      if (img?.preview) {
        URL.revokeObjectURL(img.preview);
      }
      return prev.filter(i => i.id !== id);
    });
  };

  const handleOpenFilePicker = () => {
    fileInputRef.current?.click();
  };

  const handleStartAnalysis = async () => {
    if (!currentTaskId) return;
    await startProcessing();
    onUploadComplete?.(currentTaskId);
  };

  // 打开报告选择器
  const handleOpenReportPicker = () => {
    setReportSearchQuery('');
    setReportPickerOpen(true);
  };

  // 引用选中的报告
  const handleReferenceReport = (report: ReportItem) => {
    const alreadyReferenced = referencedReports.some((r) => r.report_id === report.report_id);
    if (!alreadyReferenced) {
      setReferencedReports([...referencedReports, report]);
    }
    setReportPickerOpen(false);
  };

  // 移除引用的报告
  const handleRemoveReferencedReport = (reportId: number) => {
    setReferencedReports(referencedReports.filter((r) => r.report_id !== reportId));
  };

  // 过滤报告列表
  const filteredReports = reportList.filter((r) =>
    r.report_title.toLowerCase().includes(reportSearchQuery.toLowerCase())
  );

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
              title="上传本地附件（支持 PDF、Excel、Word、图片等）"
            >
              {uploadLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Paperclip className="w-4 h-4" />
              )}
            </button>
            <button
              type="button"
              onClick={handleOpenReportPicker}
              className="p-2.5 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors min-w-10 min-h-10 flex items-center justify-center"
              title="引用当前网页报告（从报告列表选择已有报告）"
            >
              <FileText className="w-4 h-4" />
            </button>
            {speechSupported && (
              <button
                type="button"
                onClick={handleToggleVoice}
                disabled={isLoading}
                className={clsx(
                  'p-2.5 rounded-md transition-colors min-w-10 min-h-10 flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed',
                  isListening
                    ? 'text-red-500 bg-red-50 hover:bg-red-100'
                    : 'text-slate-400 hover:text-slate-600 hover:bg-slate-50'
                )}
                title={isListening ? '停止语音输入' : '语音输入（普通话）'}
              >
                {isListening ? (
                  <div className="relative">
                    <Mic className="w-4 h-4 animate-pulse" />
                    <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-red-500 rounded-full animate-ping" />
                  </div>
                ) : (
                  <Mic className="w-4 h-4" />
                )}
              </button>
            )}
          </div>

          {/* Uploaded files list */}
          {(hasFiles || referencedReports.length > 0 || ocrImages.length > 0) && (
            <div className="px-3 py-2 border-b border-slate-100 bg-slate-50/50">
              {/* OCR 图片识别结果 */}
              {ocrImages.length > 0 && (
                <div className={hasFiles || referencedReports.length > 0 ? 'mb-2 pb-2 border-b border-slate-200/60' : ''}>
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-[11px] font-medium text-slate-500 flex items-center gap-1">
                      <ImageIcon className="w-3 h-3" />
                      图片识别
                    </span>
                    {ocrImages.some(img => img.status === 'done' && img.text) && (
                      <button
                        type="button"
                        onClick={handleInsertAllOcrText}
                        className="text-[11px] text-primary-600 hover:text-primary-700 font-medium"
                      >
                        全部插入
                      </button>
                    )}
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {ocrImages.map((img) => (
                      <div
                        key={img.id}
                        className="relative group bg-white rounded-lg border border-slate-200 overflow-hidden"
                      >
                        <div className="aspect-video bg-slate-100 relative overflow-hidden">
                          <img
                            src={img.preview}
                            alt={img.name}
                            className="w-full h-full object-cover"
                          />
                          {img.status === 'recognizing' && (
                            <div className="absolute inset-0 bg-black/40 flex flex-col items-center justify-center">
                              <Loader2 className="w-5 h-5 text-white animate-spin mb-1" />
                              <span className="text-[10px] text-white">{img.progress}%</span>
                            </div>
                          )}
                          {img.status === 'error' && (
                            <div className="absolute inset-0 bg-red-500/20 flex items-center justify-center">
                              <AlertCircle className="w-5 h-5 text-red-500" />
                            </div>
                          )}
                        </div>
                        <div className="p-1.5">
                          <p className="text-[10px] text-slate-600 truncate">{img.name}</p>
                          <div className="flex items-center gap-1 mt-1">
                            {img.status === 'done' && img.text && (
                              <>
                                <button
                                  type="button"
                                  onClick={() => handleInsertOcrText(img.text)}
                                  className="flex-1 text-[10px] px-1.5 py-0.5 bg-primary-50 text-primary-600 rounded hover:bg-primary-100 transition-colors"
                                >
                                  插入文字
                                </button>
                                <button
                                  type="button"
                                  onClick={() => { setCurrentOcrImage(img.text); setShowOcrResult(true); }}
                                  className="p-0.5 text-slate-400 hover:text-slate-600 rounded"
                                  title="查看识别结果"
                                >
                                  <Eye className="w-3 h-3" />
                                </button>
                              </>
                            )}
                            {img.status === 'error' && (
                              <span className="text-[10px] text-red-500">识别失败</span>
                            )}
                            {img.status === 'recognizing' && (
                              <span className="text-[10px] text-primary-500">识别中...</span>
                            )}
                            <button
                              type="button"
                              onClick={() => handleRemoveOcrImage(img.id)}
                              className="p-0.5 text-slate-300 hover:text-red-500 rounded ml-auto"
                              title="移除"
                            >
                              <X className="w-3 h-3" />
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 上传的本地文件 */}
              {hasFiles && (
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
                      <span className="text-[10px] text-primary-500 bg-primary-50 px-1.5 py-0.5 rounded flex-shrink-0">本地</span>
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
              )}

              {/* 引用的报告 */}
              {referencedReports.length > 0 && (
                <div className={hasFiles ? 'mt-2 pt-2 border-t border-slate-200/60 space-y-1.5' : 'space-y-1.5'}>
                  {referencedReports.map((report) => (
                    <div
                      key={report.report_id}
                      className="flex items-center gap-2 p-2 bg-white rounded-lg border border-emerald-100 group"
                    >
                      <div className="w-8 h-8 rounded-md bg-emerald-50 border border-emerald-100 flex items-center justify-center flex-shrink-0">
                        <FileText className="w-4 h-4 text-emerald-500" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-medium text-slate-700 truncate">
                          {report.report_title}
                        </p>
                        <p className="text-[11px] text-slate-400">
                          {report.report_type_name} · {report.chapter_count || 0} 章节
                        </p>
                      </div>
                      <span className="text-[10px] text-emerald-600 bg-emerald-50 px-1.5 py-0.5 rounded flex-shrink-0">引用</span>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleRemoveReferencedReport(report.report_id);
                        }}
                        className="p-1 rounded-md text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                        title="移除引用"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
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
            {/* 语音识别状态 */}
            {(isListening || speechError) && (
              <div className={clsx(
                'px-3 md:px-4 pt-3 pb-1 flex items-center gap-2 text-xs',
                speechError ? 'text-red-600 bg-red-50/50' : 'text-red-500 bg-red-50/30'
              )}>
                {speechError ? (
                  <>
                    <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
                    <span>{speechError}</span>
                  </>
                ) : (
                  <>
                    <div className="flex items-center gap-1">
                      <span className="w-1.5 h-1.5 bg-red-500 rounded-full animate-pulse" />
                      <span className="w-1.5 h-1.5 bg-red-500 rounded-full animate-pulse" style={{ animationDelay: '0.2s' }} />
                      <span className="w-1.5 h-1.5 bg-red-500 rounded-full animate-pulse" style={{ animationDelay: '0.4s' }} />
                    </div>
                    <span>正在聆听中</span>
                    {interimTranscript && (
                      <span className="text-slate-500 truncate flex-1">
                        {interimTranscript}
                      </span>
                    )}
                  </>
                )}
              </div>
            )}
            {/* 追问引用条：显示被追问答内容 */}
            {quote && (
              <div className="flex items-start gap-2 px-3 md:px-4 pt-3 pb-1.5">
                <div className="flex-1 flex items-start gap-2 px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg min-w-0">
                  <Quote className="w-3.5 h-3.5 text-slate-300 flex-shrink-0 mt-0.5" />
                  <p className="text-xs text-slate-500 leading-relaxed truncate">
                    {unescapeText(quote)}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={onClearQuote}
                  title="清除引用"
                  className="flex-shrink-0 p-1.5 rounded-md text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}
            <textarea
              ref={textareaRef}
              id="chat-input"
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

      {/* 引用报告选择弹窗 */}
      <Modal
        open={reportPickerOpen}
        onClose={() => setReportPickerOpen(false)}
        title="选择要引用的报告"
        size="lg"
      >
        <div className="space-y-4">
          {/* 搜索框 */}
          <div className="relative">
            <FileSearch className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={reportSearchQuery}
              onChange={(e) => setReportSearchQuery(e.target.value)}
              placeholder="搜索报告名称..."
              className="w-full pl-9 pr-3 py-2.5 text-sm bg-white border border-slate-200 rounded-lg focus:outline-none focus:border-primary-300 focus:ring-2 focus:ring-primary-500/10 transition-all"
              autoFocus
            />
          </div>

          {/* 报告列表 */}
          <div className="max-h-96 overflow-y-auto -mx-2 px-2">
            {listLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="w-6 h-6 text-primary-500 animate-spin" />
              </div>
            ) : filteredReports.length === 0 ? (
              <div className="text-center py-12">
                <XCircle className="w-10 h-10 text-slate-300 mx-auto mb-3" />
                <p className="text-sm text-slate-500">暂无可用的报告</p>
                <p className="text-xs text-slate-400 mt-1">请先生成分析报告</p>
              </div>
            ) : (
              <div className="space-y-2">
                {filteredReports.map((report) => {
                  const isReferenced = referencedReports.some((r) => r.report_id === report.report_id);
                  return (
                    <div
                      key={report.report_id}
                      onClick={() => !isReferenced && handleReferenceReport(report)}
                      className={clsx(
                        'w-full p-3 rounded-lg border text-left transition-all duration-150',
                        isReferenced
                          ? 'bg-emerald-50 border-emerald-200 cursor-default'
                          : 'bg-white border-slate-200 hover:border-primary-300 hover:bg-primary-50/50 cursor-pointer'
                      )}
                    >
                      <div className="flex items-start gap-3">
                        <div className={clsx(
                          'w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0',
                          isReferenced ? 'bg-emerald-100' : 'bg-slate-50'
                        )}>
                          <FileText className={clsx(
                            'w-4.5 h-4.5',
                            isReferenced ? 'text-emerald-500' : 'text-slate-400'
                          )} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className={clsx(
                            'text-sm font-medium truncate',
                            isReferenced ? 'text-emerald-700' : 'text-slate-700'
                          )}>
                            {report.report_title}
                          </p>
                          <p className="text-xs text-slate-400 mt-0.5">
                            {report.report_type_name} · {report.chapter_count || 0} 章节 · {report.metric_count || 0} 指标
                          </p>
                          {report.company_name && (
                            <p className="text-xs text-slate-400 mt-0.5">
                              {report.company_name} {report.report_period || ''}
                            </p>
                          )}
                        </div>
                        {isReferenced ? (
                          <CheckCircle2 className="w-5 h-5 text-emerald-500 flex-shrink-0 mt-1" />
                        ) : (
                          <div className="flex-shrink-0 mt-1">
                            <Button variant="secondary" size="sm" onClick={(e) => { e.stopPropagation(); handleReferenceReport(report); }}>选择</Button>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </Modal>

      {/* OCR 识别结果弹窗 */}
      <Modal
        open={showOcrResult}
        onClose={() => setShowOcrResult(false)}
        title="图片识别结果"
        size="lg"
      >
        <div className="space-y-3">
          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 max-h-96 overflow-y-auto">
            <pre className="text-sm text-slate-700 whitespace-pre-wrap font-sans leading-relaxed">
              {currentOcrImage || '暂无识别结果'}
            </pre>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" size="sm" onClick={() => setShowOcrResult(false)}>
              关闭
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                if (currentOcrImage) {
                  handleInsertOcrText(currentOcrImage);
                }
                setShowOcrResult(false);
              }}
            >
              插入到输入框
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default ChatInput;
