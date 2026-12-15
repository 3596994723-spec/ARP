import { FileText, Calendar, Download, Eye, ChevronRight, Clock, CheckCircle2, AlertCircle, Loader2, FileX, AlertTriangle } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { ReportItem } from '@/types';
import clsx from 'clsx';
import { useUIStore } from '@/stores/useUIStore';
import { formatDate } from '@/utils/format';
import { getValidityMeta, formatCountValue, isSnapshotCounts } from '@/utils/reportValidity';

interface ReportCardProps {
  report: ReportItem;
  onClickPath?: string;
  accent?: 'default' | 'risk';
}

function ReportCard({ report, onClickPath, accent = 'default' }: ReportCardProps) {
  const { showToast } = useUIStore();

  // 兼容多种字段名：report_id / id
  const reportId = report.report_id ?? (report as any).id;
  const detailPath = onClickPath
    ? onClickPath.replace(/\{id\}/g, String(reportId))
    : `/reports/${reportId}`;

  const statusConfig: Record<string, {
    label: string;
    icon: React.ElementType;
    bg: string;
    text: string;
    border: string;
    dot: string;
    iconBg: string;
    cardBorder: string;
  }> = {
    generated: {
      label: '已生成',
      icon: CheckCircle2,
      bg: 'bg-emerald-50',
      text: 'text-emerald-700',
      border: 'border-emerald-200',
      dot: 'bg-emerald-500',
      iconBg: 'from-emerald-400 to-teal-500',
      cardBorder: 'hover:border-emerald-200',
    },
    generating: {
      label: '生成中',
      icon: Loader2,
      bg: 'bg-primary-50',
      text: 'text-primary-700',
      border: 'border-primary-200',
      dot: 'bg-primary-500',
      iconBg: 'from-primary-400 to-accent-500',
      cardBorder: 'hover:border-primary-200',
    },
    draft: {
      label: '草稿',
      icon: FileText,
      bg: 'bg-slate-50',
      text: 'text-slate-600',
      border: 'border-slate-200',
      dot: 'bg-slate-400',
      iconBg: 'from-slate-400 to-slate-500',
      cardBorder: 'hover:border-slate-300',
    },
    failed: {
      label: '生成失败',
      icon: AlertCircle,
      bg: 'bg-red-50',
      text: 'text-red-700',
      border: 'border-red-200',
      dot: 'bg-red-500',
      iconBg: 'from-red-400 to-rose-500',
      cardBorder: 'hover:border-red-200',
    },
    completed: {
      label: '已生成',
      icon: CheckCircle2,
      bg: 'bg-emerald-50',
      text: 'text-emerald-700',
      border: 'border-emerald-200',
      dot: 'bg-emerald-500',
      iconBg: 'from-emerald-400 to-teal-500',
      cardBorder: 'hover:border-emerald-200',
    },
    error: {
      label: '生成失败',
      icon: AlertCircle,
      bg: 'bg-red-50',
      text: 'text-red-700',
      border: 'border-red-200',
      dot: 'bg-red-500',
      iconBg: 'from-red-400 to-rose-500',
      cardBorder: 'hover:border-red-200',
    },
  };

  const status = statusConfig[report.report_status] || statusConfig.draft;
  const StatusIcon = status.icon;
  const validity = getValidityMeta(report.validity_status, report.is_current);

  // accent 配色
  const accentConfig = accent === 'risk'
    ? {
        iconBg: 'from-orange-400 to-red-500',
        cardHoverBorder: 'hover:border-orange-200',
        titleHover: 'group-hover:text-orange-600',
        chevronHover: 'group-hover:text-orange-500',
        statLabels: ['分类', '检测项', '高风险'],
        cardIcon: AlertTriangle,
      }
    : {
        iconBg: status.iconBg,
        cardHoverBorder: status.cardBorder,
        titleHover: 'group-hover:text-primary-600',
        chevronHover: 'group-hover:text-primary-500',
        statLabels: ['章节', '指标', '冲突'],
        cardIcon: FileText,
      };

  const CardIcon = accentConfig.cardIcon;

  // 无有效 ID 时不渲染 Link，避免导航到无效路径
  const hasValidId = reportId != null && reportId !== undefined && String(reportId) !== '';

  const cardContent = (
    <>
      {/* 顶部装饰条 */}
      <div className={clsx('h-1 bg-gradient-to-r', accentConfig.iconBg)} />

      <div className="p-5">
        {/* Header */}
        <div className="flex items-start gap-3 mb-4">
          <div className={clsx(
            'w-12 h-12 rounded-xl bg-gradient-to-br flex items-center justify-center flex-shrink-0 shadow-md transition-transform duration-300 group-hover:scale-110',
            accentConfig.iconBg
          )}>
            <CardIcon className="w-6 h-6 text-white" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <h3 className={clsx('font-semibold text-slate-900 truncate transition-colors', accentConfig.titleHover)}>
                {report.report_title}
              </h3>
              <ChevronRight className={clsx('w-5 h-5 text-slate-300 transition-colors flex-shrink-0 mt-0.5', accentConfig.chevronHover)} />
            </div>
            <p className="text-sm text-slate-500 mt-0.5">{report.report_type_name}</p>
          </div>
        </div>

        {/* Status Badge */}
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <div className={clsx(
            'inline-flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-medium',
            status.bg,
            status.text,
            status.border
          )}>
            <span className={clsx('relative flex h-2 w-2')}>
              <span className={clsx(
                'animate-ping absolute inline-flex h-full w-full rounded-full opacity-75',
                status.dot
              )} />
              <span className={clsx('relative inline-flex rounded-full h-2 w-2', status.dot)} />
            </span>
            {report.report_status === 'generating' && <StatusIcon className="w-3.5 h-3.5 animate-spin" />}
            {report.report_status !== 'generating' && <StatusIcon className="w-3.5 h-3.5" />}
            {status.label}
          </div>
          {validity && (
            <span
              className={clsx(
                'inline-flex items-center gap-1 px-2.5 py-1 rounded-full border text-xs font-medium',
                validity.tone === 'warning'
                  ? 'bg-amber-50 text-amber-700 border-amber-200'
                  : 'bg-slate-50 text-slate-600 border-slate-200'
              )}
            >
              <AlertTriangle className="w-3 h-3" />
              {validity.label}
            </span>
          )}
          {report.read_only && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full border border-slate-200 bg-white text-xs font-medium text-slate-500">
              只读
            </span>
          )}
        </div>

        {/* 失效原因 */}
        {report.invalid_reason && (
          <p className="text-xs text-amber-600 mb-2 line-clamp-2" title={report.invalid_reason}>
            失效原因：{report.invalid_reason}
          </p>
        )}

        {/* Summary */}
        <p className="text-sm text-slate-600 line-clamp-2 mb-2 leading-relaxed">
          {(report as any).company_name || (report as any).source_filename || report.summary || '暂无描述'}
        </p>
        {(report as any).report_period && (
          <p className="text-xs text-slate-400 mb-3">
            <Calendar className="w-3 h-3 inline mr-1" />
            {(report as any).report_period}
          </p>
        )}

        {/* Stats */}
        <div className="grid grid-cols-3 gap-2 mb-4">
          <div className="text-center py-3 bg-gradient-to-b from-slate-50 to-white rounded-lg border border-slate-100">
            <p className="text-xl font-bold text-slate-800">{report.chapter_count}</p>
            <p className="text-xs text-slate-500 mt-0.5">{accentConfig.statLabels[0]}</p>
          </div>
          <div className="text-center py-3 bg-gradient-to-b from-slate-50 to-white rounded-lg border border-slate-100">
            <p className="text-xl font-bold text-slate-800">
              {formatCountValue(report.metric_count, report.counts_source)}
            </p>
            <p className="text-xs text-slate-500 mt-0.5">{accentConfig.statLabels[1]}</p>
          </div>
          <div className={clsx(
            'text-center py-3 rounded-lg border',
            (report.conflict_count ?? 0) > 0
              ? 'bg-gradient-to-b from-amber-50 to-white border-amber-100'
              : 'bg-gradient-to-b from-slate-50 to-white border-slate-100'
          )}>
            <p className={clsx(
              'text-xl font-bold',
              (report.conflict_count ?? 0) > 0 ? 'text-amber-600' : 'text-slate-800'
            )}>
              {formatCountValue(report.conflict_count, report.counts_source)}
            </p>
            <p className="text-xs text-slate-500 mt-0.5">{accentConfig.statLabels[2]}</p>
          </div>
        </div>
        {isSnapshotCounts(report.counts_source) && (
          <p className="text-xs text-amber-600 mb-4 -mt-2">历史数据：指标与冲突为快照值</p>
        )}

        {/* Footer */}
        <div className="flex items-center justify-between pt-3 border-t border-slate-100">
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <Calendar className="w-3.5 h-3.5" />
            <span>{formatDate(report.generated_at)}</span>
          </div>
          <div className="flex items-center gap-1 opacity-100 transition-opacity">
            {hasValidId ? (
              <Link
                to={detailPath}
                onClick={(e) => e.stopPropagation()}
                className="p-2 rounded-lg text-slate-400 hover:text-primary-500 hover:bg-primary-50 transition-colors min-w-11 min-h-11 flex items-center justify-center"
                title="查看"
              >
                <Eye className="w-4 h-4" />
              </Link>
            ) : (
              <button
                type="button"
                className="p-2 rounded-lg text-slate-400 hover:text-primary-500 hover:bg-primary-50 transition-colors min-w-11 min-h-11 flex items-center justify-center"
                title="查看"
                disabled
              >
                <Eye className="w-4 h-4" />
              </button>
            )}
            <button
              type="button"
              onClick={(e) => {
                e.preventDefault();
                e.stopPropagation();
                showToast('下载功能开发中，请进入报告详情页导出', 'info');
              }}
              className="p-2 rounded-lg text-slate-400 hover:text-primary-500 hover:bg-primary-50 transition-colors min-w-11 min-h-11 flex items-center justify-center"
              title="下载"
            >
              <Download className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </>
  );

  const cardClassName = clsx(
    'group relative bg-white rounded-card border border-slate-200 shadow-card overflow-hidden transition-all duration-300 cursor-pointer block',
    'hover:shadow-card-hover hover:-translate-y-0.5',
    accentConfig.cardHoverBorder
  );

  if (!hasValidId) {
    return <div className={cardClassName}>{cardContent}</div>;
  }

  return (
    <Link to={detailPath} className={cardClassName}>
      {cardContent}
    </Link>
  );
}

export default ReportCard;
