import { TrendingUp, TrendingDown, Minus, Info } from 'lucide-react';
import clsx from 'clsx';
import type { MetricItem } from '@/types';

interface MetricCardProps {
  metric: MetricItem;
  onClick?: () => void;
  highlight?: boolean;
}

function MetricCard({ metric, onClick, highlight = false }: MetricCardProps) {
  // 数据安全检查
  if (!metric) {
    return (
      <div className="bg-white rounded-card border border-slate-200 p-4 sm:p-5 animate-pulse">
        <div className="h-4 bg-slate-100 rounded w-3/4 mb-2"></div>
        <div className="h-3 bg-slate-100 rounded w-1/2 mb-4"></div>
        <div className="h-8 bg-slate-100 rounded w-1/3"></div>
      </div>
    );
  }

  const hasTrend = metric.trend !== null && metric.trend !== undefined && !isNaN(Number(metric.trend));
  const isUp = metric.trend_direction === 'up';
  const isDown = metric.trend_direction === 'down';

  const getTrendColor = () => {
    if (!metric.trend_direction) return 'text-slate-500';
    // 对于债务等指标，上升是不好的
    const category = (metric.metric_category || '').toLowerCase();
    const badWhenUp = ['debt', 'leverage', 'risk'].some((cat) =>
      category.includes(cat)
    );
    if (badWhenUp) {
      return isUp ? 'text-red-500' : isDown ? 'text-emerald-500' : 'text-slate-500';
    }
    return isUp ? 'text-emerald-500' : isDown ? 'text-red-500' : 'text-slate-500';
  };

  const TrendIcon = isUp ? TrendingUp : isDown ? TrendingDown : Minus;

  // 安全获取显示值
  const displayValue = metric.display_value ?? '--';
  const metricName = metric.metric_name || metric.metric_code || '未命名指标';
  const metricCategory = metric.metric_category || '--';
  const metricUnit = metric.metric_unit || '';
  const healthScore = Math.max(0, Math.min(100, Number(metric.health_score) || 0));
  const healthStatus = metric.health_status || 'normal';

  return (
    <div
      onClick={onClick}
      className={clsx(
        'group bg-white rounded-card border border-slate-200 shadow-card p-4 sm:p-5 transition-all duration-200',
        onClick && 'cursor-pointer hover:shadow-card-hover hover:-translate-y-0.5 hover:border-slate-300 active:scale-[0.99]',
        highlight && 'ring-2 ring-primary-200 border-primary-300'
      )}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1 min-w-0">
          <p className="text-sm text-slate-500 font-medium truncate">{metricName}</p>
          <p className="text-xs text-slate-400 mt-0.5 truncate">{metricCategory}</p>
        </div>
        <button
          className="p-1.5 rounded-lg text-slate-300 hover:text-primary-500 hover:bg-primary-50 transition-colors opacity-0 group-hover:opacity-100 flex-shrink-0 min-w-8 min-h-8 flex items-center justify-center"
          onClick={(e) => {
            e.stopPropagation();
            onClick?.();
          }}
          aria-label="查看详情"
        >
          <Info className="w-4 h-4" />
        </button>
      </div>

      <div className="flex items-end justify-between gap-2">
        <div className="min-w-0">
          <p className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight truncate">
            {displayValue}
          </p>
          {metricUnit && (
            <p className="text-xs text-slate-400 mt-0.5 truncate">{metricUnit}</p>
          )}
        </div>
        {hasTrend && (
          <div className={clsx('flex items-center gap-0.5 text-xs sm:text-sm font-medium flex-shrink-0', getTrendColor())}>
            <TrendIcon className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
            <span>
              {metric.trend_direction === 'flat' ? '持平' : `${Math.abs(Number(metric.trend) || 0).toFixed(1)}%`}
            </span>
          </div>
        )}
      </div>

      {/* Health bar */}
      {healthStatus && (
        <div className="mt-3 sm:mt-4 pt-3 border-t border-slate-100">
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="text-slate-500">健康状态</span>
            <span
              className={clsx(
                'font-medium',
                healthStatus === 'good' && 'text-emerald-600',
                healthStatus === 'warning' && 'text-amber-600',
                healthStatus === 'poor' && 'text-red-600',
                healthStatus === 'normal' && 'text-blue-600'
              )}
            >
              {healthStatus === 'good' && '优秀'}
              {healthStatus === 'normal' && '正常'}
              {healthStatus === 'warning' && '关注'}
              {healthStatus === 'poor' && '异常'}
            </span>
          </div>
          <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
            <div
              className={clsx(
                'h-full rounded-full transition-all duration-500',
                healthStatus === 'good' && 'bg-emerald-500',
                healthStatus === 'normal' && 'bg-blue-500',
                healthStatus === 'warning' && 'bg-amber-500',
                healthStatus === 'poor' && 'bg-red-500'
              )}
              style={{ width: `${healthScore}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default MetricCard;
