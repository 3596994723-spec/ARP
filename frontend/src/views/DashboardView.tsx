import { useState, useEffect, useMemo, useRef } from 'react';
import { BarChart3, Filter, RefreshCw, Download, Info, TrendingUp, TrendingDown, Activity, Shield, AlertTriangle, Zap, DollarSign, Target, ChevronDown, FileText, FileBarChart, ChevronRight, Database, Clock, User, CheckCircle, AlertCircle, Link2, Scale } from 'lucide-react';
import clsx from 'clsx';
import Header from '@/components/layout/Header';
import MetricCard from '@/components/metrics/MetricCard';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import Badge from '@/components/common/Badge';
import { useMetricsStore } from '@/stores/useMetricsStore';
import { useUploadStore } from '@/stores/useUploadStore';
import { useReportStore } from '@/stores/useReportStore';
import Modal from '@/components/common/Modal';
import TrendChart from '@/components/charts/TrendChart';
import VBarChart from '@/components/charts/BarChart';
import PieChart from '@/components/charts/PieChart';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { exportMetricsAsCsv } from '@/utils/export';
import { useUIStore } from '@/stores/useUIStore';
import ConflictDetectionPanel from '@/components/conflict/ConflictDetectionPanel';
import EmptyState from '@/components/common/EmptyState';

const categoryTabs = [
  { key: 'all', label: '全部' },
  { key: 'solvency', label: '偿债能力' },
  { key: 'profitability', label: '盈利能力' },
  { key: 'operation', label: '营运效率' },
  { key: 'growth', label: '成长能力' },
  { key: 'cashflow', label: '现金流' },
  { key: 'debt', label: '债务结构' },
];

