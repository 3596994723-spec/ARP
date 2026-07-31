import type { RiskCategory } from '@/types';
import RiskSubCategorySection from './RiskSubCategorySection';
import Card from '@/components/common/Card';
import Badge from '@/components/common/Badge';
import { BarChart3, FileCheck, Sparkles, TrendingUp, Info } from 'lucide-react';
import clsx from 'clsx';

interface RiskCategorySectionProps {
  category: RiskCategory;
}

const categoryConfig: Record<string, {
  gradient: string;
  borderColor: string;
  iconColor: string;
  icon: any;
}> = {
  indicator: {
    gradient: 'from-violet-50 to-purple-50',
    borderColor: 'border-violet-100',
    iconColor: 'text-violet-600',
    icon: BarChart3,
  },
  articulation: {
    gradient: 'from-emerald-50 to-teal-50',
    borderColor: 'border-emerald-100',
    iconColor: 'text-emerald-600',
    icon: FileCheck,
  },
  data_quality: {
    gradient: 'from-amber-50 to-orange-50',
    borderColor: 'border-amber-100',
    iconColor: 'text-amber-600',
    icon: Sparkles,
  },
  comprehensive: {
    gradient: 'from-blue-50 to-indigo-50',
    borderColor: 'border-blue-100',
    iconColor: 'text-blue-600',
    icon: TrendingUp,
  },
};

const levelVariantMap: Record<string, 'success' | 'warning' | 'danger' | 'info' | 'default' | 'primary'> = {
  high: 'danger',
  medium: 'warning',
  warning: 'warning',
  normal: 'success',
};

function RiskCategorySection({ category }: RiskCategorySectionProps) {
  const config = categoryConfig[category.category_code] || categoryConfig.indicator;
  const Icon = config.icon;

  // 从 category_no 中提取数字编号（如 "NO.1" -> "1"）
  const categoryNum = category.category_no.replace(/[^0-9]/g, '');

  const sectionId = `category-${category.category_code}`;

  return (
    <Card className="overflow-hidden scroll-mt-20" id={sectionId}>
      {/* 分类标题栏 */}
      <div className={clsx(
        'bg-gradient-to-r px-4 md:px-6 py-3 md:py-4 border-b',
        config.gradient,
        config.borderColor
      )}>
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className={clsx(
              'w-9 h-9 md:w-10 md:h-10 rounded-lg bg-white/80 flex items-center justify-center flex-shrink-0 shadow-sm'
            )}>
              <Icon className={clsx('w-5 h-5', config.iconColor)} />
            </div>
            <div className="min-w-0 flex-1">
              <h2 className="text-base md:text-lg font-bold text-slate-800 truncate flex items-center gap-2">
                <span className={clsx(
                  'text-sm md:text-base font-bold flex-shrink-0',
                  config.iconColor
                )}>
                  {category.category_no}
                </span>
                <span className="truncate">{category.category_name}</span>
              </h2>
            </div>
          </div>
          <Badge variant={levelVariantMap[category.overall_level]} size="sm" dot>
            {category.overall_level === 'high' && '高风险'}
            {category.overall_level === 'medium' && '中风险'}
            {category.overall_level === 'warning' && '需关注'}
            {category.overall_level === 'normal' && '正常'}
          </Badge>
        </div>
      </div>

      {/* 分类说明 */}
      <div className="px-4 md:px-6 py-4 md:py-5 border-b border-slate-100">
        <div className="flex items-start gap-2">
          <Info className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
          <p className="text-sm text-slate-600 leading-relaxed">
            {category.description}
          </p>
        </div>
        <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
          <span>检测项总数：<span className="font-medium text-slate-700">{category.total_count} 项</span></span>
          <span>子分类：<span className="font-medium text-slate-700">{category.sub_categories.length} 个</span></span>
        </div>
      </div>

      {/* 子分类列表 */}
      <div className="p-4 md:p-6 space-y-6 md:space-y-8">
        {category.sub_categories.map((subCategory, index) => (
          <RiskSubCategorySection
            key={subCategory.sub_code}
            subCategory={subCategory}
            categoryNum={categoryNum}
            subIndex={index}
          />
        ))}
      </div>
    </Card>
  );
}

export default RiskCategorySection;
