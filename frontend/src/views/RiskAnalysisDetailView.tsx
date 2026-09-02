import { useParams, useNavigate } from 'react-router-dom';
import { useEffect, useRef, useMemo, useState } from 'react';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import RiskCategoryTree from '@/components/riskReport/RiskCategoryTree';
import EnterpriseInfoCard from '@/components/riskReport/EnterpriseInfoCard';
import RiskSummaryCard from '@/components/riskReport/RiskSummaryCard';
import RiskCategorySection from '@/components/riskReport/RiskCategorySection';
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
  AlertCircle,
  RotateCcw,
} from 'lucide-react';
import clsx from 'clsx';
import { exportRiskAsHtml, triggerPrint } from '@/utils/export';
import { useUIStore } from '@/stores/useUIStore';

function RiskAnalysisDetailView() {
  const navigate = useNavigate();
  const { reportId } = useParams<{ reportId: string }>();
  const {
    detail,
    detailLoading,
    detailError,
    activeCategory,
    activeSubCategory,
    activeItemId,
    fetchDetail,
    fetchOverview,
    setActiveCategory,
    setActiveSubCategory,
    setActiveItemId,
    refreshReport,
  } = useRiskReportStore();
  const { showToast } = useUIStore();
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    if (reportId) {
      const id = Number(reportId);
      fetchDetail(id);
      fetchOverview(id);
    }
  }, [reportId, fetchDetail, fetchOverview]);

  const isClickScrollingRef = useRef(false);
  const visibleItemsRef = useRef<Set<number>>(new Set());
  const observerRef = useRef<IntersectionObserver | null>(null);

  const levelConfig: Record<string, { label: string; variant: 'success' | 'warning' | 'danger' | 'info' | 'default' | 'primary' }> = {
    high: { label: '高风险', variant: 'danger' },
    medium: { label: '中风险', variant: 'warning' },
    warning: { label: '需关注', variant: 'warning' },
    normal: { label: '正常', variant: 'success' },
  };

  const overallConfig = useMemo(() => {
    return levelConfig[detail?.overall_level || 'medium'] || levelConfig.medium;
  }, [detail?.overall_level]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await refreshReport();
    setRefreshing(false);
    showToast('风险报告已刷新', 'success');
  };

  const handleExport = () => {
    if (!detail) return;
    try {
      exportRiskAsHtml(detail);
      showToast('风险报告导出成功', 'success');
    } catch {
      showToast('导出失败，请重试', 'error');
    }
  };

  const handlePrint = () => {
    triggerPrint();
  };

  useEffect(() => {
    if (!detail) return;

    const main = document.querySelector('main');
    if (!main) return;

    let updateTimer: number | null = null;

    const updateActiveFromVisible = () => {
      const visibleIds = Array.from(visibleItemsRef.current);
      if (visibleIds.length === 0) return;

      const sortedItems = visibleIds
        .map((id) => {
          const el = document.getElementById(`item-${id}`);
          if (!el) return null;
          const rect = el.getBoundingClientRect();
          return { id, top: rect.top };
        })
        .filter((x): x is { id: number; top: number } => x !== null)
        .sort((a, b) => a.top - b.top);

      if (sortedItems.length === 0) return;

      const topItemId = sortedItems[0].id;

      for (const cat of detail.categories) {
        for (const sub of cat.sub_categories) {
          if (sub.items.some((i) => i.item_id === topItemId)) {
            setActiveCategory(cat.category_code);
            setActiveSubCategory(sub.sub_code);
            setActiveItemId(topItemId);
            return;
          }
        }
      }
    };

    const observer = new IntersectionObserver(
      (entries) => {
        if (isClickScrollingRef.current) return;

        entries.forEach((entry) => {
          const idStr = entry.target.id.replace('item-', '');
          const id = parseInt(idStr, 10);
          if (isNaN(id)) return;

          if (entry.isIntersecting) {
            visibleItemsRef.current.add(id);
          } else {
            visibleItemsRef.current.delete(id);
          }
        });

        if (updateTimer) window.clearTimeout(updateTimer);
        updateTimer = window.setTimeout(updateActiveFromVisible, 100);
      },
      {
        root: main,
        rootMargin: '-100px 0px -65% 0px',
        threshold: 0,
      }
    );

    detail.categories.forEach((cat) => {
      cat.sub_categories.forEach((sub) => {
        sub.items.forEach((item) => {
          const el = document.getElementById(`item-${item.item_id}`);
          if (el) observer.observe(el);
        });
      });
    });

    observerRef.current = observer;

    return () => {
      observer.disconnect();
      if (updateTimer) window.clearTimeout(updateTimer);
      visibleItemsRef.current.clear();
    };
  }, [detail, setActiveCategory, setActiveSubCategory, setActiveItemId]);

  const scrollToCategory = (code: string) => {
    isClickScrollingRef.current = true;
    setActiveCategory(code as any);
    setTimeout(() => {
      const element = document.getElementById(`category-${code}`);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
      setTimeout(() => {
        isClickScrollingRef.current = false;
      }, 600);
    }, 50);
  };

  const scrollToSubCategory = (code: string) => {
    isClickScrollingRef.current = true;
    setActiveSubCategory(code);
    setTimeout(() => {
      const element = document.getElementById(`subcategory-${code}`);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
      setTimeout(() => {
        isClickScrollingRef.current = false;
      }, 600);
    }, 50);
  };

  const scrollToItem = (id: number) => {
    isClickScrollingRef.current = true;
    setActiveItemId(id);
    setTimeout(() => {
      const element = document.getElementById(`item-${id}`);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
      setTimeout(() => {
        isClickScrollingRef.current = false;
      }, 600);
    }, 50);
  };

  const riskSummaryItems = useMemo(() => {
    if (!detail?.categories) return [];
    return detail.categories.map((cat) => ({
      category_code: cat.category_code,
      category_name: cat.category_name,
      total_count: cat.total_count,
      high_count: cat.sub_categories.reduce(
        (sum, sub) => sum + sub.items.filter((i) => i.risk_level === 'high').length,
        0
      ),
      medium_count: cat.sub_categories.reduce(
        (sum, sub) => sum + sub.items.filter((i) => i.risk_level === 'medium').length,
        0
      ),
      warning_count: cat.sub_categories.reduce(
        (sum, sub) => sum + sub.items.filter((i) => i.risk_level === 'warning').length,
        0
      ),
      normal_count: cat.sub_categories.reduce(
        (sum, sub) => sum + sub.items.filter((i) => i.risk_level === 'normal').length,
        0
      ),
      overall_level: cat.overall_level,
    }));
  }, [detail?.categories]);

  if (detailLoading) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="text-slate-500">加载中...</div>
      </div>
    );
  }

  if (detailError || !detail) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-red-50 flex items-center justify-center">
            <AlertCircle className="w-8 h-8 text-red-500" />
          </div>
          <div className="text-slate-700 font-medium mb-2">
            {detailError ? '加载失败' : '暂无数据'}
          </div>
          <div className="text-sm text-slate-500 mb-4">
            {detailError || '风险报告数据不存在'}
          </div>
          <Button
            variant="primary"
            size="sm"
            onClick={() => reportId && fetchDetail(Number(reportId))}
            leftIcon={<RotateCcw className="w-4 h-4" />}
          >
            重新加载
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      <Header
        title={detail.report_title}
        subtitle={`${detail.enterprise_info.enterprise_name} · ${detail.generated_at}`}
        onBack={() => navigate('/reports?type=risk')}
        actions={
          <>
            <Badge variant={overallConfig.variant} size="sm" dot>
              整体风险：{overallConfig.label}
            </Badge>
            <Button
              variant="ghost"
              size="md"
              onClick={handleRefresh}
              disabled={refreshing || detailLoading}
              title="重新生成"
            >
              <RefreshCw className={clsx('w-4 h-4', (refreshing || detailLoading) && 'animate-spin')} />
            </Button>
            <Button variant="ghost" size="md" title="下载报告" onClick={handleExport}>
              <Download className="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="md" title="打印" onClick={handlePrint}>
              <Printer className="w-4 h-4" />
            </Button>
          </>
        }
      />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="page-container">
        <div className="flex flex-col lg:flex-row gap-6">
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
                  onCategoryChange={scrollToCategory}
                  onSubCategoryChange={scrollToSubCategory}
                  onItemChange={scrollToItem}
                />
              </div>
            </Card>
          </div>

          <div className="flex-1 space-y-6 md:space-y-8 min-w-0">
            <EnterpriseInfoCard info={detail.enterprise_info} variant="full" />

            <RiskSummaryCard
              items={riskSummaryItems}
              totalRiskCount={detail.total_risk_count}
              overallLevel={detail.overall_level}
            />

            {detail.categories.map((category) => (
              <RiskCategorySection
                key={category.category_code}
                category={category}
              />
            ))}

            <Card className="overflow-hidden" id="conclusion">
              <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-4 md:px-6 py-3 md:py-4 border-b border-emerald-100">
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
                    {detail.improvement_suggestions?.map((suggestion, index) => (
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
          </div>
        </div>
        </div>
      </div>
    </div>
  );
}

export default RiskAnalysisDetailView;