function DashboardView() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { currentTaskId, initDemoTask } = useUploadStore();
  const { data, loading, fetchMetrics, openMetricDetail, detailModalOpen, closeMetricDetail, metricDetail } = useMetricsStore();
  const { reportList, fetchReportList } = useReportStore();
  const [activeCategory, setActiveCategory] = useState('all');
  const [refreshing, setRefreshing] = useState(false);
  const { showToast } = useUIStore();
  const [reportSelectorOpen, setReportSelectorOpen] = useState(false);
  const selectorRef = useRef<HTMLDivElement>(null);
  const pageContainerRef = useRef<HTMLDivElement>(null);

  // 页面级 Tab：指标概览 / 冲突检测
  const [dashboardTab, setDashboardTab] = useState<'overview' | 'conflict'>(() => {
    const tab = searchParams.get('tab');
    if (tab === 'conflict') return 'conflict';
    return 'overview';
  });

  // 同步 URL 参数和 Tab 状态
  const handleTabChange = (tab: 'overview' | 'conflict') => {
    setDashboardTab(tab);
    const newParams = new URLSearchParams(searchParams);
    if (tab === 'overview') {
      newParams.delete('tab');
    } else {
      newParams.set('tab', tab);
    }
    setSearchParams(newParams, { replace: true });
  };

  // 点击外部关闭报告选择器
  useEffect(() => {
    if (!reportSelectorOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (selectorRef.current && !selectorRef.current.contains(e.target as Node)) {
        setReportSelectorOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [reportSelectorOpen]);

  useEffect(() => {
    if (!currentTaskId) {
      initDemoTask();
    }
  }, [currentTaskId, initDemoTask]);

  // 监听分析完成事件，自动刷新指标数据
  useEffect(() => {
    const handler = (e: Event) => {
      const { taskId: completedTaskId } = (e as CustomEvent).detail || {};
      const targetTaskId = Number(taskId) || currentTaskId;
      if (completedTaskId && completedTaskId === targetTaskId) {
        fetchMetrics(completedTaskId);
        fetchReportList();
      }
    };
    window.addEventListener('analysis-complete', handler);
    return () => window.removeEventListener('analysis-complete', handler);
  }, [taskId, currentTaskId, fetchMetrics, fetchReportList]);

  useEffect(() => {
    const targetTaskId = Number(taskId) || currentTaskId;
    if (targetTaskId) {
      fetchMetrics(targetTaskId);
    }
  }, [taskId, currentTaskId, fetchMetrics]);

  useEffect(() => {
    fetchReportList();
  }, [fetchReportList]);

  const metrics = data?.metrics || [];
  const metricCategories = data?.metric_categories || [];

  // 获取当前报告信息
  const targetTaskId = Number(taskId) || currentTaskId;
  const currentReport = reportList.find((r: any) => r.task_id === targetTaskId);
  const companyName = (currentReport as any)?.company_name || '';
  const reportPeriod = (currentReport as any)?.report_period || '';
  const reportTitle = (currentReport as any)?.report_title || (currentReport as any)?.title || '';

  // 已完成的报告列表（用于切换）
  // 兼容多种状态字段命名：report_status / status / generation_status
  const completedReports = reportList.filter((r: any) => {
    const status = r.report_status || r.status || r.generation_status || '';
    return status === 'generated' || status === 'completed';
  });

  const filteredMetrics = metrics.filter(
    (m) => activeCategory === 'all' || m.metric_category_key === activeCategory
  ) || [];

  const groupedMetrics = filteredMetrics.reduce((acc, metric) => {
    const key = metric.metric_category_key;
    if (!acc[key]) {
      acc[key] = [];
    }
    acc[key].push(metric);
    return acc;
  }, {} as Record<string, typeof filteredMetrics>);

  // 计算综合财务健康评分
  const healthyCount = data?.healthy_count || 0;
  const warningCount = data?.warning_count || 0;
  const poorCount = data?.poor_count || 0;
  const totalMetrics = data?.total_metrics || 1;
  const healthScore = data?.composite_score || 0;

  // 识别关键风险指标
  const criticalMetrics = metrics.filter((m: any) => m.health_status === 'poor');
  const attentionMetrics = metrics.filter((m: any) => m.health_status === 'warning');

  // 各维度平均评分（直接使用后端返回的 category_scores）
  const categoryScores = useMemo(() => {
    const catScores = data?.category_scores as Record<string, { score: number; grade: string; label: string }> | undefined;
    const catList = data?.metric_categories || [];
    if (!catScores || catList.length === 0) return [];
    return catList.map((cat: any) => ({
      name: cat.category_name || cat.category_key || '未知',
      value: Math.round(catScores[cat.category_key]?.score || 0),
    })).filter((item: any) => item.value > 0);
  }, [data]);

  const handleRefresh = async () => {
    setRefreshing(true);
    const targetTaskId = Number(taskId) || currentTaskId;
    if (targetTaskId) {
      await fetchMetrics(targetTaskId);
    }
    setRefreshing(false);
    showToast('数据已刷新', 'success');
  };

  const handleExport = () => {
    if (metrics.length === 0) {
      showToast('无数据可导出', 'warning');
      return;
    }
    try {
      exportMetricsAsCsv(metrics);
      showToast('指标数据导出成功', 'success');
    } catch {
      showToast('导出失败，请重试', 'error');
    }
  };

  // 切换报告
  const handleSelectReport = (report: any) => {
    const reportTaskId = report.task_id;
    if (reportTaskId === targetTaskId) {
      setReportSelectorOpen(false);
      return;
    }
    navigate(`/dashboard/${reportTaskId}`);
    setReportSelectorOpen(false);
  };

  // 跳转到关联报告
  const handleGoToReport = () => {
    if (currentReport) {
      const reportId = (currentReport as any).report_id || (currentReport as any).id;
      if (reportId) {
        navigate(`/reports/${reportId}`);
      }
    }
  };

  // "了解更多" - 滚动到对应类别的指标区域
  const handleLearnMore = (categoryKey: string) => {
    setActiveCategory(categoryKey);
    // 使用 setTimeout 确保状态更新后再滚动
    setTimeout(() => {
      const categorySection = document.querySelector(`[data-category="${categoryKey}"]`);
      if (categorySection) {
        categorySection.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else if (pageContainerRef.current) {
        // 如果找不到具体类别，滚动到筛选栏下方
        const tabsSection = pageContainerRef.current.querySelector('[data-metrics-tabs]');
        if (tabsSection) {
          tabsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }
    }, 50);
  };

  return (
    <div className="h-full flex flex-col">
      <Header
        title="指标看板"
        actions={
          <>
            {completedReports.length > 0 && (
              <div className="relative" ref={selectorRef}>
                <Button
                  variant="ghost"
                  size="sm"
                  leftIcon={<FileBarChart className="w-4 h-4" />}
                  rightIcon={completedReports.length > 1 ? <ChevronDown className={clsx('w-4 h-4 transition-transform', reportSelectorOpen && 'rotate-180')} /> : undefined}
                  disabled={completedReports.length <= 1}
                  title={completedReports.length <= 1 ? '暂无其他报告可切换' : '切换报告'}
                  onClick={() => {
                    if (completedReports.length > 1) {
                      setReportSelectorOpen(!reportSelectorOpen);
                    }
                  }}
                  className="max-w-[140px] sm:max-w-none"
                >
                  <span className="truncate">
                    {reportTitle || companyName || '选择报告'}
                  </span>
                </Button>
                {reportSelectorOpen && completedReports.length > 1 && (
                  <div className="absolute right-0 top-full mt-1 w-72 sm:w-80 bg-white rounded-lg shadow-xl border border-slate-200 py-1 z-50 max-h-80 overflow-y-auto">
                    {completedReports.map((report: any) => {
                      const reportTaskId = report.task_id;
                      const isActive = reportTaskId === targetTaskId;
                      return (
                        <button
                          key={report.report_id || report.id}
                          onClick={() => handleSelectReport(report)}
                          className={clsx(
                            'w-full px-3 py-2.5 text-left hover:bg-slate-50 transition-colors',
                            isActive && 'bg-primary-50'
                          )}
                        >
                          <div className="flex items-center gap-2">
                            <FileText className={clsx('w-4 h-4 flex-shrink-0', isActive ? 'text-primary-500' : 'text-slate-400')} />
                            <div className="flex-1 min-w-0">
                              <p className={clsx('text-sm font-medium truncate', isActive ? 'text-primary-700' : 'text-slate-700')}>
                                {report.report_title || report.title || report.company_name || '未命名报告'}
                              </p>
                              <p className="text-xs text-slate-400 truncate">
                                {report.report_period || ''}
                              </p>
                            </div>
                            {isActive && (
                              <div className="w-2 h-2 rounded-full bg-primary-500 flex-shrink-0" />
                            )}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
            <Button
              variant="ghost"
              size="sm"
              leftIcon={<RefreshCw className={clsx('w-4 h-4', refreshing && 'animate-spin')} />}
              onClick={handleRefresh}
              disabled={refreshing}
              className="hidden sm:inline-flex"
            >
              刷新
            </Button>
            <Button
              variant="primary"
              size="sm"
              leftIcon={<Download className="w-4 h-4" />}
              onClick={handleExport}
              className="hidden sm:inline-flex"
            >
              导出
            </Button>
            {/* 移动端更多操作按钮 */}
            <div className="sm:hidden relative">
              <Button
                variant="ghost"
                size="sm"
                leftIcon={<Filter className="w-4 h-4" />}
                onClick={handleExport}
              >
                导出
              </Button>
            </div>
          </>
        }
      />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="page-container space-y-4 sm:space-y-6 px-3 sm:px-4 md:px-6 py-4 sm:py-6" ref={pageContainerRef}>
          {/* 页面级 Tab 切换 */}
          <Card className="p-2 sm:p-3">
            <Tabs
              tabs={[
                { key: 'overview', label: '指标概览', icon: <BarChart3 className="w-3.5 h-3.5" /> },
                { key: 'conflict', label: '冲突检测', icon: <Scale className="w-3.5 h-3.5" /> },
              ]}
              activeKey={dashboardTab}
              onChange={(key) => handleTabChange(key as 'overview' | 'conflict')}
              variant="pills"
              size="sm"
              className="min-w-max px-1"
            />
          </Card>

          {dashboardTab === 'overview' ? (
            <>
        {/* 项目信息概览 */}
        {(companyName || reportPeriod || reportTitle) && (
          <Card className="p-4 sm:p-5 bg-gradient-to-r from-primary-50/50 to-slate-50 border-primary-100">
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center flex-shrink-0">
                  <Target className="w-5 h-5 text-primary-600" />
                </div>
                <div className="min-w-0">
                  <h2 className="text-base sm:text-lg font-semibold text-slate-900 truncate">
                    {companyName || reportTitle || '待分析公司'}
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-500">
                    报告期间：{reportPeriod || '--'} · 指标类别：{metricCategories.length || 0}个
                  </p>
                </div>
              </div>
              {currentReport && (
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={handleGoToReport}
                  rightIcon={<ChevronRight className="w-4 h-4" />}
                  className="self-start sm:self-auto w-full sm:w-auto justify-center"
                >
                  查看报告
                </Button>
              )}
            </div>
          </Card>
        )}

        {/* 财务健康评估概览 */}
        {data && (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
            <Card className="p-4 sm:p-5 relative overflow-hidden">
              <div className="absolute top-0 right-0 w-16 h-16 sm:w-20 sm:h-20 rounded-bl-full bg-primary-50/50 -mr-3 -mt-3 sm:-mr-4 sm:-mt-4" />
              <div className="relative">
                <div className="flex items-center gap-2 mb-1.5 sm:mb-2">
                  <Activity className="w-4 h-4 text-primary-500" />
                  <p className="text-xs sm:text-sm text-slate-500">综合健康评分</p>
                </div>
                <p className="text-2xl sm:text-3xl font-bold text-primary-600">{healthScore}</p>
                <p className="text-xs text-slate-400 mt-1">满分100 · 基于{totalMetrics}项指标</p>
              </div>
            </Card>
            <Card className="p-4 sm:p-5">
              <div className="flex items-center gap-2 mb-1.5 sm:mb-2">
                <Shield className="w-4 h-4 text-emerald-500" />
                <p className="text-xs sm:text-sm text-slate-500">健康指标</p>
              </div>
              <p className="text-2xl sm:text-3xl font-bold text-emerald-600">{healthyCount}</p>
              <div className="mt-2 h-1.5 sm:h-2 bg-emerald-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-emerald-500 rounded-full transition-all duration-500"
                  style={{ width: `${(healthyCount / totalMetrics) * 100}%` }}
                />
              </div>
            </Card>
            <Card className="p-4 sm:p-5">
              <div className="flex items-center gap-2 mb-1.5 sm:mb-2">
                <AlertTriangle className="w-4 h-4 text-amber-500" />
                <p className="text-xs sm:text-sm text-slate-500">需关注</p>
              </div>
              <p className="text-2xl sm:text-3xl font-bold text-amber-600">{warningCount}</p>
              <div className="mt-2 h-1.5 sm:h-2 bg-amber-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-amber-500 rounded-full transition-all duration-500"
                  style={{ width: `${(warningCount / totalMetrics) * 100}%` }}
                />
              </div>
            </Card>
            <Card className="p-4 sm:p-5">
              <div className="flex items-center gap-2 mb-1.5 sm:mb-2">
                <Zap className="w-4 h-4 text-red-500" />
                <p className="text-xs sm:text-sm text-slate-500">异常指标</p>
              </div>
              <p className="text-2xl sm:text-3xl font-bold text-red-600">{poorCount}</p>
              <div className="mt-2 h-1.5 sm:h-2 bg-red-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-red-500 rounded-full transition-all duration-500"
                  style={{ width: `${(poorCount / totalMetrics) * 100}%` }}
                />
              </div>
            </Card>
          </div>
        )}

        {/* 关键风险提示 */}
        {(criticalMetrics.length > 0 || attentionMetrics.length > 0) && (
          <Card className="p-3 sm:p-4 border-l-4 border-amber-400 bg-amber-50/50">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <h3 className="font-semibold text-amber-800 mb-1 text-sm sm:text-base">重点关注提醒</h3>
                <p className="text-xs sm:text-sm text-amber-700">
                  {criticalMetrics.length > 0 && (
                    <span>{criticalMetrics.length}项指标处于异常状态，建议立即关注。</span>
                  )}
                  {attentionMetrics.length > 0 && (
                    <span className="ml-1">{attentionMetrics.length}项指标处于预警状态，建议持续跟踪。</span>
                  )}
                </p>
                {criticalMetrics.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {criticalMetrics.slice(0, 5).map((m: any) => (
                      <Badge key={m.metric_name} variant="danger" size="sm">
                        {m.metric_name || m.metric_key}
                      </Badge>
                    ))}
                    {criticalMetrics.length > 5 && (
                      <Badge variant="danger" size="sm">+{criticalMetrics.length - 5}项</Badge>
                    )}
                  </div>
                )}
              </div>
            </div>
          </Card>
        )}

        {/* 数据可视化 */}
        {data && metrics.length > 0 && (
          <div className="grid sm:grid-cols-2 gap-4 sm:gap-6">
            <Card className="p-4 sm:p-5">
              <PieChart
                title="指标健康分布"
                data={[
                  { name: '健康', value: healthyCount, color: '#10b981' },
                  { name: '需关注', value: warningCount, color: '#f59e0b' },
                  { name: '异常', value: poorCount, color: '#ef4444' },
                ].filter((d) => d.value > 0)}
                height={220}
              />
            </Card>
            <Card className="p-4 sm:p-5">
              <VBarChart
                title="各维度平均评分"
                data={categoryScores}
                height={220}
                layout="vertical"
                unit="分"
              />
            </Card>
          </div>
        )}

        {/* 加载状态 */}
        {loading && !data && (
          <div className="flex items-center justify-center py-16 sm:py-20">
            <div className="text-center">
              <div className="w-10 h-10 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin mx-auto mb-4"></div>
              <p className="text-slate-500">正在加载指标数据...</p>
            </div>
          </div>
        )}

        {/* 无数据状态 */}
        {!loading && metrics.length === 0 && (
          <Card className="p-8 sm:p-10">
            {data?.message?.includes('分析正在进行中') ? (
              <div className="text-center">
                <div className="w-14 h-14 sm:w-16 sm:h-16 mx-auto mb-4 rounded-full bg-blue-50 flex items-center justify-center">
                  <div className="w-7 h-7 border-4 border-blue-200 border-t-blue-500 rounded-full animate-spin" />
                </div>
                <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-2">分析进行中</h3>
                <p className="text-sm text-slate-500 mb-2">
                  {data.message}
                </p>
                <p className="text-xs text-slate-400 mb-4">
                  系统正在计算各项财务指标，请稍候片刻
                </p>
                <Button
                  variant="secondary"
                  onClick={() => {
                    const targetTaskId = Number(taskId) || currentTaskId;
                    if (targetTaskId) fetchMetrics(targetTaskId);
                  }}
                  leftIcon={<RefreshCw className="w-4 h-4" />}
                  size="sm"
                >
                  刷新状态
                </Button>
              </div>
            ) : data?.message?.includes('分析失败') ? (
              <div className="text-center">
                <div className="w-14 h-14 sm:w-16 sm:h-16 mx-auto mb-4 rounded-full bg-red-50 flex items-center justify-center">
                  <AlertCircle className="w-7 h-7 sm:w-8 sm:h-8 text-red-400" />
                </div>
                <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-2">分析失败</h3>
                <p className="text-sm text-slate-500 mb-2">
                  {data.message}
                </p>
                <p className="text-xs text-slate-400 mb-4">
                  请检查数据文件格式后重新启动分析
                </p>
                <div className="flex items-center justify-center gap-2">
                  <Button
                    variant="primary"
                    onClick={() => navigate('/')}
                    leftIcon={<FileText className="w-4 h-4" />}
                    size="sm"
                  >
                    重新上传
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => {
                      const targetTaskId = Number(taskId) || currentTaskId;
                      if (targetTaskId) fetchMetrics(targetTaskId);
                    }}
                    leftIcon={<RefreshCw className="w-4 h-4" />}
                    size="sm"
                  >
                    重试
                  </Button>
                </div>
              </div>
            ) : data?.message?.includes('分析尚未开始') ? (
              <div className="text-center">
                <div className="w-14 h-14 sm:w-16 sm:h-16 mx-auto mb-4 rounded-full bg-amber-50 flex items-center justify-center">
                  <Clock className="w-7 h-7 sm:w-8 sm:h-8 text-amber-400" />
                </div>
                <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-2">待分析</h3>
                <p className="text-sm text-slate-500 mb-2">
                  {data.message}
                </p>
                <p className="text-xs text-slate-400 mb-4">
                  上传财务报表后系统将自动计算各项财务指标
                </p>
                <Button
                  variant="primary"
                  onClick={() => navigate('/')}
                  leftIcon={<FileText className="w-4 h-4" />}
                  size="sm"
                >
                  去上传报表
                </Button>
              </div>
            ) : data?.message?.includes('已完成') && data.message.includes('未生成指标数据') ? (
              <div className="text-center">
                <div className="w-14 h-14 sm:w-16 sm:h-16 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                  <BarChart3 className="w-7 h-7 sm:w-8 sm:h-8 text-slate-400" />
                </div>
                <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-2">暂无指标数据</h3>
                <p className="text-sm text-slate-500 mb-2">
                  {data.message}
                </p>
                <p className="text-xs text-slate-400 mb-4">
                  请联系管理员处理
                </p>
                <Button
                  variant="secondary"
                  onClick={() => {
                    const targetTaskId = Number(taskId) || currentTaskId;
                    if (targetTaskId) fetchMetrics(targetTaskId);
                  }}
                  leftIcon={<RefreshCw className="w-4 h-4" />}
                  size="sm"
                >
                  刷新
                </Button>
              </div>
            ) : (
              <div className="text-center">
                <div className="w-14 h-14 sm:w-16 sm:h-16 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                  <BarChart3 className="w-7 h-7 sm:w-8 sm:h-8 text-slate-400" />
                </div>
                <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-2">{data?.message || '暂无指标数据'}</h3>
                <p className="text-sm text-slate-500 mb-2">
                  上传财务报表后系统将自动计算各项财务指标
                </p>
                <p className="text-xs text-slate-400 mb-4">
                  支持偿债能力、盈利能力、营运效率、成长能力、现金流、债务结构 6 大维度分析
                </p>
                <Button
                  variant="primary"
                  onClick={() => navigate('/')}
                  leftIcon={<FileText className="w-4 h-4" />}
                  size="sm"
                >
                  去上传报表
                </Button>
              </div>
            )}
          </Card>
        )}

        {/* 类别筛选 */}
        <Card className="p-2 sm:p-4 overflow-x-auto" data-metrics-tabs>
          <Tabs
            tabs={categoryTabs}
            activeKey={activeCategory}
            onChange={setActiveCategory}
            variant="pills"
            size="sm"
            className={clsx("min-w-max px-1", metrics.length === 0 && "opacity-60 pointer-events-none")}
          />
        </Card>

        {/* 指标卡片网格 */}
        {metrics.length > 0 ? (
          activeCategory === 'all' ? (
            // 按类别分组展示
            <div className="space-y-6 sm:space-y-8">
              {metricCategories.map((cat) => {
                const catMetrics = groupedMetrics[cat.category_key] || [];
                if (catMetrics.length === 0) return null;
                return (
                  <section key={cat.category_key} data-category={cat.category_key}>
                    <div className="flex items-center justify-between mb-3 sm:mb-4">
                      <div className="flex items-center gap-2 sm:gap-3 min-w-0">
                        <h2 className="text-base sm:text-lg font-semibold text-slate-900 truncate">
                          {cat.category_name}
                        </h2>
                        <Badge variant="default" size="sm">{catMetrics.length} 项</Badge>
                      </div>
                      <button
                        className="text-xs sm:text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1 flex-shrink-0 transition-colors active:scale-95"
                        onClick={() => handleLearnMore(cat.category_key)}
                      >
                        <Info className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                        <span className="hidden sm:inline">了解更多</span>
                        <span className="sm:hidden">详情</span>
                      </button>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-4">
                      {catMetrics.map((metric) => (
                        <MetricCard
                          key={metric.metric_id}
                          metric={metric}
                          onClick={() => openMetricDetail(metric.metric_id)}
                        />
                      ))}
                    </div>
                  </section>
                );
              })}
            </div>
          ) : (
            // 单类别展示
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-4">
              {filteredMetrics.map((metric) => (
                <MetricCard
                  key={metric.metric_id}
                  metric={metric}
                  onClick={() => openMetricDetail(metric.metric_id)}
                />
              ))}
            </div>
          )
        ) : !loading ? (
          // 无数据时展示分类框架占位
          <div className="space-y-6 sm:space-y-8">
            {categoryTabs.filter((t) => t.key !== 'all').map((cat) => (
              <section key={cat.key}>
                <div className="flex items-center gap-2 mb-3 sm:mb-4">
                  <h2 className="text-base sm:text-lg font-semibold text-slate-400">{cat.label}</h2>
                  <Badge variant="default" size="sm" className="bg-slate-100 text-slate-400 border-slate-200">待分析</Badge>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-4">
                  {[1, 2, 3].map((i) => (
                    <div
                      key={i}
                      className="bg-white rounded-card border border-slate-200 border-dashed p-4 sm:p-5"
                    >
                      <div className="flex items-center justify-between mb-3">
                        <div className="h-4 bg-slate-100 rounded w-1/2"></div>
                        <div className="h-5 w-5 bg-slate-100 rounded-full"></div>
                      </div>
                      <div className="h-7 bg-slate-100 rounded w-2/3 mb-2"></div>
                      <div className="h-3 bg-slate-100 rounded w-1/3 mb-4"></div>
                      <div className="flex items-center gap-2">
                        <div className="h-3 bg-slate-100 rounded w-12"></div>
                        <div className="h-4 w-4 bg-slate-100 rounded-full"></div>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            ))}
          </div>
        ) : null}
          </>
        ) : dashboardTab === 'conflict' ? (
          <ConflictDetectionPanel taskId={targetTaskId} />
        ) : null}
        </div>
      </div>

      {/* 指标详情弹窗 */}
      <Modal
        open={detailModalOpen}
        onClose={closeMetricDetail}
        title={metricDetail?.metric_name}
        size="xl"
      >
        {metricDetail && (
          <div className="space-y-5">
            {/* 指标值 */}
            <div className="bg-gradient-to-r from-primary-500 to-accent-500 rounded-xl p-5 sm:p-6 text-white">
              <p className="text-white/70 text-sm">{metricDetail.metric_category}</p>
              <p className="text-3xl sm:text-4xl font-bold mt-1">{metricDetail.display_value}</p>
              {metricDetail.metric_unit && (
                <p className="text-white/70 mt-1">{metricDetail.metric_unit}</p>
              )}
            </div>

            {/* 趋势图 */}
            {metricDetail.trend_data && metricDetail.trend_data.length > 0 && (
              <div>
                <TrendChart
                  data={metricDetail.trend_data}
                  height={180}
                  color="#3b82f6"
                  unit={metricDetail.metric_unit || ''}
                  title="趋势变化"
                />
              </div>
            )}

            {/* 计算说明 */}
            {metricDetail.formula && (
              <div className="bg-slate-50 rounded-xl p-4">
                <h4 className="text-sm font-semibold text-slate-700 mb-2">计算公式</h4>
                <p className="text-sm font-mono text-slate-600 bg-white p-3 rounded-lg border border-slate-200 overflow-x-auto">
                  {metricDetail.formula}
                </p>
              </div>
            )}

            {/* 指标说明 */}
            {metricDetail.description && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-2">指标说明</h4>
                <p className="text-sm text-slate-600 leading-relaxed">{metricDetail.description}</p>
              </div>
            )}

            {/* 数据来源追溯 */}
            {(metricDetail.data_source_info || metricDetail.source_items_detail) && (
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <div className="bg-slate-50 px-4 py-3 border-b border-slate-200 flex items-center gap-2">
                  <Database className="w-4 h-4 text-primary-600" />
                  <h4 className="text-sm font-semibold text-slate-700">数据来源追溯</h4>
                  {metricDetail.data_quality_level && (
                    <span className={clsx(
                      "ml-auto px-2 py-0.5 text-xs font-medium rounded-full",
                      metricDetail.data_quality_level === 'verified' && "bg-emerald-100 text-emerald-700",
                      metricDetail.data_quality_level === 'warning' && "bg-amber-100 text-amber-700",
                      metricDetail.data_quality_level === 'error' && "bg-red-100 text-red-700",
                      !['verified', 'warning', 'error'].includes(metricDetail.data_quality_level) && "bg-slate-100 text-slate-700",
                    )}>
                      数据质量: {metricDetail.data_quality_level === 'verified' ? '已验证' : metricDetail.data_quality_level === 'warning' ? '待复核' : metricDetail.data_quality_level}
                    </span>
                  )}
                </div>
                <div className="p-4 space-y-4">
                  {/* 来源报表 */}
                  {metricDetail.source_statements && metricDetail.source_statements.length > 0 && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-2">来源报表</p>
                      <div className="flex flex-wrap gap-2">
                        {metricDetail.source_statements.map((stmt: any, idx: number) => (
                          <span key={idx} className="inline-flex items-center gap-1 px-2.5 py-1 bg-primary-50 text-primary-700 text-xs rounded-md">
                            <FileBarChart className="w-3 h-3" />
                            {stmt.statement_name || stmt.statement_type}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 来源项目明细 */}
                  {metricDetail.source_items_detail && metricDetail.source_items_detail.length > 0 && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-2">来源科目明细</p>
                      <div className="bg-slate-50 rounded-lg overflow-x-auto">
                        <table className="w-full text-xs">
                          <thead>
                            <tr className="bg-slate-100 text-slate-600">
                              <th className="text-left px-3 py-2 font-medium">科目名称</th>
                              <th className="text-right px-3 py-2 font-medium">本期值</th>
                              <th className="text-right px-3 py-2 font-medium">上期值</th>
                              <th className="text-left px-3 py-2 font-medium">单元格</th>
                            </tr>
                          </thead>
                          <tbody>
                            {metricDetail.source_items_detail.map((item: any, idx: number) => (
                              <tr key={idx} className="border-t border-slate-200">
                                <td className="px-3 py-2 text-slate-700">{item.subject_name}</td>
                                <td className="px-3 py-2 text-right text-slate-700 font-mono">{item.current_value?.toLocaleString?.() ?? item.current_value}</td>
                                <td className="px-3 py-2 text-right text-slate-500 font-mono">{item.previous_value?.toLocaleString?.() ?? item.previous_value ?? '-'}</td>
                                <td className="px-3 py-2 text-slate-500 font-mono">{item.cell_address || '-'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}

                  {/* 计算方法 */}
                  {metricDetail.calculation_method && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-1">计算方法</p>
                      <p className="text-sm text-slate-700">{metricDetail.calculation_method}</p>
                    </div>
                  )}

                  {/* 采集与验证信息 */}
                  <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                    {metricDetail.collected_at && (
                      <div className="flex items-start gap-2">
                        <Clock className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-xs text-slate-500">采集时间</p>
                          <p className="text-sm text-slate-700">{metricDetail.collected_at}</p>
                        </div>
                      </div>
                    )}
                    {metricDetail.responsible_person && (
                      <div className="flex items-start gap-2">
                        <User className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-xs text-slate-500">责任人</p>
                          <p className="text-sm text-slate-700">{metricDetail.responsible_person}</p>
                        </div>
                      </div>
                    )}
                    {metricDetail.verification_status && (
                      <div className="flex items-start gap-2">
                        {metricDetail.verification_status === 'auto_verified' || metricDetail.verification_status === 'verified' ? (
                          <CheckCircle className="w-4 h-4 text-emerald-500 mt-0.5 flex-shrink-0" />
                        ) : (
                          <AlertCircle className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
                        )}
                        <div>
                          <p className="text-xs text-slate-500">验证状态</p>
                          <p className="text-sm text-slate-700">
                            {metricDetail.verification_status === 'auto_verified' ? '自动验证通过' :
                             metricDetail.verification_status === 'verified' ? '已验证' :
                             metricDetail.verification_status === 'needs_review' ? '待人工复核' :
                             metricDetail.verification_status === 'pending' ? '待验证' :
                             metricDetail.verification_status}
                          </p>
                        </div>
                      </div>
                    )}
                    {metricDetail.verified_at && (
                      <div className="flex items-start gap-2">
                        <CheckCircle className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-xs text-slate-500">验证时间</p>
                          <p className="text-sm text-slate-700">{metricDetail.verified_at}</p>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* 验证说明 */}
                  {metricDetail.verification_note && (
                    <div className="bg-blue-50 border border-blue-100 rounded-lg p-3">
                      <p className="text-xs font-medium text-blue-700 mb-1">验证说明</p>
                      <p className="text-sm text-blue-600">{metricDetail.verification_note}</p>
                    </div>
                  )}

                  {/* 数据追溯ID */}
                  {metricDetail.data_trace_id && (
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      <Link2 className="w-3.5 h-3.5" />
                      <span>数据追溯ID:</span>
                      <code className="font-mono bg-slate-100 px-1.5 py-0.5 rounded">{metricDetail.data_trace_id}</code>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}

export default DashboardView;
