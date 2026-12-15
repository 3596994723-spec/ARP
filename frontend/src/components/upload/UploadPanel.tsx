import { useCallback, useRef, useState } from 'react';
import { Upload, FileText, X, CheckCircle2, AlertCircle, Loader2, AlertTriangle, RefreshCw } from 'lucide-react';
import { useUploadStore } from '@/stores/useUploadStore';
import clsx from 'clsx';
import { formatFileSize } from '@/utils/format';

const ACCEPTED_TYPES = ['.xlsx', '.xls', '.csv', '.pdf'];
const ACCEPTED_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel,text/csv,application/pdf,.xlsx,.xls,.csv,.pdf';
const ALLOWED_EXTENSIONS = ['xlsx', 'xls', 'csv', 'pdf'];

const isValidFileType = (file: File): boolean => {
  const ext = file.name.split('.').pop()?.toLowerCase() || '';
  return ALLOWED_EXTENSIONS.includes(ext);
};

function UploadPanel() {
  const {
    files,
    addFiles,
    removeFile,
    startProcessing,
    taskStatus,
    hasFileErrors,
    pendingConfirmations,
    refreshTaskState,
    error,
  } = useUploadStore();
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDragIn = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragOut = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);
      const droppedFiles = Array.from(e.dataTransfer.files);
      const validFiles = droppedFiles.filter(isValidFileType);
      if (validFiles.length < droppedFiles.length) {
        console.warn(`${droppedFiles.length - validFiles.length} 个文件格式不支持，已跳过`);
      }
      if (validFiles.length > 0) {
        // 一次批次只建一个任务，批次内串行上传
        addFiles(validFiles);
      }
    },
    [addFiles]
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const selectedFiles = Array.from(e.target.files || []);
      const validFiles = selectedFiles.filter(isValidFileType);
      if (validFiles.length < selectedFiles.length) {
        console.warn(`${selectedFiles.length - validFiles.length} 个文件格式不支持，已跳过`);
      }
      if (validFiles.length > 0) {
        addFiles(validFiles);
      }
      e.target.value = '';
    },
    [addFiles]
  );

  const handleClick = () => {
    fileInputRef.current?.click();
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'parsed':
        return <CheckCircle2 className="w-4 h-4 text-emerald-500" />;
      case 'failed':
        return <AlertCircle className="w-4 h-4 text-red-500" />;
      case 'parsing':
        return <Loader2 className="w-4 h-4 text-primary-500 animate-spin" />;
      default:
        return <FileText className="w-4 h-4 text-slate-400" />;
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'parsed':
        return '已解析';
      case 'failed':
        return '解析失败';
      case 'parsing':
        return '解析中';
      default:
        return '待解析';
    }
  };

  const canStartProcessing = files.length > 0 && taskStatus !== 'parsing' && taskStatus !== 'analyzing' && taskStatus !== 'generating';
  const hasPendingConfirmations = pendingConfirmations.length > 0;

  const parsedCount = files.filter((f) => f.parse_status === 'parsed').length;
  const failedCount = files.filter((f) => f.parse_status === 'failed').length;
  const hasFailures = failedCount > 0 || hasFileErrors;
  const parseSummary = hasFailures
    ? failedCount > 0 && parsedCount > 0
      ? { text: `部分文件失败（${failedCount}/${files.length}）`, tone: 'warning' as const }
      : failedCount > 0
        ? { text: `全部文件解析失败（${failedCount}/${files.length}）`, tone: 'danger' as const }
        : { text: '部分文件解析异常', tone: 'warning' as const }
    : { text: '全部解析成功', tone: 'success' as const };

  return (
    <div className="space-y-4">
      {/* 待确认冲突：暂停生成并引导处理 */}
      {hasPendingConfirmations && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-amber-800">检测到待确认冲突，报告生成已暂停</p>
              <p className="text-xs text-amber-700 mt-1">请先确认或处理以下冲突，再重新生成报告。</p>
            </div>
            <button
              type="button"
              onClick={() => refreshTaskState()}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-amber-700 bg-white border border-amber-200 rounded-lg hover:bg-amber-50 transition-colors flex-shrink-0"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              刷新状态
            </button>
          </div>
          <ul className="mt-3 space-y-2">
            {pendingConfirmations.map((item, idx) => (
              <li key={`${item.conflict_type}-${idx}`} className="rounded-lg bg-white/80 border border-amber-100 p-3">
                <p className="text-sm font-medium text-slate-800">{item.conflict_type || '待确认冲突'}</p>
                {item.description && (
                  <p className="text-xs text-slate-600 mt-0.5">{item.description}</p>
                )}
                {item.source_statements?.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 mt-2">
                    <span className="text-xs text-slate-400">涉及文件</span>
                    {item.source_statements.map((source) => (
                      <span
                        key={`${source.file_id}-${source.statement_type}`}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-50 border border-slate-200 text-xs text-slate-600"
                      >
                        <FileText className="w-3 h-3 text-slate-400" />
                        {source.file_name}
                        {source.statement_type && (
                          <span className="text-slate-400">· {source.statement_type}</span>
                        )}
                      </span>
                    ))}
                  </div>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 上传区域 */}
      <div
        onClick={handleClick}
        onDragEnter={handleDragIn}
        onDragLeave={handleDragOut}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        data-onboarding="upload-zone"
        className={clsx(
          'relative border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all duration-200',
          isDragging
            ? 'border-primary-400 bg-primary-50/50'
            : 'border-slate-200 hover:border-primary-300 hover:bg-slate-50/50'
        )}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ACCEPTED_MIME}
          onChange={handleFileChange}
          className="hidden"
        />
        <div className="flex flex-col items-center gap-3">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg shadow-primary-500/20">
            <Upload className="w-7 h-7 text-white" />
          </div>
          <div>
            <p className="text-base font-medium text-slate-700">
              拖拽文件到此处，或<span className="text-primary-600">点击上传</span>
            </p>
            <p className="text-sm text-slate-400 mt-1">
              支持 Excel(.xlsx/.xls)、CSV、PDF 格式，最大50MB
            </p>
          </div>
        </div>
      </div>

      {/* 上传失败提示（不静默丢文件） */}
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2">
          <AlertCircle className="w-4 h-4 text-red-500 flex-shrink-0 mt-0.5" />
          <p className="text-xs text-red-600 break-words">{error}</p>
        </div>
      )}

      {/* 文件列表 */}
      {files.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between px-1 gap-2">
            <div className="flex items-center gap-2 flex-wrap min-w-0">
              <span className="text-sm font-medium text-slate-600">
                已上传 {files.length} 个文件
              </span>
              <span
                className={clsx(
                  'inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs font-medium',
                  parseSummary.tone === 'success' && 'bg-emerald-50 text-emerald-700 border-emerald-200',
                  parseSummary.tone === 'warning' && 'bg-amber-50 text-amber-700 border-amber-200',
                  parseSummary.tone === 'danger' && 'bg-red-50 text-red-700 border-red-200'
                )}
              >
                {parseSummary.tone !== 'success' && <AlertCircle className="w-3 h-3" />}
                {parseSummary.text}
              </span>
            </div>
            {canStartProcessing && (
              <button
                onClick={() => startProcessing()}
                disabled={hasPendingConfirmations}
                title={hasPendingConfirmations ? '请先处理待确认冲突' : undefined}
                className={clsx(
                  'px-4 py-1.5 text-sm font-medium text-white rounded-lg transition-colors',
                  hasPendingConfirmations
                    ? 'bg-slate-300 cursor-not-allowed'
                    : 'bg-primary-500 hover:bg-primary-600'
                )}
              >
                开始生成报告
              </button>
            )}
          </div>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {files.map((file) => (
              <div
                key={file.file_id}
                className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg group hover:bg-slate-100 transition-colors"
              >
                <div className="w-10 h-10 rounded-lg bg-white border border-slate-200 flex items-center justify-center flex-shrink-0">
                  {getStatusIcon(file.parse_status)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-700 truncate">
                    {file.original_filename}
                  </p>
                  <div className="flex items-center gap-2 mt-0.5 flex-wrap">
                    <span className="text-xs text-slate-400">
                      {formatFileSize(file.file_size)}
                    </span>
                    <span className="text-xs text-slate-300">•</span>
                    <span
                      className={clsx(
                        'text-xs',
                        file.parse_status === 'failed'
                          ? 'text-red-500 font-medium'
                          : file.parse_status === 'parsed'
                            ? 'text-emerald-600'
                            : 'text-slate-500'
                      )}
                    >
                      {getStatusText(file.parse_status)}
                    </span>
                    {file.sheet_count !== null && file.sheet_count !== undefined && (
                      <>
                        <span className="text-xs text-slate-300">•</span>
                        <span className="text-xs text-slate-500">{file.sheet_count} 个工作表</span>
                      </>
                    )}
                    {file.parse_confidence !== null && file.parse_confidence !== undefined && (
                      <>
                        <span className="text-xs text-slate-300">•</span>
                        <span className="text-xs text-emerald-600">
                          置信度 {file.parse_confidence.toFixed(1)}%
                        </span>
                      </>
                    )}
                  </div>
                  {file.parse_status === 'failed' && file.parse_error && (
                    <p className="text-xs text-red-500 mt-1 break-words" title={file.parse_error}>
                      {file.parse_error}
                    </p>
                  )}
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    removeFile(file.file_id);
                  }}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default UploadPanel;
