import { AlertTriangle, CheckCircle, XCircle, FileText, ChevronRight, Eye, BookOpen } from 'lucide-react';
import clsx from 'clsx';
import type { ConflictItem } from '@/types';
import Badge from '@/components/common/Badge';

interface ConflictCardProps {
  conflict: ConflictItem;
  onClick?: () => void;
  onChapterClick?: (chapterNo: string) => void;
  isHighlighted?: boolean;
  relatedChapterNo?: string;
  relatedChapterTitle?: string;
}

/** 冲突类型到报告章节的映射 */
const CONFLICT_TO_CHAPTER: Record<string, { chapterNo: string; title: string }> = {
  arithmetic: { chapterNo: '9', title: '勾稽校验与风险提示' },
  identity: { chapterNo: '9', title: '勾稽校验与风险提示' },
  cross_table: { chapterNo: '9', title: '勾稽校验与风险提示' },
  cross_statement: { chapterNo: '9', title: '勾稽校验与风险提示' },
  consistency: { chapterNo: '9', title: '勾稽校验与风险提示' },
  validation: { chapterNo: '9', title: '勾稽校验与风险提示' },
};

function ConflictCard({ conflict, onClick, onChapterClick, isHighlighted, relatedChapterNo, relatedChapterTitle }: ConflictCardProps) {
  const severityConfig = {
    high: {
      icon: XCircle,
      color: 'text-red-500',
      bg: 'bg-red-50',
      border: 'border-red-200',
      label: '严重',
      badgeVariant: 'danger' as const,
    },
    medium: {
      icon: AlertTriangle,
      color: 'text-amber-500',
      bg: 'bg-amber-50',
      border: 'border-amber-200',
      label: '中等',
      badgeVariant: 'warning' as const,
    },
    low: {
      icon: CheckCircle,
      color: 'text-blue-500',
      bg: 'bg-blue-50',
      border: 'border-blue-200',
      label: '轻微',
      badgeVariant: 'info' as const,
    },
  };

  const config = severityConfig[conflict.severity as keyof typeof severityConfig] || severityConfig.low;
  const Icon = config.icon;

  // 获取关联章节信息
  const chapterInfo = relatedChapterNo && relatedChapterTitle
    ? { chapterNo: relatedChapterNo, title: relatedChapterTitle }
    : CONFLICT_TO_CHAPTER[conflict.conflict_type];

  return (
    <div
      onClick={onClick}
      className={clsx(
        'bg-white rounded-card border shadow-card p-5 transition-all duration-200 cursor-pointer hover:shadow-card-hover hover:-translate-y-0.5 group',
        isHighlighted
          ? 'border-primary-300 ring-2 ring-primary-200 shadow-primary-100/50'
          : 'border-slate-200 hover:border-slate-300'
      )}
    >
      {/* Header */}
      <div className="flex items-start gap-3 mb-3">
        <div className={clsx('w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0', config.bg, config.color)}>
          <Icon className="w-5 h-5" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h4 className="font-medium text-slate-900 truncate">{conflict.conflict_type_name}</h4>
            <Badge variant={config.badgeVariant} dot>
              {config.label}
            </Badge>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">{conflict.metric_name}</p>
        </div>
        <ChevronRight className="w-5 h-5 text-slate-300 group-hover:text-primary-500 transition-colors flex-shrink-0" />
      </div>

      {/* Description */}
      <p className="text-sm text-slate-600 line-clamp-2 mb-4">{conflict.description}</p>

      {/* Values comparison */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-slate-50 rounded-lg p-3">
          <p className="text-xs text-slate-500 mb-1">报表来源</p>
          <p className="text-sm font-medium text-slate-700">{conflict.statement_source_a}</p>
          <p className="text-base font-bold text-slate-900 mt-1">{conflict.value_a_display}</p>
        </div>
        <div className="bg-slate-50 rounded-lg p-3">
          <p className="text-xs text-slate-500 mb-1">勾稽来源</p>
          <p className="text-sm font-medium text-slate-700">{conflict.check_type_name}</p>
          <p className="text-base font-bold text-slate-900 mt-1">{conflict.value_b_display}</p>
        </div>
      </div>

      {/* Diff and Chapter Link */}
      <div className="flex items-center justify-between pt-3 border-t border-slate-100">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-slate-400" />
          <span className="text-xs text-slate-500">差异率</span>
          <span className={clsx('text-sm font-semibold', config.color)}>
            {(conflict.difference_ratio * 100).toFixed(2)}%
          </span>
        </div>
        <div className="flex items-center gap-3">
          {/* 关联章节 */}
          {chapterInfo && onChapterClick && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onChapterClick(chapterInfo.chapterNo);
              }}
              className="flex items-center gap-1 text-xs text-primary-500 hover:text-primary-700 hover:bg-primary-50 px-2 py-1 rounded-md transition-colors"
              title={`跳转到报告第${chapterInfo.chapterNo}章：${chapterInfo.title}`}
            >
              <BookOpen className="w-3.5 h-3.5" />
              <span>第{chapterInfo.chapterNo}章</span>
            </button>
          )}
          <div className="flex items-center gap-1 text-xs text-slate-400 group-hover:text-primary-500 transition-colors">
            <Eye className="w-3.5 h-3.5" />
            <span>查看详情</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ConflictCard;
