import type { RiskSummaryItem, RiskLevel } from '@/types';
import { AlertTriangle, CheckCircle2, AlertCircle, XCircle } from 'lucide-react';
import clsx from 'clsx';
import Card from '@/components/common/Card';

interface RiskSummaryCardProps {
  items: RiskSummaryItem[];
  totalRiskCount: number;
  overallLevel: RiskLevel;
  onClick?: (categoryCode: string) => void;
}

const levelConfig: Record<
  RiskLevel,
  { label: string; bgClass: string; textClass: string; borderClass: string; dotClass: string }
> = {
  high: {
    label: '高风险',
    bgClass: 'bg-red-50',
    textClass: 'text-red-700',
    borderClass: 'border-red-200',
    dotClass: 'bg-red-500',
  },
  medium: {
    label: '中风险',
    bgClass: 'bg-orange-50',
    textClass: 'text-orange-700',
    borderClass: 'border-orange-200',
    dotClass: 'bg-orange-500',
  },
  warning: {
    label: '需关注',
    bgClass: 'bg-amber-50',
    textClass: 'text-amber-700',
    borderClass: 'border-amber-200',
    dotClass: 'bg-amber-500',
  },
  normal: {
    label: '正常',
    bgClass: 'bg-emerald-50',
    textClass: 'text-emerald-700',
    borderClass: 'border-emerald-200',
    dotClass: 'bg-emerald-500',
  },
};

function RiskSummaryCard({ items, totalRiskCount, overallLevel, onClick }: RiskSummaryCardProps) {
  const overallConfig = levelConfig[overallLevel];

  return (
    <Card className="overflow-hidden">
      {/* 表头 */}
      <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-5 md:px-6 py-3 md:py-4 border-b border-emerald-100">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-emerald-600" />
            <span className="text-sm font-semibold text-emerald-700">风险评估总览</span>
          </div>
          <div className={clsx(
            'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border',
            overallConfig.bgClass,
            overallConfig.textClass,
            overallConfig.borderClass
          )}>
            <span className={clsx('w-1.5 h-1.5 rounded-full', overallConfig.dotClass)} />
            整体风险：{overallConfig.label}
          </div>
        </div>
      </div>

      {/* 汇总数据行 */}
      <div className="px-5 md:px-6 py-4 md:py-5 border-b border-slate-100 bg-slate-50/50">
        <div className="grid grid-cols-5 gap-4 text-center">
          <div>
            <div className="text-2xl font-bold text-slate-800">{totalRiskCount}</div>
            <div className="text-xs text-slate-500 mt-1">检测项总数</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-red-600">
              {items.reduce((sum, i) => sum + i.high_count, 0)}
            </div>
            <div className="text-xs text-slate-500 mt-1">高风险</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-orange-600">
              {items.reduce((sum, i) => sum + i.medium_count, 0)}
            </div>
            <div className="text-xs text-slate-500 mt-1">中风险</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-amber-600">
              {items.reduce((sum, i) => sum + i.warning_count, 0)}
            </div>
            <div className="text-xs text-slate-500 mt-1">需关注</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-emerald-600">
              {items.reduce((sum, i) => sum + i.normal_count, 0)}
            </div>
            <div className="text-xs text-slate-500 mt-1">正常</div>
          </div>
        </div>
      </div>

      {/* 分类列表 */}
      <div className="divide-y divide-slate-100">
        {items.map((item) => {
          const config = levelConfig[item.overall_level];
          return (
            <div
              key={item.category_code}
              className={clsx(
                'px-5 md:px-6 py-3.5 md:py-4 flex items-center justify-between transition-colors',
                onClick ? 'hover:bg-slate-50 cursor-pointer' : ''
              )}
              onClick={() => onClick?.(item.category_code)}
            >
              <div className="flex items-center gap-3">
                <div className={clsx(
                  'w-10 h-10 rounded-lg flex items-center justify-center',
                  config.bgClass
                )}>
                  {item.overall_level === 'high' ? (
                    <XCircle className={clsx('w-5 h-5', config.textClass)} />
                  ) : item.overall_level === 'medium' ? (
                    <AlertCircle className={clsx('w-5 h-5', config.textClass)} />
                  ) : item.overall_level === 'warning' ? (
                    <AlertTriangle className={clsx('w-5 h-5', config.textClass)} />
                  ) : (
                    <CheckCircle2 className={clsx('w-5 h-5', config.textClass)} />
                  )}
                </div>
                <div>
                  <div className="text-sm font-medium text-slate-800">{item.category_name}</div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    共 {item.total_count} 项检测
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-right">
                  <div className="flex items-center gap-2 text-xs">
                    {item.high_count > 0 && (
                      <span className="text-red-600 font-medium">高 {item.high_count}</span>
                    )}
                    {item.medium_count > 0 && (
                      <span className="text-orange-600 font-medium">中 {item.medium_count}</span>
                    )}
                    {item.warning_count > 0 && (
                      <span className="text-amber-600 font-medium">关注 {item.warning_count}</span>
                    )}
                    {item.normal_count > 0 && (
                      <span className="text-emerald-600 font-medium">正常 {item.normal_count}</span>
                    )}
                  </div>
                </div>
                <span className={clsx(
                  'inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border',
                  config.bgClass,
                  config.textClass,
                  config.borderClass
                )}>
                  <span className={clsx('w-1 h-1 rounded-full', config.dotClass)} />
                  {config.label}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

export default RiskSummaryCard;
