import { TrendingUp, TrendingDown, Minus, Info } from 'lucide-react';
import clsx from 'clsx';
import type { MetricItem } from '@/types';

interface MetricCardProps {
  metric: MetricItem;
  onClick?: () => void;
  highlight?: boolean;
}

function MetricCard({ metric, onClick, highlight = false }: MetricCardProps) {
  const hasTrend = metric.trend !== null && metric.trend !== undefined;
  const isUp = metric.trend_direction === 'up';
  const isDown = metric.trend_direction === 'down';

  const getTrendColor = () => {
    if (!metric.trend_direction) return 'text-slate-500';
    // 对于债务等指标，上升是不好的
    const badWhenUp = ['debt', 'leverage', 'risk'].some((cat) =>
      metric.metric_category.toLowerCase().includes(cat)
    );
    if (badWhenUp) {
      return isUp ? 'text-red-500' : isDown ? 'text-emerald-500' : 'text-slate-500';
    }
    return isUp ? 'text-emerald-500' : isDown ? 'text-red-500' : 'text-slate-500';
  };

  const TrendIcon = isUp ? TrendingUp : isDown ? TrendingDown : Minus;

  return (
    <div
      onClick={onClick}
      className={clsx(
        'group bg-white rounded-card border border-slate-200 shadow-card p-5 transition-all duration-200',
        onClick && 'cursor-pointer hover:shadow-card-hover hover:-translate-y-0.5 hover:border-slate-300',
        highlight && 'ring-2 ring-primary-200 border-primary-300'
      )}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1">
          <p className="text-sm text-slate-500 font-medium">{metric.metric_name}</p>
          <p className="text-xs text-slate-400 mt-0.5">{metric.metric_category}</p>
        </div>
        <button className="p-1 rounded text-slate-300 hover:text-primary-500 hover:bg-primary-50 transition-colors opacity-0 group-hover:opacity-100">
          <Info className="w-4 h-4" />
        </button>
      </div>

      <div className="flex items-end justify-between">
        <div>
          <p className="text-2xl font-bold text-slate-900 tracking-tight">
            {metric.display_value}
          </p>
          {metric.metric_unit && (
            <p className="text-xs text-slate-400 mt-0.5">{metric.metric_unit}</p>
          )}
        </div>
        {hasTrend && (
          <div className={clsx('flex items-center gap-1 text-sm font-medium', getTrendColor())}>
            <TrendIcon className="w-4 h-4" />
            <span>{metric.trend_direction === 'flat' ? '持平' : `${Math.abs(metric.trend || 0).toFixed(1)}%`}</span>
          </div>
        )}
      </div>

      {/* Health bar */}
      {metric.health_status && (
        <div className="mt-4 pt-3 border-t border-slate-100">
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="text-slate-500">健康状态</span>
            <span
              className={clsx(
                'font-medium',
                metric.health_status === 'good' && 'text-emerald-600',
                metric.health_status === 'warning' && 'text-amber-600',
                metric.health_status === 'poor' && 'text-red-600',
                metric.health_status === 'normal' && 'text-blue-600'
              )}
            >
              {metric.health_status === 'good' && '优秀'}
              {metric.health_status === 'normal' && '正常'}
              {metric.health_status === 'warning' && '关注'}
              {metric.health_status === 'poor' && '异常'}
            </span>
          </div>
          <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
            <div
              className={clsx(
                'h-full rounded-full transition-all',
                metric.health_status === 'good' && 'bg-emerald-500',
                metric.health_status === 'normal' && 'bg-blue-500',
                metric.health_status === 'warning' && 'bg-amber-500',
                metric.health_status === 'poor' && 'bg-red-500'
              )}
              style={{ width: `${metric.health_score || 0}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default MetricCard;
