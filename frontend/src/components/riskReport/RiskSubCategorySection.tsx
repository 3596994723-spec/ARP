import type { RiskSubCategory } from '@/types';
import RiskItemCard from './RiskItemCard';
import Badge from '@/components/common/Badge';

interface RiskSubCategorySectionProps {
  subCategory: RiskSubCategory;
  categoryNum: string;
  subIndex: number;
}

const levelVariantMap: Record<string, 'success' | 'warning' | 'danger' | 'info' | 'default' | 'primary'> = {
  high: 'danger',
  medium: 'warning',
  warning: 'warning',
  normal: 'success',
};

function RiskSubCategorySection({ subCategory, categoryNum, subIndex }: RiskSubCategorySectionProps) {
  const sectionId = `subcategory-${subCategory.sub_code}`;
  const subNum = `${categoryNum}.${subIndex + 1}`;

  return (
    <div className="scroll-mt-20" id={sectionId}>
      {/* 子分类标题 */}
      <div className="flex items-center gap-3 mb-4 md:mb-5">
        <span className="inline-flex items-center justify-center w-7 h-7 md:w-8 md:h-8 rounded-lg bg-slate-100 text-slate-700 text-sm font-bold">
          {subNum}
        </span>
        <h3 className="text-base md:text-lg font-semibold text-slate-800">
          {subCategory.sub_name}
        </h3>
        <Badge variant={levelVariantMap[subCategory.overall_level]} size="sm" dot>
          {subCategory.risk_count} 项
        </Badge>
      </div>

      {/* 风险检测项列表 */}
      <div className="space-y-4 md:space-y-5">
        {subCategory.items.map((item) => (
          <div key={item.item_id} id={`item-${item.item_id}`} className="scroll-mt-20">
            <RiskItemCard item={item} showSuggestions={true} />
          </div>
        ))}
      </div>
    </div>
  );
}

export default RiskSubCategorySection;
