import { useState, useEffect } from 'react';
import { BarChart3, Filter, RefreshCw, Download, Info, TrendingUp, TrendingDown, Activity, Shield, AlertTriangle, Zap, DollarSign, Target } from 'lucide-react';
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
import { useParams } from 'react-router-dom';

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
  const { currentTaskId, initDemoTask } = useUploadStore();
  const { data, loading, fetchMetrics, openMetricDetail, detailModalOpen, closeMetricDetail, metricDetail } = useMetricsStore();
  const { reportList, fetchReportList } = useReportStore();
  const [activeCategory, setActiveCategory] = useState('all');

  useEffect(() => {
    if (!currentTaskId) {
      initDemoTask();
    }
  }, [currentTaskId, initDemoTask]);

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

  return (
    <div className="min-h-full">
      <Header
        title="指标看板"
        actions={
          <>
            <Button
              variant="ghost"
              size="md"
              leftIcon={<RefreshCw className="w-4 h-4" />}
            >
              刷新
            </Button>
            <Button
              variant="primary"
              size="md"
              leftIcon={<Download className="w-4 h-4" />}
            >
              导出
            </Button>
          </>
        }
      />

      <div className="page-container space-y-6">
        {/* 项目信息概览 */}
        {(companyName || reportPeriod) && (
          <Card className="p-5 bg-gradient-to-r from-primary-50/50 to-slate-50 border-primary-100">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center">
                <Target className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-slate-900">
                  {companyName || '待分析公司'}
                </h2>
                <p className="text-sm text-slate-500">
                  报告期间：{reportPeriod || '--'} · 指标类别：{metricCategories.length || 0}个
                </p>
              </div>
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

        {/* 加载状态 */}
        {loading && !data && (
          <div className="flex items-center justify-center py-20">
            <div className="text-center">
              <div className="w-10 h-10 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin mx-auto mb-4"></div>
              <p className="text-slate-500">正在加载指标数据...</p>
            </div>
          </div>
        )}

        {/* 类别筛选 */}
        <Card className="p-3 md:p-4 overflow-x-auto">
          <Tabs
            tabs={categoryTabs}
            activeKey={activeCategory}
            onChange={setActiveCategory}
            variant="pills"
            size="sm"
          />
        </Card>

        {/* 指标卡片网格 */}
        {activeCategory === 'all' ? (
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
                <h4 className="text-sm font-semibold text-slate-700 mb-3">趋势变化</h4>
                <div className="bg-slate-50 rounded-xl p-4 h-40 flex items-end justify-between gap-2">
                  {metricDetail.trend_data.map((point, index) => (
                    <div key={index} className="flex-1 flex flex-col items-center gap-2">
                      <div
                        className="w-full bg-primary-400 rounded-t transition-all hover:bg-primary-500"
                        style={{
                          height: `${(point.value / Math.max(...metricDetail.trend_data!.map((d) => d.value))) * 100}%`,
                          minHeight: '8px',
                        }}
                      />
                      <span className="text-xs text-slate-500">{point.period}</span>
                    </div>
                  ))}
                </div>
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
