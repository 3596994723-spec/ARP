import { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Shield,
  TrendingUp,
  TrendingDown,
  Activity,
  FileText,
  Search,
  RefreshCw,
  ChevronRight,
  Lightbulb,
  Target,
  Zap,
} from 'lucide-react';
import clsx from 'clsx';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import Badge from '@/components/common/Badge';
import SearchInput from '@/components/common/SearchInput';
import Modal from '@/components/common/Modal';
import EmptyState from '@/components/common/EmptyState';
import PieChart from '@/components/charts/PieChart';
import VBarChart from '@/components/charts/BarChart';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import { useReportStore } from '@/stores/useReportStore';
import { useUIStore } from '@/stores/useUIStore';
import type { RiskCategoryCode, RiskLevel } from '@/types';

const severityTabs = [
  { key: 'all', label: '全部' },
  { key: 'high', label: '高风险' },
  { key: 'medium', label: '中风险' },
  { key: 'warning', label: '需关注' },
  { key: 'normal', label: '正常' },
];

const levelConfig: Record<string, { label: string; variant: 'success' | 'warning' | 'danger' | 'info' | 'default' | 'primary'; color: string }> = {
  high: { label: '高风险', variant: 'danger', color: '#ef4444' },
  medium: { label: '中风险', variant: 'warning', color: '#f59e0b' },
  warning: { label: '需关注', variant: 'warning', color: '#f97316' },
  normal: { label: '正常', variant: 'success', color: '#10b981' },
};

interface RiskAnalysisPanelProps {
  taskId: number | null;
}

