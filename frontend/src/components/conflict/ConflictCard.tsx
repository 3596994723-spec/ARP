import { AlertTriangle, CheckCircle, XCircle, FileText, ChevronRight, Eye } from 'lucide-react';
import clsx from 'clsx';
import type { ConflictItem } from '@/types';
import Badge from '@/components/common/Badge';

interface ConflictCardProps {
  conflict: ConflictItem;
  onClick?: () => void;
}

function ConflictCard({ conflict, onClick }: ConflictCardProps) {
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

  return (
    <div
      onClick={onClick}
      className={clsx(
        'bg-white rounded-card border border-slate-200 shadow-card p-5 transition-all duration-200 cursor-pointer hover:shadow-card-hover hover:-translate-y-0.5 hover:border-slate-300 group'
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

      {/* Diff */}
      <div className="flex items-center justify-between pt-3 border-t border-slate-100">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-slate-400" />
          <span className="text-xs text-slate-500">差异率</span>
          <span className={clsx('text-sm font-semibold', config.color)}>
            {(conflict.difference_ratio * 100).toFixed(2)}%
          </span>
        </div>
        <div className="flex items-center gap-1 text-xs text-slate-400 group-hover:text-primary-500 transition-colors">
          <Eye className="w-3.5 h-3.5" />
          <span>查看详情</span>
        </div>
      </div>
    </div>
  );
}

export default ConflictCard;
