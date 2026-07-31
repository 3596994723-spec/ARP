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
  showCheckbox?: boolean;
  selected?: boolean;
  onSelectChange?: (selected: boolean) => void;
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

function ConflictCard({ conflict, onClick, onChapterClick, isHighlighted, relatedChapterNo, relatedChapterTitle, showCheckbox, selected, onSelectChange }: ConflictCardProps) {
  // 数据安全检查
  if (!conflict) {
    return (
      <div className="bg-white rounded-card border border-slate-200 p-4 sm:p-5 animate-pulse">
        <div className="flex items-start gap-3 mb-3">
          <div className="w-10 h-10 rounded-lg bg-slate-100 flex-shrink-0"></div>
          <div className="flex-1">
            <div className="h-4 bg-slate-100 rounded w-3/4 mb-2"></div>
            <div className="h-3 bg-slate-100 rounded w-1/2"></div>
          </div>
        </div>
        <div className="h-3 bg-slate-100 rounded w-full mb-2"></div>
        <div className="h-3 bg-slate-100 rounded w-5/6 mb-4"></div>
        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="h-16 bg-slate-100 rounded-lg"></div>
          <div className="h-16 bg-slate-100 rounded-lg"></div>
        </div>
      </div>
    );
  }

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

  const severity = (conflict.severity as keyof typeof severityConfig) || 'low';
  const config = severityConfig[severity] || severityConfig.low;
  const Icon = config.icon;
  const isResolved = conflict.status === 'resolved';

  // 获取关联章节信息
  const chapterInfo = relatedChapterNo && relatedChapterTitle
    ? { chapterNo: relatedChapterNo, title: relatedChapterTitle }
    : CONFLICT_TO_CHAPTER[conflict.conflict_type];

  // 安全获取数据
  const conflictTypeName = conflict.conflict_type_name || conflict.conflict_type || '未知类型';
  const metricName = conflict.metric_name || '--';
  const description = conflict.description || '';
  const sourceA = conflict.statement_source_a || '来源A';
  const sourceB = conflict.check_type_name || '来源B';
  const valueA = conflict.value_a_display ?? '--';
  const valueB = conflict.value_b_display ?? '--';
  const differenceRatio = Number(conflict.difference_ratio) || 0;

  return (
    <div
      onClick={onClick}
      className={clsx(
        'bg-white rounded-card border shadow-card p-4 sm:p-5 transition-all duration-200 cursor-pointer group active:scale-[0.99]',
        !isResolved && 'hover:shadow-card-hover hover:-translate-y-0.5',
        isResolved && 'opacity-60',
        isHighlighted
          ? 'border-primary-300 ring-2 ring-primary-200 shadow-primary-100/50'
          : selected
            ? 'border-blue-400 ring-2 ring-blue-200 bg-blue-50/30'
            : isResolved
              ? 'border-slate-200'
              : 'border-slate-200 hover:border-slate-300'
      )}
    >
      {/* Header */}
      <div className="flex items-start gap-3 mb-3">
        {showCheckbox && (
          <label
            onClick={(e) => {
              e.stopPropagation();
            }}
            className="flex-shrink-0 pt-1 cursor-pointer p-1 -m-1 rounded hover:bg-slate-100 transition-colors"
          >
            <input
              type="checkbox"
              checked={selected}
              onChange={(e) => {
                e.stopPropagation();
                onSelectChange?.(e.target.checked);
              }}
              className="w-4 h-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
            />
          </label>
        )}
        <div className={clsx('w-9 h-9 sm:w-10 sm:h-10 rounded-lg flex items-center justify-center flex-shrink-0', config.bg, config.color)}>
          <Icon className="w-4 h-4 sm:w-5 sm:h-5" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-medium text-slate-900 truncate text-sm sm:text-base">{conflictTypeName}</h4>
            {isResolved && (
              <Badge variant="success" dot size="sm">
                已解决
              </Badge>
            )}
            <Badge variant={config.badgeVariant} dot size="sm">
              {config.label}
            </Badge>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5 truncate">{metricName}</p>
        </div>
        <ChevronRight className="w-4 h-4 sm:w-5 sm:h-5 text-slate-300 group-hover:text-primary-500 transition-colors flex-shrink-0" />
      </div>

      {/* Description */}
      <p className="text-xs sm:text-sm text-slate-600 line-clamp-2 mb-3 sm:mb-4">{description}</p>

      {/* Values comparison */}
      <div className="grid grid-cols-2 gap-2 sm:gap-3 mb-3 sm:mb-4">
        <div className="bg-slate-50 rounded-lg p-2.5 sm:p-3">
          <p className="text-[10px] sm:text-xs text-slate-500 mb-0.5">报表来源</p>
          <p className="text-xs sm:text-sm font-medium text-slate-700 truncate">{sourceA}</p>
          <p className="text-base sm:text-lg font-bold text-slate-900 mt-0.5 sm:mt-1 truncate">{valueA}</p>
        </div>
        <div className="bg-slate-50 rounded-lg p-2.5 sm:p-3">
          <p className="text-[10px] sm:text-xs text-slate-500 mb-0.5">勾稽来源</p>
          <p className="text-xs sm:text-sm font-medium text-slate-700 truncate">{sourceB}</p>
          <p className="text-base sm:text-lg font-bold text-slate-900 mt-0.5 sm:mt-1 truncate">{valueB}</p>
        </div>
      </div>

      {/* Diff and Chapter Link */}
      <div className="flex items-center justify-between pt-2.5 sm:pt-3 border-t border-slate-100">
        <div className="flex items-center gap-1.5 sm:gap-2">
          <FileText className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-slate-400" />
          <span className="text-[10px] sm:text-xs text-slate-500">差异率</span>
          <span className={clsx('text-xs sm:text-sm font-semibold', config.color)}>
            {(differenceRatio * 100).toFixed(2)}%
          </span>
        </div>
        <div className="flex items-center gap-2 sm:gap-3">
          {/* 关联章节 */}
          {chapterInfo && onChapterClick && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onChapterClick(chapterInfo.chapterNo);
              }}
              className="hidden sm:flex items-center gap-1 text-xs text-primary-500 hover:text-primary-700 hover:bg-primary-50 px-2 py-1 rounded-md transition-colors min-w-0"
              title={`跳转到报告第${chapterInfo.chapterNo}章：${chapterInfo.title}`}
            >
              <BookOpen className="w-3.5 h-3.5 flex-shrink-0" />
              <span className="truncate">第{chapterInfo.chapterNo}章</span>
            </button>
          )}
          <div className="flex items-center gap-1 text-[10px] sm:text-xs text-slate-400 group-hover:text-primary-500 transition-colors">
            <Eye className="w-3.5 h-3.5 flex-shrink-0" />
            <span className="hidden sm:inline">查看详情</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ConflictCard;
