import { FileText, BarChart3, AlertTriangle, Building2, Calendar, FileBarChart } from 'lucide-react';
import { formatDateTime } from '@/utils/format';
import type { CountsSource } from '@/types';
import { formatCountValue, isSnapshotCounts } from '@/utils/reportValidity';

interface ReportSummaryCardProps {
  companyName?: string;
  reportPeriod?: string;
  reportTypeName?: string;
  chapterCount?: number;
  metricCount?: number | null;
  conflictCount?: number | null;
  countsSource?: CountsSource;
  generatedAt?: string;
}

function ReportSummaryCard({
  companyName,
  reportPeriod,
  reportTypeName,
  chapterCount = 0,
  metricCount,
  conflictCount,
  countsSource,
  generatedAt,
}: ReportSummaryCardProps) {
  return (
    <div className="bg-white rounded-card border border-slate-200 shadow-card overflow-hidden">
      {/* Gradient header */}
      <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-4 md:px-6 py-3 md:py-4 border-b border-emerald-100">
        <div className="flex items-center gap-3 md:gap-4">
          <div className="w-9 h-9 md:w-10 md:h-10 rounded-lg bg-white/80 shadow-sm flex items-center justify-center flex-shrink-0">
            <FileBarChart className="w-5 h-5 md:w-[22px] md:h-[22px] text-emerald-600" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-xs font-medium text-emerald-600 mb-0.5">
              报告概览
            </div>
            <h2 className="text-base md:text-lg font-semibold text-slate-900 truncate">
              财务分析报告
            </h2>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="p-4 md:p-6">
        {/* Enterprise info grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
          {companyName && (
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0">
                <Building2 className="w-4 h-4 text-slate-500" />
              </div>
              <div className="min-w-0">
                <div className="text-xs text-slate-500 mb-0.5">企业名称</div>
                <div className="text-sm font-medium text-slate-800 truncate">{companyName}</div>
              </div>
            </div>
          )}
          {reportPeriod && (
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0">
                <Calendar className="w-4 h-4 text-slate-500" />
              </div>
              <div className="min-w-0">
                <div className="text-xs text-slate-500 mb-0.5">报告期间</div>
                <div className="text-sm font-medium text-slate-800 truncate">{reportPeriod}</div>
              </div>
            </div>
          )}
          {reportTypeName && (
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0">
                <FileText className="w-4 h-4 text-slate-500" />
              </div>
              <div className="min-w-0">
                <div className="text-xs text-slate-500 mb-0.5">报告类型</div>
                <div className="text-sm font-medium text-slate-800 truncate">{reportTypeName}</div>
              </div>
            </div>
          )}
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-3 gap-3 md:gap-4 pt-4 border-t border-slate-100">
          <div className="text-center p-3 md:p-4 rounded-xl bg-slate-50">
            <div className="w-10 h-10 mx-auto mb-2 rounded-lg bg-blue-100 flex items-center justify-center">
              <FileText className="w-5 h-5 text-blue-600" />
            </div>
            <div className="text-xl md:text-2xl font-bold text-slate-900 mb-0.5">
              {chapterCount}
            </div>
            <div className="text-xs text-slate-500">章节</div>
          </div>
          <div className="text-center p-3 md:p-4 rounded-xl bg-slate-50">
            <div className="w-10 h-10 mx-auto mb-2 rounded-lg bg-violet-100 flex items-center justify-center">
              <BarChart3 className="w-5 h-5 text-violet-600" />
            </div>
            <div className="text-xl md:text-2xl font-bold text-slate-900 mb-0.5">
              {formatCountValue(metricCount, countsSource)}
            </div>
            <div className="text-xs text-slate-500">指标</div>
          </div>
          <div className="text-center p-3 md:p-4 rounded-xl bg-slate-50">
            <div className="w-10 h-10 mx-auto mb-2 rounded-lg bg-amber-100 flex items-center justify-center">
              <AlertTriangle className="w-5 h-5 text-amber-600" />
            </div>
            <div className="text-xl md:text-2xl font-bold text-slate-900 mb-0.5">
              {formatCountValue(conflictCount, countsSource)}
            </div>
            <div className="text-xs text-slate-500">冲突</div>
          </div>
        </div>

        {isSnapshotCounts(countsSource) && (
          <p className="mt-3 text-xs text-amber-600">历史数据：指标与冲突为报告失效前的快照值</p>
        )}
        {countsSource === 'unavailable' && (
          <p className="mt-3 text-xs text-slate-400">该失效报告的指标数据已不可用</p>
        )}

        {generatedAt && (
          <div className="mt-4 pt-4 border-t border-slate-100 text-center">
            <span className="text-xs text-slate-400">
              生成时间：{formatDateTime(generatedAt)}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}

export default ReportSummaryCard;
