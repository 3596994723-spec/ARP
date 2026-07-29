import { useCallback, useRef, useState } from 'react';
import { Upload, FileText, X, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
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
  const { files, addFile, removeFile, startProcessing, taskStatus } = useUploadStore();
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
      validFiles.forEach((file) => addFile(file));
    },
    [addFile]
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const selectedFiles = Array.from(e.target.files || []);
      const validFiles = selectedFiles.filter(isValidFileType);
      if (validFiles.length < selectedFiles.length) {
        console.warn(`${selectedFiles.length - validFiles.length} 个文件格式不支持，已跳过`);
      }
      validFiles.forEach((file) => addFile(file));
      e.target.value = '';
    },
    [addFile]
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

  return (
    <div className="space-y-4">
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

      {/* 文件列表 */}
      {files.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between px-1">
            <span className="text-sm font-medium text-slate-600">
              已上传 {files.length} 个文件
            </span>
            {canStartProcessing && (
              <button
                onClick={() => startProcessing()}
                className="px-4 py-1.5 text-sm font-medium text-white bg-primary-500 rounded-lg hover:bg-primary-600 transition-colors"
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
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-xs text-slate-400">
                      {formatFileSize(file.file_size)}
                    </span>
                    <span className="text-xs text-slate-300">•</span>
                    <span className="text-xs text-slate-500">{getStatusText(file.parse_status)}</span>
                    {file.parse_confidence !== null && file.parse_confidence !== undefined && (
                      <>
                        <span className="text-xs text-slate-300">•</span>
                        <span className="text-xs text-emerald-600">
                          置信度 {file.parse_confidence.toFixed(1)}%
                        </span>
                      </>
                    )}
                  </div>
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
