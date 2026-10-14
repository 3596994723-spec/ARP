import { useState } from 'react';
import { ChevronDown, ChevronRight, FileQuestion, Lightbulb, Calculator } from 'lucide-react';
import type { ArticulationRuleItem as RuleItemType } from '@/utils/articulation';
import { getSeverityConfig, getStatusLabel } from '@/utils/articulation';
import { formatNumber, formatPercent } from '@/utils/format';
import Badge from '@/components/common/Badge';
import clsx from 'clsx';

interface ArticulationRuleItemProps {
  rule: RuleItemType;
  defaultExpanded?: boolean;
}

function ArticulationRuleItem({ rule, defaultExpanded = false }: ArticulationRuleItemProps) {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const isPassed = rule.status === 'passed';
  const config = getSeverityConfig(rule.severity);
  const Icon = config.icon;

  const hasValues = rule.expectedValue !== null && rule.actualValue !== null;
  const hasDeviation = rule.deviationAmount !== 0 || rule.deviationRate !== 0;

  return (
    <div
      className={clsx(
        'rounded-lg border overflow-hidden transition-colors',
        config.bg,
        config.border
      )}
    >
      {/* 头部 - 可点击展开/收起 */}
      <div
        className="flex items-start gap-2.5 px-3 py-2.5 cursor-pointer hover:bg-black/[0.02] transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <Icon className={clsx('w-4 h-4 mt-0.5 flex-shrink-0', config.color)} />

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 flex-wrap">
            <h4 className="text-sm font-medium text-slate-900 leading-snug">
              {rule.name}
            </h4>
            <Badge variant={config.badgeVariant} size="sm">
              {isPassed ? '通过' : getStatusLabel(rule.status)}
            </Badge>
            {rule.isBlocking && (
              <Badge variant="danger" size="sm">
                阻断性
              </Badge>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-0.5 truncate">
            {rule.code} · {rule.conclusion || rule.formula || ''}
          </p>
        </div>

        {expanded ? (
          <ChevronDown className="w-4 h-4 text-slate-400 flex-shrink-0 mt-0.5" />
        ) : (
          <ChevronRight className="w-4 h-4 text-slate-400 flex-shrink-0 mt-0.5" />
        )}
      </div>

      {/* 展开详情 */}
      {expanded && (
        <div className="px-3 pb-3 space-y-2.5 border-t border-black/[0.04] pt-2.5">
          {/* 数值对比 */}
          {hasValues && (
            <div className="grid grid-cols-2 gap-2">
              <div className="bg-white/60 rounded-md p-2.5 border border-white/80">
                <p className="text-[10px] text-slate-500 mb-0.5">期望值</p>
                <p className="text-sm font-semibold text-slate-800">
                  {formatNumber(rule.expectedValue!)}
                </p>
              </div>
              <div className="bg-white/60 rounded-md p-2.5 border border-white/80">
                <p className="text-[10px] text-slate-500 mb-0.5">实际值</p>
                <p className="text-sm font-semibold text-slate-800">
                  {formatNumber(rule.actualValue!)}
                </p>
              </div>
            </div>
          )}

          {/* 偏差信息 */}
          {hasDeviation && (
            <div className="flex items-center gap-4 text-xs flex-wrap">
              <div>
                <span className="text-slate-500">偏差金额：</span>
                <span className={clsx(
                  'font-semibold',
                  Math.abs(rule.deviationRate) >= 0.1 ? config.color : 'text-slate-700'
                )}>
                  {formatNumber(rule.deviationAmount)}
                </span>
              </div>
              <div>
                <span className="text-slate-500">偏差率：</span>
                <span className={clsx(
                  'font-semibold',
                  Math.abs(rule.deviationRate) >= 0.1 ? config.color : 'text-slate-700'
                )}>
                  {formatPercent(rule.deviationRate)}
                </span>
              </div>
            </div>
          )}

          {/* 校验公式 */}
          {rule.formula && (
            <div className="flex gap-2">
              <Calculator className="w-3.5 h-3.5 text-slate-400 flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <p className="text-[11px] text-slate-500 font-medium">校验公式</p>
                <p className="text-xs text-slate-600 font-mono break-all">
                  {rule.formula}
                </p>
              </div>
            </div>
          )}

          {/* 问题分析（非通过时显示） */}
          {!isPassed && rule.conclusion && (
            <div className="flex gap-2">
              <FileQuestion className="w-3.5 h-3.5 text-slate-400 flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <p className="text-[11px] text-slate-500 font-medium">问题分析</p>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {rule.conclusion}
                </p>
              </div>
            </div>
          )}

          {/* 建议 */}
          {rule.suggestion && (
            <div className="flex gap-2">
              <Lightbulb className="w-3.5 h-3.5 text-amber-400 flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <p className="text-[11px] text-slate-500 font-medium">优化建议</p>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {rule.suggestion}
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default ArticulationRuleItem;