function RiskAnalysisPanel({ taskId }: RiskAnalysisPanelProps) {
  const navigate = useNavigate();
  const { showToast } = useUIStore();
  const { reportList, fetchReportList } = useReportStore();
  const {
    detail,
    detailLoading,
    detailError,
    fetchDetail,
    fetchOverview,
  } = useRiskReportStore();

  const [severityFilter, setSeverityFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [searchKeyword, setSearchKeyword] = useState('');
  const [selectedItem, setSelectedItem] = useState<any>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [hasLoaded, setHasLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  // 根据 taskId 找到对应的风险报告
  const riskReport = useMemo(() => {
    if (!taskId) return null;
    return reportList.find(
      (r: any) => r.task_id === taskId && r.report_type === 'risk'
    );
  }, [taskId, reportList]);

  const riskReportId = (riskReport as any)?.report_id || null;

  // 切换到该Tab时才加载数据
  useEffect(() => {
    if (!hasLoaded) {
      fetchReportList();
      setHasLoaded(true);
    }
  }, [hasLoaded, fetchReportList]);

  // 当找到风险报告ID时加载详情
  useEffect(() => {
    if (riskReportId) {
      fetchDetail(riskReportId);
      fetchOverview(riskReportId);
    }
  }, [riskReportId, fetchDetail, fetchOverview]);

  // 监听分析完成事件
  useEffect(() => {
    const handler = (e: Event) => {
      const { taskId: completedTaskId } = (e as CustomEvent).detail || {};
      if (completedTaskId && completedTaskId === taskId) {
        fetchReportList();
      }
    };
    window.addEventListener('analysis-complete', handler);
    return () => window.removeEventListener('analysis-complete', handler);
  }, [taskId, fetchReportList]);

  // 分类Tab
  const categoryTabs = useMemo(() => {
    const tabs = [{ key: 'all', label: '全部分类' }];
    if (detail?.categories) {
      detail.categories.forEach((cat: any) => {
        tabs.push({ key: cat.category_code, label: cat.category_name });
      });
    }
    return tabs;
  }, [detail?.categories]);

  // 扁平化所有风险项
  const allRiskItems = useMemo(() => {
    if (!detail?.categories) return [];
    const items: any[] = [];
    detail.categories.forEach((cat: any) => {
      cat.sub_categories.forEach((sub: any) => {
        sub.items.forEach((item: any) => {
          items.push({
            ...item,
            category_code: cat.category_code,
            category_name: cat.category_name,
            sub_code: sub.sub_code,
            sub_name: sub.sub_name,
          });
        });
      });
    });
    return items;
  }, [detail?.categories]);

  // 筛选后的风险项
  const filteredItems = allRiskItems.filter((item) => {
    const severityMatch = severityFilter === 'all' || item.risk_level === severityFilter;
    const categoryMatch = categoryFilter === 'all' || item.category_code === categoryFilter;
    const keywordMatch =
      !searchKeyword ||
      item.item_name.toLowerCase().includes(searchKeyword.toLowerCase()) ||
      item.description.toLowerCase().includes(searchKeyword.toLowerCase());
    return severityMatch && categoryMatch && keywordMatch;
  });

  // 风险等级分布数据
  const levelDistribution = useMemo(() => {
    const counts: Record<string, number> = { high: 0, medium: 0, warning: 0, normal: 0 };
    allRiskItems.forEach((item) => {
      const level = item.risk_level || 'normal';
      counts[level] = (counts[level] || 0) + 1;
    });
    return Object.entries(counts)
      .filter(([, v]) => v > 0)
      .map(([key, value]) => ({
        name: levelConfig[key]?.label || key,
        value,
        color: levelConfig[key]?.color || '#94a3b8',
      }));
  }, [allRiskItems]);

  // 分类风险分布数据
  const categoryDistribution = useMemo(() => {
    if (!detail?.categories) return [];
    return detail.categories.map((cat: any) => ({
      name: cat.category_name,
      value: cat.total_count,
    }));
  }, [detail?.categories]);

  // 统计数据
  const stats = useMemo(() => {
    const total = allRiskItems.length;
    const high = allRiskItems.filter((i) => i.risk_level === 'high').length;
    const medium = allRiskItems.filter((i) => i.risk_level === 'medium').length;
    const warning = allRiskItems.filter((i) => i.risk_level === 'warning').length;
    const normal = allRiskItems.filter((i) => i.risk_level === 'normal').length;
    return { total, high, medium, warning, normal };
  }, [allRiskItems]);

  const overallLevel = detail?.overall_level || 'normal';
  const overallConfig = levelConfig[overallLevel] || levelConfig.normal;

  const handleOpenDetail = (item: any) => {
    setSelectedItem(item);
    setDetailOpen(true);
  };

  const handleRefresh = async () => {
    if (!riskReportId) return;
    setRefreshing(true);
    try {
      await Promise.all([fetchDetail(riskReportId), fetchOverview(riskReportId)]);
      showToast('风险分析已刷新', 'success');
    } catch {
      showToast('刷新失败', 'error');
    } finally {
      setRefreshing(false);
    }
  };

  const handleGoToFullReport = () => {
    if (riskReportId) {
      navigate(`/reports/${riskReportId}/risk`);
    }
  };

  // 加载状态
  if (detailLoading && !detail) {
    return (
      <div className="flex items-center justify-center py-16 sm:py-20">
        <div className="text-center">
          <div className="w-10 h-10 border-4 border-amber-200 border-t-amber-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-500">正在加载风险分析数据...</p>
        </div>
      </div>
    );
  }

  // 无风险报告
  if (!riskReport || !detail) {
    return (
      <Card>
        <EmptyState
          type="no-data"
          title="暂无风险分析数据"
          description="生成风险分析报告后即可查看详细风险评估"
          action={
            <Button
              variant="primary"
              onClick={() => navigate('/reports?type=risk')}
              leftIcon={<FileText className="w-4 h-4" />}
              size="sm"
            >
              查看风险报告
            </Button>
          }
        />
      </Card>
    );
  }

  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 项目信息 */}
      <Card className="p-4 sm:p-5 bg-gradient-to-r from-amber-50/50 to-slate-50 border-amber-100">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-amber-100 flex items-center justify-center flex-shrink-0">
              <Shield className="w-5 h-5 text-amber-600" />
            </div>
            <div className="min-w-0">
              <h2 className="text-base sm:text-lg font-semibold text-slate-900 truncate">
                {detail.enterprise_info?.enterprise_name || (riskReport as any)?.enterprise_name || '待分析公司'}
              </h2>
              <p className="text-xs sm:text-sm text-slate-500">
                报告期间：{(riskReport as any)?.report_period || detail.generated_at?.split('T')[0] || '--'} · 共 {stats.total} 项风险评估，整体{' '}
                {overallConfig.label}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 self-start sm:self-auto">
            <Badge variant={overallConfig.variant as any} dot size="sm">
              整体风险：{overallConfig.label}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleRefresh}
              disabled={refreshing}
              leftIcon={<RefreshCw className={clsx('w-4 h-4', refreshing && 'animate-spin')} />}
            >
              <span className="hidden sm:inline">刷新</span>
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleGoToFullReport}
              rightIcon={<ChevronRight className="w-4 h-4" />}
            >
              <span className="hidden sm:inline">完整报告</span>
              <span className="sm:hidden">详情</span>
            </Button>
          </div>
        </div>
      </Card>

      {/* 统计卡片 */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <Card className="p-4 sm:p-5">
          <div className="flex items-center justify-between mb-1.5 sm:mb-2">
            <p className="text-xs sm:text-sm text-slate-500">风险总数</p>
            <Activity className="w-4 h-4 sm:w-5 sm:h-5 text-primary-500" />
          </div>
          <p className="text-xl sm:text-2xl font-bold text-slate-900">{stats.total}</p>
          <p className="text-xs text-slate-400 mt-1">项风险指标评估</p>
        </Card>
        <Card className="p-4 sm:p-5">
          <div className="flex items-center justify-between mb-1.5 sm:mb-2">
            <p className="text-xs sm:text-sm text-slate-500">高风险</p>
            <AlertTriangle className="w-4 h-4 sm:w-5 sm:h-5 text-red-500" />
          </div>
          <p className="text-xl sm:text-2xl font-bold text-red-600">{stats.high}</p>
          <div className="mt-1.5 sm:mt-2 h-1.5 bg-red-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-red-500 rounded-full"
              style={{
                width: `${stats.total ? (stats.high / stats.total) * 100 : 0}%`,
              }}
            />
          </div>
        </Card>
        <Card className="p-4 sm:p-5">
          <div className="flex items-center justify-between mb-1.5 sm:mb-2">
            <p className="text-xs sm:text-sm text-slate-500">中风险</p>
            <TrendingUp className="w-4 h-4 sm:w-5 sm:h-5 text-amber-500" />
          </div>
          <p className="text-xl sm:text-2xl font-bold text-amber-600">{stats.medium}</p>
          <div className="mt-1.5 sm:mt-2 h-1.5 bg-amber-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-amber-500 rounded-full"
              style={{
                width: `${stats.total ? (stats.medium / stats.total) * 100 : 0}%`,
              }}
            />
          </div>
        </Card>
        <Card className="p-4 sm:p-5">
          <div className="flex items-center justify-between mb-1.5 sm:mb-2">
            <p className="text-xs sm:text-sm text-slate-500">正常项</p>
            <Shield className="w-4 h-4 sm:w-5 sm:h-5 text-emerald-500" />
          </div>
          <p className="text-xl sm:text-2xl font-bold text-emerald-600">{stats.normal}</p>
          <p className="text-xs text-slate-400 mt-1">
            {stats.total ? Math.round((stats.normal / stats.total) * 100) : 0}% 正常率
          </p>
        </Card>
      </div>

      {/* 数据可视化 */}
      {allRiskItems.length > 0 && (
        <div className="grid sm:grid-cols-2 gap-4 sm:gap-6">
          <Card className="p-4 sm:p-5">
            <PieChart
              title="风险等级分布"
              data={levelDistribution}
              height={220}
            />
          </Card>
          <Card className="p-4 sm:p-5">
            <VBarChart
              title="风险分类分布"
              data={categoryDistribution}
              height={220}
              layout="vertical"
              unit="项"
            />
          </Card>
        </div>
      )}

      {/* 操作栏 */}
      <div className="flex items-center justify-between gap-3">
        <div className="text-xs sm:text-sm text-slate-500">
          共{' '}
          <span className="font-medium text-slate-700">{filteredItems.length}</span>{' '}
          项风险
        </div>
      </div>

      {/* 筛选栏 */}
      <Card className="pt-4 sm:pt-5 pb-3 sm:pb-4 px-3 sm:px-4 space-y-3 sm:space-y-4">
        <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0">
          <Tabs
            tabs={severityTabs}
            activeKey={severityFilter}
            onChange={setSeverityFilter}
            variant="pills"
            size="sm"
            className="min-w-max"
          />
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <div className="flex-1">
            <SearchInput
              value={searchKeyword}
              onChange={setSearchKeyword}
              placeholder="搜索风险项..."
              className="w-full"
            />
          </div>
        </div>

        <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0">
          <Tabs
            tabs={categoryTabs}
            activeKey={categoryFilter}
            onChange={setCategoryFilter}
            variant="underline"
            size="sm"
            className="min-w-max"
          />
        </div>
      </Card>

      {/* 风险项列表 */}
      {filteredItems.length === 0 ? (
        <Card>
          <EmptyState
            type="no-results"
            title="未找到风险项"
            description="当前筛选条件下没有风险记录"
          />
        </Card>
      ) : (
        <div className="grid sm:grid-cols-2 gap-3 sm:gap-4">
          {filteredItems.map((item) => {
            const levelCfg = levelConfig[item.risk_level] || levelConfig.normal;
            return (
              <Card
                key={item.item_id}
                className="p-3 sm:p-4 cursor-pointer hover:shadow-md transition-shadow group"
                onClick={() => handleOpenDetail(item)}
              >
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h4 className="text-sm sm:text-base font-medium text-slate-800 group-hover:text-primary-600 transition-colors line-clamp-2">
                    {item.item_name}
                  </h4>
                  <Badge variant={levelCfg.variant as any} dot size="sm" className="flex-shrink-0">
                    {levelCfg.label}
                  </Badge>
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-500 mb-2">
                  <span className="px-1.5 py-0.5 bg-slate-100 rounded">
                    {item.category_name}
                  </span>
                  <span className="text-slate-300">·</span>
                  <span className="truncate">{item.sub_name}</span>
                </div>
                <p className="text-xs sm:text-sm text-slate-600 line-clamp-2 mb-3">
                  {item.description}
                </p>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-400">点击查看详情</span>
                  <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-primary-500 group-hover:translate-x-0.5 transition-all" />
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* 总体结论 */}
      {detail?.overall_conclusion && (
        <Card className="overflow-hidden">
          <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-4 md:px-5 py-3 border-b border-emerald-100">
            <div className="flex items-center gap-2">
              <Lightbulb className="w-4 h-4 text-emerald-600" />
              <span className="text-sm font-semibold text-emerald-700">总体结论与改进建议</span>
            </div>
          </div>
          <div className="p-4 md:p-5">
            <p className="text-sm text-slate-600 leading-relaxed">
              {detail.overall_conclusion}
            </p>
            {detail.improvement_suggestions?.length > 0 && (
              <div className="mt-4">
                <div className="text-sm font-medium text-slate-700 mb-3">改进建议</div>
                <div className="space-y-2">
                  {detail.improvement_suggestions.slice(0, 3).map((suggestion: string, index: number) => (
                    <div
                      key={index}
                      className="flex items-start gap-3 p-3 bg-gradient-to-r from-emerald-50/50 to-teal-50/50 rounded-lg border border-emerald-100"
                    >
                      <span className="w-6 h-6 rounded-full bg-emerald-500 text-white text-xs font-medium flex items-center justify-center flex-shrink-0">
                        {index + 1}
                      </span>
                      <span className="text-sm text-slate-700">{suggestion}</span>
                    </div>
                  ))}
                  {detail.improvement_suggestions.length > 3 && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={handleGoToFullReport}
                      rightIcon={<ChevronRight className="w-4 h-4" />}
                    >
                      查看全部 {detail.improvement_suggestions.length} 条建议
                    </Button>
                  )}
                </div>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* 详情弹窗 */}
      <Modal
        open={detailOpen}
        onClose={() => setDetailOpen(false)}
        title="风险详情"
        size="lg"
      >
        {selectedItem && (
          <div className="space-y-4 sm:space-y-5">
            {/* 风险信息 */}
            <div
              className={clsx(
                'rounded-xl p-3 sm:p-4 border',
                selectedItem.risk_level === 'high' && 'bg-red-50 border-red-100',
                selectedItem.risk_level === 'medium' && 'bg-amber-50 border-amber-100',
                selectedItem.risk_level === 'warning' && 'bg-orange-50 border-orange-100',
                (selectedItem.risk_level === 'normal' || !levelConfig[selectedItem.risk_level]) &&
                  'bg-emerald-50 border-emerald-100'
              )}
            >
              <div className="flex items-center gap-2 mb-2 flex-wrap">
                <AlertTriangle
                  className={clsx(
                    'w-5 h-5 flex-shrink-0',
                    selectedItem.risk_level === 'high' && 'text-red-500',
                    selectedItem.risk_level === 'medium' && 'text-amber-500',
                    selectedItem.risk_level === 'warning' && 'text-orange-500',
                    (selectedItem.risk_level === 'normal' || !levelConfig[selectedItem.risk_level]) &&
                      'text-emerald-500'
                  )}
                />
                <span className="font-semibold text-slate-800">
                  {selectedItem.item_name}
                </span>
                <Badge
                  variant={(levelConfig[selectedItem.risk_level]?.variant || 'default') as any}
                  dot
                >
                  {levelConfig[selectedItem.risk_level]?.label || '未知'}
                </Badge>
              </div>
              <div className="flex items-center gap-2 text-xs text-slate-500 mb-2">
                <span className="px-1.5 py-0.5 bg-white/60 rounded">
                  {selectedItem.category_name}
                </span>
                <span className="text-slate-300">·</span>
                <span>{selectedItem.sub_name}</span>
              </div>
              <p className="text-sm text-slate-600">{selectedItem.description}</p>
            </div>

            {/* 风险详情 */}
            {selectedItem.detail && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-3">详细说明</h4>
                <div className="bg-slate-50 rounded-xl p-3 sm:p-4">
                  <p className="text-sm text-slate-600 leading-relaxed whitespace-pre-wrap">
                    {selectedItem.detail}
                  </p>
                </div>
              </div>
            )}

            {/* 影响程度 */}
            {selectedItem.impact && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-3">影响分析</h4>
                <div className="bg-blue-50 rounded-xl p-3 sm:p-4 border border-blue-100">
                  <p className="text-sm text-blue-700 leading-relaxed">
                    {selectedItem.impact}
                  </p>
                </div>
              </div>
            )}

            {/* 建议措施 */}
            {selectedItem.suggestion && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-3">建议措施</h4>
                <div className="bg-emerald-50 rounded-xl p-3 sm:p-4 border border-emerald-100">
                  <p className="text-sm text-emerald-700 leading-relaxed">
                    {selectedItem.suggestion}
                  </p>
                </div>
              </div>
            )}

            {/* 相关指标 */}
            {selectedItem.related_metrics?.length > 0 && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-3">相关指标</h4>
                <div className="flex flex-wrap gap-2">
                  {selectedItem.related_metrics.map((metric: string, idx: number) => (
                    <span
                      key={idx}
                      className="px-2.5 py-1 bg-slate-100 text-slate-600 text-xs rounded-md"
                    >
                      {metric}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}

export default RiskAnalysisPanel;
