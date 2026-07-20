import { useState } from 'react';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import type { RiskCategory, RiskSubCategory, RiskLevel } from '@/types';
import { ChevronDown, ChevronRight, BarChart3, FileCheck, Sparkles, TrendingUp } from 'lucide-react';
import clsx from 'clsx';

const categoryIcons: Record<string, any> = {
  indicator: BarChart3,
  articulation: FileCheck,
  data_quality: Sparkles,
  comprehensive: TrendingUp,
};

const levelDotColors: Record<RiskLevel, string> = {
  high: 'bg-red-500',
  medium: 'bg-orange-500',
  warning: 'bg-amber-500',
  normal: 'bg-emerald-500',
};

interface RiskCategoryTreeProps {
  categories: RiskCategory[];
  activeCategory: string | null;
  activeSubCategory: string | null;
  activeItemId: number | null;
  onCategoryChange: (code: string) => void;
  onSubCategoryChange: (code: string) => void;
  onItemChange: (id: number) => void;
}

function RiskCategoryTree({
  categories,
  activeCategory,
  activeSubCategory,
  activeItemId,
  onCategoryChange,
  onSubCategoryChange,
  onItemChange,
}: RiskCategoryTreeProps) {
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(
    new Set(categories.map((c) => c.category_code))
  );
  const [expandedSubCategories, setExpandedSubCategories] = useState<Set<string>>(
    new Set(
      categories.flatMap((c) =>
        c.sub_categories.slice(0, 1).map((s) => `${c.category_code}_${s.sub_code}`)
      )
    )
  );

  const toggleCategory = (code: string) => {
    setExpandedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(code)) {
        next.delete(code);
      } else {
        next.add(code);
      }
      return next;
    });
  };

  const toggleSubCategory = (categoryCode: string, subCode: string) => {
    const key = `${categoryCode}_${subCode}`;
    setExpandedSubCategories((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  return (
    <div className="h-full overflow-y-auto">
      <div className="p-3 space-y-1">
        {categories.map((category) => {
          const Icon = categoryIcons[category.category_code] || BarChart3;
          const isExpanded = expandedCategories.has(category.category_code);
          const isActive = activeCategory === category.category_code;

          return (
            <div key={category.category_code}>
              {/* 分类标题 */}
              <div
                className={clsx(
                  'flex items-center gap-2 px-2.5 py-2 rounded-lg cursor-pointer transition-colors',
                  isActive
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-slate-600 hover:bg-slate-50'
                )}
                onClick={() => {
                  onCategoryChange(category.category_code);
                  toggleCategory(category.category_code);
                }}
              >
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    toggleCategory(category.category_code);
                  }}
                  className="w-4 h-4 flex items-center justify-center text-slate-400"
                >
                  {isExpanded ? (
                    <ChevronDown className="w-3.5 h-3.5" />
                  ) : (
                    <ChevronRight className="w-3.5 h-3.5" />
                  )}
                </button>
                <Icon className="w-4 h-4 flex-shrink-0" />
                <span className="text-xs font-bold text-slate-400">{category.category_no}</span>
                <span className="text-sm font-medium flex-1 truncate">{category.category_name}</span>
                <span className={clsx(
                  'w-1.5 h-1.5 rounded-full flex-shrink-0',
                  levelDotColors[category.overall_level]
                )} />
              </div>

              {/* 子分类列表 */}
              {isExpanded && (
                <div className="ml-4 mt-1 space-y-0.5">
                  {category.sub_categories.map((sub: RiskSubCategory) => {
                    const subKey = `${category.category_code}_${sub.sub_code}`;
                    const isSubExpanded = expandedSubCategories.has(subKey);
                    const isSubActive =
                      activeCategory === category.category_code &&
                      activeSubCategory === sub.sub_code;

                    return (
                      <div key={sub.sub_code}>
                        {/* 子分类标题 */}
                        <div
                          className={clsx(
                            'flex items-center gap-2 px-2 py-1.5 rounded-md cursor-pointer transition-colors text-sm',
                            isSubActive
                              ? 'bg-primary-50/50 text-primary-700 font-medium'
                              : 'text-slate-500 hover:bg-slate-50 hover:text-slate-700'
                          )}
                          onClick={() => {
                            if (activeCategory !== category.category_code) {
                              onCategoryChange(category.category_code);
                            }
                            onSubCategoryChange(sub.sub_code);
                            toggleSubCategory(category.category_code, sub.sub_code);
                          }}
                        >
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleSubCategory(category.category_code, sub.sub_code);
                            }}
                            className="w-3.5 h-3.5 flex items-center justify-center text-slate-300"
                          >
                            {isSubExpanded ? (
                              <ChevronDown className="w-3 h-3" />
                            ) : (
                              <ChevronRight className="w-3 h-3" />
                            )}
                          </button>
                          <span className="flex-1 truncate">{sub.sub_name}</span>
                          <span className="text-xs text-slate-400">{sub.risk_count}</span>
                          <span className={clsx(
                            'w-1.5 h-1.5 rounded-full flex-shrink-0',
                            levelDotColors[sub.overall_level]
                          )} />
                        </div>

                        {/* 检测项列表 */}
                        {isSubExpanded && (
                          <div className="ml-5 mt-0.5 space-y-0.5">
                            {sub.items.map((item) => {
                              const isItemActive = activeItemId === item.item_id;
                              return (
                                <div
                                  key={item.item_id}
                                  className={clsx(
                                    'flex items-center gap-2 px-2 py-1.5 rounded-md cursor-pointer transition-colors text-xs',
                                    isItemActive
                                      ? 'bg-primary-100/50 text-primary-700 font-medium'
                                      : 'text-slate-400 hover:bg-slate-50 hover:text-slate-600'
                                  )}
                                  onClick={() => {
                                    if (activeCategory !== category.category_code) {
                                      onCategoryChange(category.category_code);
                                    }
                                    if (activeSubCategory !== sub.sub_code) {
                                      onSubCategoryChange(sub.sub_code);
                                    }
                                    onItemChange(item.item_id);
                                  }}
                                >
                                  <span className={clsx(
                                    'w-1.5 h-1.5 rounded-full flex-shrink-0',
                                    levelDotColors[item.risk_level]
                                  )} />
                                  <span className="flex-1 truncate">{item.item_name}</span>
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* 图例说明 */}
      <div className="px-4 py-3 border-t border-slate-100 mt-2 bg-slate-50/30">
        <div className="text-xs text-slate-400 mb-2">风险等级说明</div>
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-red-500" />
            <span className="text-slate-500">高风险</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-orange-500" />
            <span className="text-slate-500">中风险</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-amber-500" />
            <span className="text-slate-500">需关注</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span className="text-slate-500">正常</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default RiskCategoryTree;
