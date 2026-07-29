import { useState } from 'react';
import {
  AlertTriangle,
  AlertCircle,
  AlertOctagon,
  Info,
  ChevronDown,
  ChevronRight,
  CheckCircle2,
  XCircle,
  FileText,
  Lightbulb,
} from 'lucide-react';
import clsx from 'clsx';
import type { ParseDiagnosticReport, ParseErrorDetail, ErrorSeverity } from '@/types';

interface ParseErrorPanelProps {
  diagnostic: ParseDiagnosticReport;
  className?: string;
}

const severityConfig: Record<
  ErrorSeverity,
  {
    label: string;
    icon: typeof AlertTriangle;
    bgColor: string;
    textColor: string;
    borderColor: string;
    iconBg: string;
    iconColor: string;
    badgeBg: string;
    badgeText: string;
    badgeBorder: string;
  }
> = {
  critical: {
    label: '严重',
    icon: AlertOctagon,
    bgColor: 'bg-red-50',
    textColor: 'text-red-700',
    borderColor: 'border-red-200',
    iconBg: 'bg-red-100',
    iconColor: 'text-red-600',
    badgeBg: 'bg-red-50',
    badgeText: 'text-red-700',
    badgeBorder: 'border-red-200',
  },
  error: {
    label: '错误',
    icon: AlertCircle,
    bgColor: 'bg-orange-50',
    textColor: 'text-orange-700',
    borderColor: 'border-orange-200',
    iconBg: 'bg-orange-100',
    iconColor: 'text-orange-600',
    badgeBg: 'bg-orange-50',
    badgeText: 'text-orange-700',
    badgeBorder: 'border-orange-200',
  },
  warning: {
    label: '警告',
    icon: AlertTriangle,
    bgColor: 'bg-amber-50',
    textColor: 'text-amber-700',
    borderColor: 'border-amber-200',
    iconBg: 'bg-amber-100',
    iconColor: 'text-amber-600',
    badgeBg: 'bg-amber-50',
    badgeText: 'text-amber-700',
    badgeBorder: 'border-amber-200',
  },
  info: {
    label: '提示',
    icon: Info,
    bgColor: 'bg-blue-50',
    textColor: 'text-blue-700',
    borderColor: 'border-blue-200',
    iconBg: 'bg-blue-100',
    iconColor: 'text-blue-600',
    badgeBg: 'bg-blue-50',
    badgeText: 'text-blue-700',
    badgeBorder: 'border-blue-200',
  },
};

function SeverityBadge({ severity }: { severity: ErrorSeverity }) {
  const config = severityConfig[severity];
  const Icon = config.icon;
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium border rounded-full',
        config.badgeBg,
        config.badgeText,
        config.badgeBorder
      )}
    >
      <Icon className="w-3 h-3" />
      {config.label}
    </span>
  );
}

