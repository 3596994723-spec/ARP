import { ShieldCheck } from 'lucide-react';
import type { ArticulationSummaryData } from '@/utils/articulation';
import clsx from 'clsx';

interface ArticulationSummaryProps {
  summary: ArticulationSummaryData;
}

function ArticulationSummary({ summary }: ArticulationSummaryProps) {
  const { total, passed, warning, failed, passRate, blocking } = summary;

  const warningTotal = warning + failed;

  // 通过率颜色：>=80% 绿，>=50% 琥珀，<50% 红
  const passRateColor =
    passRate >= 80
      ? 'bg-emerald-500'
      : passRate >= 50
        ? 'bg-amber-500'
        : 'bg-red-500';

  const passRateTextColor =
    passRate >= 80
      ? 'text-emerald-600'
      : passRate >= 50
        ? 'text-amber-600'
        : 'text-red-600';

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-3 sm:p-4">
      {/* 标题 */}
      <div className="flex items-center gap-2 mb-3">
        <div className="w-8 h-8 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
          <ShieldCheck className="w-4 h-4 text-primary-500" />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-semibold text-slate-900">勾稽关系校验结果</h3>
          <p className="text-xs text-slate-500">
            共 {total} 条规则
            {blocking > 0 && (
              <span className="text-red-500 ml-2">· {blocking} 项阻断性问题</span>
            )}
          </p>
        </div>
      </div>

      {/* 三栏统计 */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 sm:gap-3">
        {/* 通过率 */}
        <div className="bg-slate-50 rounded-lg p-3">
          <div className="flex items-baseline gap-1 mb-1.5">
            <span className={clsx('text-2xl sm:text-3xl font-bold', passRateTextColor)}>
              {passRate.toFixed(1)}%
            </span>
            <span className="text-xs text-slate-500">通过率</span>
          </div>
          <div className="w-full h-1.5 bg-slate-200 rounded-full overflow-hidden">
            <div
              className={clsx('h-full rounded-full transition-all duration-500', passRateColor)}
              style={{ width: `${passRate}%` }}
            />
          </div>
        </div>

        {/* 通过项 */}
        <div className="bg-emerald-50 rounded-lg p-3">
          <div className="flex items-baseline gap-1 mb-0.5">
            <span className="text-2xl sm:text-3xl font-bold text-emerald-600">
              {passed}
            </span>
            <span className="text-xs text-emerald-600/70">项通过</span>
          </div>
          <p className="text-[11px] text-emerald-600/70">
            数据一致，校验通过
          </p>
        </div>

        {/* 需关注项 */}
        <div className={clsx(
          'rounded-lg p-3',
          failed > 0 ? 'bg-red-50' : 'bg-amber-50'
        )}>
          <div className="flex items-baseline gap-1 mb-0.5">
            <span className={clsx(
              'text-2xl sm:text-3xl font-bold',
              failed > 0 ? 'text-red-600' : 'text-amber-600'
            )}>
              {warningTotal}
            </span>
            <span className={clsx(
              'text-xs',
              failed > 0 ? 'text-red-600/70' : 'text-amber-600/70'
            )}>
              项需关注
            </span>
          </div>
          <p className={clsx(
            'text-[11px]',
            failed > 0 ? 'text-red-600/70' : 'text-amber-600/70'
          )}>
            {warning} 警告 · {failed} 失败
          </p>
        </div>
      </div>
    </div>
  );
}

export default ArticulationSummary;
