import type { RiskDataRow, RiskLevel } from '@/types';
import clsx from 'clsx';

interface RiskDataTableProps {
  rows: RiskDataRow[];
  showReference?: boolean;
  showDeviation?: boolean;
  className?: string;
}

const levelClassMap: Record<RiskLevel, string> = {
  high: 'text-red-600 font-semibold',
  medium: 'text-orange-600 font-semibold',
  warning: 'text-amber-600 font-medium',
  normal: 'text-slate-700',
};

function RiskDataTable({
  rows,
  showReference = true,
  showDeviation = true,
  className,
}: RiskDataTableProps) {
  const hasReference = rows.some((r) => r.reference !== undefined);
  const hasDeviation = rows.some((r) => r.deviation !== undefined);
  const hasUnit = rows.some((r) => r.unit !== undefined);

  return (
    <div className={clsx('overflow-x-auto rounded-lg border border-slate-200', className)}>
      <table className="w-full text-sm min-w-[600px]">
        <thead>
          <tr className="bg-gradient-to-r from-emerald-50 to-teal-50">
            <th className="px-4 md:px-5 py-2.5 md:py-3 text-left font-medium text-emerald-700 w-1/3 border-b border-emerald-100">
              项目
            </th>
            <th className="px-4 md:px-5 py-2.5 md:py-3 text-left font-medium text-emerald-700 border-b border-emerald-100">
              本期值
            </th>
            {showReference && hasReference && (
              <th className="px-4 md:px-5 py-2.5 md:py-3 text-left font-medium text-emerald-700 border-b border-emerald-100 w-1/4">
                参考值/标准
              </th>
            )}
            {showDeviation && hasDeviation && (
              <th className="px-4 md:px-5 py-2.5 md:py-3 text-left font-medium text-emerald-700 border-b border-emerald-100 w-1/4">
                偏差说明
              </th>
            )}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row, index) => (
            <tr
              key={index}
              className={clsx(
                'transition-colors',
                row.level === 'high' && 'bg-red-50/30',
                row.level === 'medium' && 'bg-orange-50/30',
                row.level === 'warning' && 'bg-amber-50/20',
                index % 2 === 0 && !row.level && 'bg-white',
                index % 2 === 1 && !row.level && 'bg-slate-50/30',
                'hover:bg-slate-50'
              )}
            >
              <td className="px-4 md:px-5 py-3 md:py-3.5 text-slate-600 font-medium">{row.label}</td>
              <td className="px-4 md:px-5 py-3 md:py-3.5">
                <span className={clsx(row.level && levelClassMap[row.level])}>
                  {row.value}
                  {hasUnit && row.unit && (
                    <span className="text-slate-400 font-normal ml-1">{row.unit}</span>
                  )}
                </span>
                {row.level && row.level !== 'normal' && (
                  <span
                    className={clsx(
                      'inline-block w-2 h-2 rounded-full ml-2 align-middle',
                      row.level === 'high' && 'bg-red-500',
                      row.level === 'medium' && 'bg-orange-500',
                      row.level === 'warning' && 'bg-amber-500'
                    )}
                  />
                )}
              </td>
              {showReference && hasReference && (
                <td className="px-4 md:px-5 py-3 md:py-3.5 text-slate-500">{row.reference || '—'}</td>
              )}
              {showDeviation && hasDeviation && (
                <td className="px-4 md:px-5 py-3 md:py-3.5">
                  {row.deviation ? (
                    <span
                      className={clsx(
                        'text-xs',
                        row.level === 'high' && 'text-red-600',
                        row.level === 'medium' && 'text-orange-600',
                        row.level === 'warning' && 'text-amber-600',
                        (!row.level || row.level === 'normal') && 'text-slate-500'
                      )}
                    >
                      {row.deviation}
                    </span>
                  ) : (
                    <span className="text-slate-400">—</span>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default RiskDataTable;