function ErrorItem({ error }: { error: ParseErrorDetail }) {
  const [expanded, setExpanded] = useState(false);
  const config = severityConfig[error.severity];
  const Icon = config.icon;

  return (
    <div
      className={clsx(
        'rounded-lg border transition-all duration-200 overflow-hidden',
        config.borderColor,
        config.bgColor
      )}
    >
      {/* Header - always visible */}
      <button
        onClick={() => setExpanded(!expanded)}
        className={clsx(
          'w-full flex items-start gap-3 p-4 text-left transition-colors',
          'hover:bg-white/50'
        )}
      >
        <div className={clsx('w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0', config.iconBg)}>
          <Icon className={clsx('w-4 h-4', config.iconColor)} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className={clsx('font-medium text-sm', config.textColor)}>{error.title}</h4>
            <SeverityBadge severity={error.severity} />
            {error.category && (
              <span className="text-xs text-slate-500 bg-white/60 px-2 py-0.5 rounded border border-slate-200">
                {error.category}
              </span>
            )}
          </div>
          <p className="text-sm text-slate-600 mt-1 line-clamp-2">{error.description}</p>
          {(error.affected_sheet || error.affected_rows.length > 0 || error.affected_columns.length > 0) && (
            <div className="flex items-center gap-3 mt-2 text-xs text-slate-500">
              {error.affected_sheet && (
                <span className="inline-flex items-center gap-1">
                  <FileText className="w-3 h-3" />
                  {error.affected_sheet}
                </span>
              )}
              {error.affected_rows.length > 0 && (
                <span>行: {formatAffectedItems(error.affected_rows)}</span>
              )}
              {error.affected_columns.length > 0 && (
                <span>列: {error.affected_columns.join(', ')}</span>
              )}
            </div>
          )}
        </div>
        <div className="flex-shrink-0 mt-1">
          {expanded ? (
            <ChevronDown className="w-4 h-4 text-slate-400" />
          ) : (
            <ChevronRight className="w-4 h-4 text-slate-400" />
          )}
        </div>
      </button>

      {/* Expanded details */}
      {expanded && (
        <div className="px-4 pb-4 border-t border-white/50">
          <div className="pt-4 space-y-4">
            {/* 详细描述 */}
            <div>
              <h5 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                详细描述
              </h5>
              <p className="text-sm text-slate-700 leading-relaxed">{error.description}</p>
            </div>

            {/* 修复建议 */}
            {error.suggestions && error.suggestions.length > 0 && (
              <div>
                <h5 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Lightbulb className="w-3.5 h-3.5 text-amber-500" />
                  修复建议
                </h5>
                <ol className="space-y-2">
                  {error.suggestions.map((suggestion, index) => (
                    <li key={index} className="flex items-start gap-2.5">
                      <span className="flex-shrink-0 w-5 h-5 rounded-full bg-emerald-100 text-emerald-700 text-xs font-medium flex items-center justify-center mt-0.5">
                        {index + 1}
                      </span>
                      <span className="text-sm text-slate-600 leading-relaxed pt-0.5">
                        {suggestion}
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            )}

            {/* 额外信息 */}
            {error.extra && Object.keys(error.extra).length > 0 && (
              <div>
                <h5 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                  额外信息
                </h5>
                <div className="bg-white/70 rounded-lg p-3 border border-slate-200">
                  <pre className="text-xs text-slate-600 font-mono whitespace-pre-wrap break-all">
                    {JSON.stringify(error.extra, null, 2)}
                  </pre>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function formatAffectedItems(items: number[]): string {
  if (items.length <= 5) {
    return items.join(', ');
  }
  return `${items.slice(0, 5).join(', ')} 等 ${items.length} 项`;
}

function SummaryCard({
  icon: Icon,
  label,
  value,
  colorClass,
}: {
  icon: typeof AlertTriangle;
  label: string;
  value: number;
  colorClass: string;
}) {
  return (
    <div className="flex items-center gap-3 p-3 bg-white rounded-lg border border-slate-200">
      <div className={clsx('w-10 h-10 rounded-xl flex items-center justify-center', colorClass)}>
        <Icon className="w-5 h-5 text-white" />
      </div>
      <div>
        <p className="text-2xl font-bold text-slate-900">{value}</p>
        <p className="text-xs text-slate-500">{label}</p>
      </div>
    </div>
  );
}

function ParseErrorPanel({ diagnostic, className }: ParseErrorPanelProps) {
  const { success, summary, troubleshooting_guide, error_count, warning_count, has_critical, errors, warnings, file_info } =
    diagnostic;

  const allIssues = [...errors, ...warnings];

  return (
    <div
      className={clsx(
        'bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden',
        className
      )}
    >
      {/* Header */}
      <div
        className={clsx(
          'px-5 py-4 border-b',
          success
            ? 'bg-gradient-to-r from-emerald-500 to-teal-500 border-emerald-500'
            : 'bg-gradient-to-r from-red-500 to-orange-500 border-red-500'
        )}
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-white/20 backdrop-blur flex items-center justify-center">
            {success ? (
              <CheckCircle2 className="w-5 h-5 text-white" />
            ) : (
              <XCircle className="w-5 h-5 text-white" />
            )}
          </div>
          <div className="text-white">
            <h3 className="font-semibold">
              {success ? '解析成功' : '解析诊断报告'}
            </h3>
            <p className="text-sm text-white/80">{summary}</p>
          </div>
        </div>
      </div>

      {/* Summary stats */}
      <div className="px-5 py-4 bg-slate-50 border-b border-slate-100">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <SummaryCard
            icon={AlertOctagon}
            label="严重错误"
            value={has_critical ? errors.filter((e) => e.severity === 'critical').length : 0}
            colorClass="bg-red-500"
          />
          <SummaryCard
            icon={AlertCircle}
            label="错误"
            value={error_count}
            colorClass="bg-orange-500"
          />
          <SummaryCard
            icon={AlertTriangle}
            label="警告"
            value={warning_count}
            colorClass="bg-amber-500"
          />
          <SummaryCard
            icon={Info}
            label="提示信息"
            value={allIssues.filter((i) => i.severity === 'info').length}
            colorClass="bg-blue-500"
          />
        </div>
      </div>

      {/* File info */}
      {file_info && Object.keys(file_info).length > 0 && (
        <div className="px-5 py-3 border-b border-slate-100 bg-white">
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
            {Object.entries(file_info).map(([key, value]) => (
              <span key={key} className="inline-flex items-center gap-1">
                <span className="text-slate-400">{key}:</span>
                <span className="text-slate-700 font-medium">{String(value)}</span>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Troubleshooting guide */}
      {troubleshooting_guide && (
        <div className="px-5 py-4 border-b border-slate-100 bg-gradient-to-r from-blue-50 to-indigo-50">
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center flex-shrink-0 mt-0.5">
              <Lightbulb className="w-4 h-4 text-blue-600" />
            </div>
            <div>
              <h5 className="text-sm font-semibold text-blue-800 mb-1.5">排障指南</h5>
              <p className="text-sm text-blue-700 leading-relaxed whitespace-pre-line">
                {troubleshooting_guide}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Error list */}
      <div className="p-5 space-y-3 max-h-[500px] overflow-y-auto">
        {allIssues.length === 0 ? (
          <div className="text-center py-10">
            <div className="w-12 h-12 mx-auto rounded-full bg-emerald-100 flex items-center justify-center mb-3">
              <CheckCircle2 className="w-6 h-6 text-emerald-600" />
            </div>
            <p className="text-sm font-medium text-slate-700">未发现解析问题</p>
            <p className="text-xs text-slate-500 mt-1">所有数据解析正常</p>
          </div>
        ) : (
          allIssues.map((error, index) => <ErrorItem key={index} error={error} />)
        )}
      </div>
    </div>
  );
}

export default ParseErrorPanel;
