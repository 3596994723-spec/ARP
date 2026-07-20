import { useParams, useNavigate } from 'react-router-dom';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import RiskCategoryTree from '@/components/riskReport/RiskCategoryTree';
import RiskItemCard from '@/components/riskReport/RiskItemCard';
import EnterpriseInfoCard from '@/components/riskReport/EnterpriseInfoCard';
import Header from '@/components/layout/Header';
import Button from '@/components/common/Button';
import Card from '@/components/common/Card';
import Badge from '@/components/common/Badge';
import {
  RefreshCw,
  Download,
  Printer,
  FileText,
  Lightbulb,
} from 'lucide-react';
import clsx from 'clsx';

function RiskAnalysisDetailView() {
  const navigate = useNavigate();
  const { reportId } = useParams<{ reportId: string }>();
  const {
    detail,
    detailLoading,
    activeCategory,
    activeSubCategory,
    activeItemId,
    setActiveCategory,
    setActiveSubCategory,
    setActiveItemId,
    refreshReport,
  } = useRiskReportStore();

  if (!detail) return null;

  // 获取当前选中的风险项
  const currentCategory = detail.categories.find((c) => c.category_code === activeCategory);
  const currentSubCategory = currentCategory?.sub_categories.find(
    (s) => s.sub_code === activeSubCategory
  );
  const currentItem = currentSubCategory?.items.find((i) => i.item_id === activeItemId);

  const levelConfig: Record<string, { label: string; variant: 'success' | 'warning' | 'danger' | 'info' | 'default' | 'primary' }> = {
    high: { label: '高风险', variant: 'danger' },
    medium: { label: '中风险', variant: 'warning' },
    warning: { label: '需关注', variant: 'warning' },
    normal: { label: '正常', variant: 'success' },
  };

  const overallConfig = levelConfig[detail.overall_level] || levelConfig.medium;

  return (
    <div className="min-h-full">
      <Header
        title={detail.report_title}
        subtitle={`${detail.enterprise_info.enterprise_name} · ${detail.generated_at}`}
        onBack={() => navigate('/risk-report')}
        actions={
          <>
            <Badge variant={overallConfig.variant} size="sm" dot>
              整体风险：{overallConfig.label}
            </Badge>
            <Button
              variant="ghost"
              size="md"
              onClick={() => refreshReport()}
              disabled={detailLoading}
              title="重新生成"
            >
              <RefreshCw className={clsx('w-4 h-4', detailLoading && 'animate-spin')} />
            </Button>
            <Button variant="ghost" size="md" title="下载报告">
              <Download className="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="md" title="打印">
              <Printer className="w-4 h-4" />
            </Button>
          </>
        }
      />

      <div className="page-container">
        <div className="flex flex-col lg:flex-row gap-6">
          {/* 左侧目录 */}
          <div className="w-full lg:w-64 flex-shrink-0">
            <Card className="overflow-hidden lg:sticky lg:top-20">
              <div className="px-4 md:px-5 py-3 border-b border-slate-100 bg-slate-50/50">
                <div className="text-sm font-semibold text-slate-700 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-primary-500" />
                  报告目录
                </div>
              </div>
              <div className="lg:max-h-[calc(100vh-10rem)] lg:overflow-y-auto">
                <RiskCategoryTree
                  categories={detail.categories}
                  activeCategory={activeCategory}
                  activeSubCategory={activeSubCategory}
                  activeItemId={activeItemId}
                  onCategoryChange={(code) => setActiveCategory(code as any)}
                  onSubCategoryChange={(code) => setActiveSubCategory(code)}
                  onItemChange={(id) => setActiveItemId(id)}
                />
              </div>
            </Card>
          </div>

          {/* 右侧内容区 */}
          <div className="flex-1 space-y-4 md:space-y-6 min-w-0">
            {/* 企业信息（简洁版） */}
            <EnterpriseInfoCard info={detail.enterprise_info} variant="compact" />

            {/* 当前分类面包屑 */}
            {currentCategory && (
              <div className="flex items-center gap-2 text-sm flex-wrap">
                <span className="px-2 py-1 bg-primary-100 text-primary-700 rounded-md font-medium text-xs">
                  {currentCategory.category_no}
                </span>
                <span className="text-slate-600 font-medium">{currentCategory.category_name}</span>
                {currentSubCategory && (
                  <>
                    <span className="text-slate-300">/</span>
                    <span className="text-slate-500">{currentSubCategory.sub_name}</span>
                  </>
                )}
              </div>
            )}

            {/* 风险检测项详情 */}
            {currentItem && <RiskItemCard item={currentItem} />}

            {/* 分类说明 */}
            {currentCategory && (
              <Card className="overflow-hidden">
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 px-4 md:px-6 py-3 border-b border-blue-100">
                  <div className="flex items-center gap-2">
                    <Lightbulb className="w-4 h-4 text-blue-600" />
                    <span className="text-sm font-semibold text-blue-700">本类风险说明</span>
                  </div>
                </div>
                <div className="p-4 md:p-6">
                  <p className="text-sm text-slate-600 leading-relaxed">
                    {currentCategory.description}
                  </p>
                  <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-3 md:gap-4 text-center">
                    <div className="p-3 md:p-4 bg-slate-50 rounded-lg">
                      <div className="text-lg md:text-xl font-bold text-slate-800">
                        {currentCategory.total_count}
                      </div>
                      <div className="text-xs text-slate-500 mt-1">检测项数</div>
                    </div>
                    <div className="p-3 md:p-4 bg-slate-50 rounded-lg">
                      <div className="text-lg md:text-xl font-bold text-slate-800">
                        {currentCategory.sub_categories.length}
                      </div>
                      <div className="text-xs text-slate-500 mt-1">子类数量</div>
                    </div>
                    <div className="p-3 md:p-4 bg-slate-50 rounded-lg">
                      <div className={clsx(
                        'text-lg md:text-xl font-bold',
                        currentCategory.overall_level === 'high' && 'text-red-600',
                        currentCategory.overall_level === 'medium' && 'text-orange-600',
                        currentCategory.overall_level === 'warning' && 'text-amber-600',
                        currentCategory.overall_level === 'normal' && 'text-emerald-600'
                      )}>
                        {levelConfig[currentCategory.overall_level]?.label}
                      </div>
                      <div className="text-xs text-slate-500 mt-1">整体风险</div>
                    </div>
                  </div>
                </div>
              </Card>
            )}

            {/* 总结与建议（在综合评估分类下显示） */}
            {activeCategory === 'comprehensive' && (
              <Card className="overflow-hidden">
                <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-4 md:px-6 py-3 border-b border-emerald-100">
                  <div className="flex items-center gap-2">
                    <Lightbulb className="w-4 h-4 text-emerald-600" />
                    <span className="text-sm font-semibold text-emerald-700">总体结论与改进建议</span>
                  </div>
                </div>
                <div className="p-4 md:p-6">
                  <div className="text-sm text-slate-600 leading-relaxed">
                    {detail.overall_conclusion}
                  </div>

                  <div className="mt-4 md:mt-6">
                    <div className="text-sm font-medium text-slate-700 mb-3">改进建议</div>
                    <div className="space-y-2 md:space-y-3">
                      {detail.improvement_suggestions.map((suggestion, index) => (
                        <div
                          key={index}
                          className="flex items-start gap-3 p-3 md:p-4 bg-gradient-to-r from-emerald-50/50 to-teal-50/50 rounded-lg border border-emerald-100"
                        >
                          <span className="w-6 h-6 rounded-full bg-emerald-500 text-white text-xs font-medium flex items-center justify-center flex-shrink-0">
                            {index + 1}
                          </span>
                          <span className="text-sm text-slate-700">{suggestion}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </Card>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default RiskAnalysisDetailView;
