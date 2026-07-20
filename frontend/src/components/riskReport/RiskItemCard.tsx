import type { RiskItem } from '@/types';
import RiskDataTable from './RiskDataTable';
import { AlertTriangle, Lightbulb, Info, CheckCircle2 } from 'lucide-react';
import clsx from 'clsx';
import Card from '@/components/common/Card';

interface RiskItemCardProps {
  item: RiskItem;
  showSuggestions?: boolean;
}

function RiskItemCard({ item, showSuggestions = true }: RiskItemCardProps) {
  const levelConfig = {
    high: {
      label: '高风险',
      bgClass: 'bg-red-50',
      textClass: 'text-red-700',
      borderClass: 'border-red-200',
      dotClass: 'bg-red-500',
      iconBg: 'bg-red-100',
    },
    medium: {
      label: '中风险',
      bgClass: 'bg-orange-50',
      textClass: 'text-orange-700',
      borderClass: 'border-orange-200',
      dotClass: 'bg-orange-500',
      iconBg: 'bg-orange-100',
    },
    warning: {
      label: '需关注',
      bgClass: 'bg-amber-50',
      textClass: 'text-amber-700',
      borderClass: 'border-amber-200',
      dotClass: 'bg-amber-500',
      iconBg: 'bg-amber-100',
    },
    normal: {
      label: '正常',
      bgClass: 'bg-emerald-50',
      textClass: 'text-emerald-700',
      borderClass: 'border-emerald-200',
      dotClass: 'bg-emerald-500',
      iconBg: 'bg-emerald-100',
    },
  };

  const config = levelConfig[item.risk_level];

  return (
    <Card className="overflow-hidden">
      {/* 标题栏 */}
      <div className="px-5 md:px-6 py-4 md:py-5 border-b border-slate-100 bg-slate-50/50">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className={clsx('w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5', config.iconBg)}>
              {item.risk_level === 'normal' ? (
                <CheckCircle2 className={clsx('w-5 h-5', config.textClass)} />
              ) : (
                <AlertTriangle className={clsx('w-5 h-5', config.textClass)} />
              )}
            </div>
            <div>
              <h4 className="text-base font-semibold text-slate-800">{item.item_name}</h4>
              <p className="text-sm text-slate-500 mt-1">{item.description}</p>
            </div>
          </div>
          <span
            className={clsx(
              'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border flex-shrink-0',
              config.bgClass,
              config.textClass,
              config.borderClass
            )}
          >
            <span className={clsx('w-1.5 h-1.5 rounded-full', config.dotClass)} />
            {config.label}
          </span>
        </div>
      </div>

      {/* 分析说明 */}
      <div className="px-5 md:px-6 py-4 md:py-5 border-b border-slate-100">
        <div className="flex items-start gap-2">
          <Info className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0" />
          <div className="text-sm text-slate-600 leading-relaxed whitespace-pre-line">
            {item.analysis_text}
          </div>
        </div>
      </div>

      {/* 数据表格 */}
      <div className="px-5 md:px-6 py-4 md:py-5 border-b border-slate-100">
        <RiskDataTable rows={item.data_rows} />
      </div>

      {/* 风险提示 */}
      <div className="px-5 md:px-6 py-4 md:py-5 border-b border-slate-100">
        <div className={clsx('p-4 md:p-5 rounded-lg', config.bgClass)}>
          <div className="flex items-start gap-2">
            <AlertTriangle className={clsx('w-4 h-4 mt-0.5 flex-shrink-0', config.textClass)} />
            <div className="text-sm leading-relaxed">
              <span className={clsx('font-medium', config.textClass)}>风险提示：</span>
              <span className="text-slate-700">{item.risk_tips}</span>
            </div>
          </div>
        </div>
      </div>

      {/* 改进建议 */}
      {showSuggestions && item.suggestions && item.suggestions.length > 0 && (
        <div className="px-5 md:px-6 py-4 md:py-5">
          <div className="flex items-start gap-2">
            <Lightbulb className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
            <div className="flex-1">
              <span className="text-sm font-medium text-slate-700">改进建议：</span>
              <ul className="mt-2 space-y-1.5">
                {item.suggestions.map((suggestion, index) => (
                  <li key={index} className="text-sm text-slate-600 flex items-start gap-2">
                    <span className="w-5 h-5 rounded-full bg-emerald-100 text-emerald-600 text-xs flex items-center justify-center flex-shrink-0 mt-0.5">
                      {index + 1}
                    </span>
                    <span>{suggestion}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}

export default RiskItemCard;
