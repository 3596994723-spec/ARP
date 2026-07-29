import { useState, useEffect, useMemo } from 'react';
import { BarChart3, Filter, RefreshCw, Download, Info, TrendingUp, TrendingDown, Activity, Shield, AlertTriangle, Zap, DollarSign, Target, ChevronDown, FileText, FileBarChart } from 'lucide-react';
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
import { useParams, useNavigate } from 'react-router-dom';
import { exportMetricsAsCsv } from '@/utils/export';
import { useUIStore } from '@/stores/useUIStore';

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
  const { currentTaskId, initDemoTask } = useUploadStore();
  const { data, loading, fetchMetrics, openMetricDetail, detailModalOpen, closeMetricDetail, metricDetail } = useMetricsStore();
  const { reportList, fetchReportList } = useReportStore();
  const [activeCategory, setActiveCategory] = useState('all');
  const [refreshing, setRefreshing] = useState(false);
  const { showToast } = useUIStore();
  const [reportSelectorOpen, setReportSelectorOpen] = useState(false);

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

  // 计算各维度平均评分
  const categoryScores = useMemo(() => {
    const scores: Record<string, { total: number; count: number }> = {};
    metrics.forEach((m: any) => {
      const cat = m.metric_category || '其他';
      if (!scores[cat]) scores[cat] = { total: 0, count: 0 };
      scores[cat].total += m.health_score || 0;
      scores[cat].count += 1;
    });
    return Object.entries(scores).map(([name, v]) => ({
      name,
      value: Math.round(v.total / v.count),
    }));
  }, [metrics]);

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

  return (
    <div className="min-h-full">
      <Header
        title="指标看板"
        actions={
          <>
            {completedReports.length > 0 && (
              <div className="relative">
                <Button
                  variant="ghost"
                  size="md"
                  leftIcon={<FileBarChart className="w-4 h-4" />}
                  rightIcon={completedReports.length > 1 ? <ChevronDown className="w-4 h-4" /> : undefined}
                  onClick={() => completedReports.length > 1 && setReportSelectorOpen(!reportSelectorOpen)}
                >
                  {reportTitle || companyName || '选择报告'}
                </Button>
                {reportSelectorOpen && completedReports.length > 1 && (
                  <div className="absolute right-0 top-full mt-1 w-72 bg-white rounded-lg shadow-lg border border-slate-200 py-1 z-50 max-h-80 overflow-y-auto">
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
              size="md"
              leftIcon={<RefreshCw className={clsx('w-4 h-4', refreshing && 'animate-spin')} />}
              onClick={handleRefresh}
              disabled={refreshing}
            >
              刷新
            </Button>
            <Button
              variant="primary"
              size="md"
              leftIcon={<Download className="w-4 h-4" />}
              onClick={handleExport}
            >
              导出
            </Button>
          </>
        }
      />

      <div className="page-container space-y-6">
        {/* 项目信息概览 */}
        {(companyName || reportPeriod || reportTitle) && (
          <Card className="p-5 bg-gradient-to-r from-primary-50/50 to-slate-50 border-primary-100">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center">
                  <Target className="w-5 h-5 text-primary-600" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">
                    {companyName || reportTitle || '待分析公司'}
                  </h2>
                  <p className="text-sm text-slate-500">
                    报告期间：{reportPeriod || '--'} · 指标类别：{metricCategories.length || 0}个
                  </p>
                </div>
              </div>
              {currentReport && (
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={handleGoToReport}
                  rightIcon={<ChevronDown className="w-4 h-4 -rotate-90" />}
                >
                  查看报告
                </Button>
              )}
            </div>
          </Card>
        )}

        {/* 财务健康评估概览 */}
        {data && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card className="p-5 relative overflow-hidden">
              <div className="absolute top-0 right-0 w-20 h-20 rounded-bl-full bg-primary-50/50 -mr-4 -mt-4" />
              <div className="relative">
                <div className="flex items-center gap-2 mb-2">
                  <Activity className="w-4 h-4 text-primary-500" />
                  <p className="text-sm text-slate-500">综合健康评分</p>
                </div>
                <p className="text-3xl font-bold text-primary-600">{healthScore}</p>
                <p className="text-xs text-slate-400 mt-1">满分100 · 基于{totalMetrics}项指标</p>
              </div>
            </Card>
            <Card className="p-5">
              <div className="flex items-center gap-2 mb-2">
                <Shield className="w-4 h-4 text-emerald-500" />
                <p className="text-sm text-slate-500">健康指标</p>
              </div>
              <p className="text-3xl font-bold text-emerald-600">{healthyCount}</p>
              <div className="mt-2 h-2 bg-emerald-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-emerald-500 rounded-full transition-all duration-500"
                  style={{ width: `${(healthyCount / totalMetrics) * 100}%` }}
                />
              </div>
            </Card>
            <Card className="p-5">
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle className="w-4 h-4 text-amber-500" />
                <p className="text-sm text-slate-500">需关注</p>
              </div>
              <p className="text-3xl font-bold text-amber-600">{warningCount}</p>
              <div className="mt-2 h-2 bg-amber-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-amber-500 rounded-full transition-all duration-500"
                  style={{ width: `${(warningCount / totalMetrics) * 100}%` }}
                />
              </div>
            </Card>
            <Card className="p-5">
              <div className="flex items-center gap-2 mb-2">
                <Zap className="w-4 h-4 text-red-500" />
                <p className="text-sm text-slate-500">异常指标</p>
              </div>
              <p className="text-3xl font-bold text-red-600">{poorCount}</p>
              <div className="mt-2 h-2 bg-red-100 rounded-full overflow-hidden">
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
          <Card className="p-4 border-l-4 border-amber-400 bg-amber-50/50">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
              <div>
                <h3 className="font-semibold text-amber-800 mb-1">重点关注提醒</h3>
                <p className="text-sm text-amber-700">
                  {criticalMetrics.length > 0 && (
                    <span>{criticalMetrics.length}项指标处于异常状态，建议立即关注。</span>
                  )}
                  {attentionMetrics.length > 0 && (
                    <span>{attentionMetrics.length}项指标处于预警状态，建议持续跟踪。</span>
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
          <div className="grid md:grid-cols-2 gap-6">
            <Card className="p-5">
              <PieChart
                title="指标健康分布"
                data={[
                  { name: '健康', value: healthyCount, color: '#10b981' },
                  { name: '需关注', value: warningCount, color: '#f59e0b' },
                  { name: '异常', value: poorCount, color: '#ef4444' },
                ].filter((d) => d.value > 0)}
                height={240}
              />
            </Card>
            <Card className="p-5">
              <VBarChart
                title="各维度平均评分"
                data={categoryScores}
                height={240}
                layout="vertical"
                unit="分"
              />
            </Card>
          </div>
        )}

        {/* 加载状态 */}
        {loading && !data && (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <div className="w-10 h-10 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin mx-auto mb-4"></div>
              <p className="text-slate-500">正在加载指标数据...</p>
            </div>
          </div>
        )}

        {/* 无数据状态 */}
        {!loading && metrics.length === 0 && (
          <Card className="p-10">
            <div className="text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                <BarChart3 className="w-8 h-8 text-slate-400" />
              </div>
              <h3 className="text-lg font-medium text-slate-700 mb-2">暂无指标数据</h3>
              <p className="text-sm text-slate-500 mb-4">
                上传财务报表后系统将自动计算各项财务指标
              </p>
              <Button
                variant="primary"
                onClick={() => navigate('/')}
                leftIcon={<FileText className="w-4 h-4" />}
              >
                去上传报表
              </Button>
            </div>
          </Card>
        )}

        {/* 类别筛选 */}
        {metrics.length > 0 && (
          <Card className="p-3 md:p-4 overflow-x-auto">
            <Tabs
              tabs={categoryTabs}
              activeKey={activeCategory}
              onChange={setActiveCategory}
              variant="pills"
              size="sm"
            />
          </Card>
        )}

        {/* 指标卡片网格 */}
        {metrics.length > 0 && (
          activeCategory === 'all' ? (
            // 按类别分组展示
            <div className="space-y-8">
              {metricCategories.map((cat) => {
                const catMetrics = groupedMetrics[cat.category_key] || [];
                if (catMetrics.length === 0) return null;
                return (
                  <section key={cat.category_key}>
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-3">
                        <h2 className="text-lg font-semibold text-slate-900">{cat.category_name}</h2>
                        <Badge variant="default">{catMetrics.length} 项</Badge>
                      </div>
                      <button className="text-sm text-primary-600 hover:text-primary-700 flex items-center gap-1">
                        <Info className="w-4 h-4" />
                        了解更多
                      </button>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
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
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {filteredMetrics.map((metric) => (
                <MetricCard
                  key={metric.metric_id}
                  metric={metric}
                  onClick={() => openMetricDetail(metric.metric_id)}
                />
              ))}
            </div>
          )
        )}
      </div>

      {/* 指标详情弹窗 */}
      <Modal
        open={detailModalOpen}
        onClose={closeMetricDetail}
        title={metricDetail?.metric_name}
        size="lg"
      >
        {metricDetail && (
          <div className="space-y-5">
            {/* 指标值 */}
            <div className="bg-gradient-to-r from-primary-500 to-accent-500 rounded-xl p-6 text-white">
              <p className="text-white/70 text-sm">{metricDetail.metric_category}</p>
              <p className="text-4xl font-bold mt-1">{metricDetail.display_value}</p>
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
                <p className="text-sm font-mono text-slate-600 bg-white p-3 rounded-lg border border-slate-200">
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
          </div>
        )}
      </Modal>
    </div>
  );
}

export default DashboardView;
