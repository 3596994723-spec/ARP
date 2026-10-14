import { useState } from 'react';
import { ChevronDown, ChevronRight, CheckCircle2, AlertTriangle } from 'lucide-react';
import type { ArticulationResultData } from '@/utils/articulation';
import { groupRulesByStatus, sortRulesBySeverity } from '@/utils/articulation';
import ArticulationSummary from './ArticulationSummary';
import ArticulationRuleItem from './ArticulationRuleItem';
import clsx from 'clsx';

interface ArticulationResultViewProps {
  result: ArticulationResultData;
}

function ArticulationResultView({ result }: ArticulationResultViewProps) {
  const { passed, warnings } = groupRulesByStatus(result.rules);
  const sortedWarnings = sortRulesBySeverity(warnings);
  const sortedPassed = sortRulesBySeverity(passed);

  // 默认：警告项展开，通过项收起
  const [passedExpanded, setPassedExpanded] = useState(false);
  const [warningsExpanded, setWarningsExpanded] = useState(warnings.length > 0);

  return (
    <div className="space-y-2">
      {/* 汇总概览 */}
      <ArticulationSummary summary={result.summary} />

      {/* 需关注项区域 */}
      {warnings.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div
            className="flex items-center gap-2 px-3 py-2.5 cursor-pointer hover:bg-slate-50 transition-colors"
            onClick={() => setWarningsExpanded(!warningsExpanded)}
          >
            <AlertTriangle className="w-4 h-4 text-amber-500 flex-shrink-0" />
            <span className="text-sm font-medium text-slate-900 flex-1">
              需关注项 ({warnings.length})
            </span>
            {warningsExpanded ? (
              <ChevronDown className="w-4 h-4 text-slate-400" />
            ) : (
              <ChevronRight className="w-4 h-4 text-slate-400" />
            )}
          </div>
          {warningsExpanded && (
            <div className="px-3 pb-3 space-y-2 border-t border-slate-100 pt-2.5">
              {sortedWarnings.map((rule) => (
                <ArticulationRuleItem
                  key={rule.id}
                  rule={rule}
                  defaultExpanded={rule.severity === 'severe' || rule.status === 'failed'}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* 通过项区域 */}
      {passed.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div
            className="flex items-center gap-2 px-3 py-2.5 cursor-pointer hover:bg-slate-50 transition-colors"
            onClick={() => setPassedExpanded(!passedExpanded)}
          >
            <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0" />
            <span className="text-sm font-medium text-slate-900 flex-1">
              通过项 ({passed.length})
            </span>
            {passedExpanded ? (
              <ChevronDown className="w-4 h-4 text-slate-400" />
            ) : (
              <ChevronRight className="w-4 h-4 text-slate-400" />
            )}
          </div>
          {passedExpanded && (
            <div className={clsx(
              'px-3 pb-3 space-y-2 border-t border-slate-100 pt-2.5',
              'max-h-64 overflow-y-auto'
            )}>
              {sortedPassed.map((rule) => (
                <ArticulationRuleItem
                  key={rule.id}
                  rule={rule}
                  defaultExpanded={false}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* 全部通过的提示 */}
      {warnings.length === 0 && passed.length > 0 && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl px-3 py-2.5 text-xs text-emerald-700 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>所有规则校验通过，数据一致性良好</span>
        </div>
      )}
    </div>
  );
}

export default ArticulationResultView;
