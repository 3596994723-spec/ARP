import { useState, useMemo, useEffect } from 'react';
import {
  GitCompare,
  Search,
  Plus,
  X,
  TrendingUp,
  TrendingDown,
  Minus,
  Download,
  BarChart3,
  FileText,
  AlertCircle,
  Loader2,
  ArrowLeft,
} from 'lucide-react';
import clsx from 'clsx';
import InteractiveChart from '@/components/charts/InteractiveChart';
import type { ChartDataPoint } from '@/components/charts/InteractiveChart';
import { getAvailableCompareReports, compareReports, exportCompareReports } from '@/api/report';
import type { CompareReportItem, MetricComparison } from '@/api/report';
import { useUIStore } from '@/stores/useUIStore';

interface ReportComparePanelProps {
  onBack?: () => void;
}

function ReportComparePanel({ onBack }: ReportComparePanelProps) {
  const { showToast } = useUIStore();
  const [availableReports, setAvailableReports] = useState<CompareReportItem[]>([]);
  const [selectedReports, setSelectedReports] = useState<CompareReportItem[]>([]);
  const [metrics, setMetrics] = useState<MetricComparison[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [showReportPicker, setShowReportPicker] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeCategory, setActiveCategory] = useState('全部');
  const [chartType, setChartType] = useState<'bar' | 'line' | 'area'>('bar');
  const [selectedMetricName, setSelectedMetricName] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingReports, setLoadingReports] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    loadAvailableReports();
  }, []);

  const loadAvailableReports = async () => {
    setLoadingReports(true);
    setError('');
    try {
      const res = await getAvailableCompareReports();
      if (res && res.items) {
        setAvailableReports(res.items);
        if (res.items.length >= 2 && selectedReports.length === 0) {
          const defaultSelected = res.items.slice(0, Math.min(3, res.items.length));
          setSelectedReports(defaultSelected);
          await loadCompareData(defaultSelected.map((r: CompareReportItem) => parseInt(r.id)));
        }
      }
    } catch (e: any) {
      setError(e?.message || '加载报告列表失败');
    } finally {
      setLoadingReports(false);
    }
  };

  const loadCompareData = async (reportIds: number[]) => {
    if (reportIds.length < 2) return;
    setLoading(true);
    setError('');
    try {
      const res = await compareReports(reportIds);
      if (res) {
        setMetrics(res.metrics || []);
        setCategories(res.categories || []);
        setSelectedReports(res.reports || []);
        if (res.metrics && res.metrics.length > 0 && !selectedMetricName) {
          setSelectedMetricName(res.metrics[0].name);
        }
      }
    } catch (e: any) {
      setError(e?.message || '加载对比数据失败');
    } finally {
      setLoading(false);
    }
  };

  const categoriesWithAll = useMemo(() => {
    return ['全部', ...categories];
  }, [categories]);

  const filteredMetrics = useMemo(() => {
    return metrics.filter(m =>
      activeCategory === '全部' || m.category === activeCategory
    );
  }, [activeCategory, metrics]);

  const chartData = useMemo((): ChartDataPoint[] => {
    if (!selectedMetricName || filteredMetrics.length === 0) return [];
    const mainMetric = filteredMetrics.find(m => m.name === selectedMetricName) || filteredMetrics[0];
    if (!mainMetric) return [];

    return selectedReports.map(report => ({
      name: report.year ? `${report.year}年` : report.period,
      value: mainMetric.values[report.id] || 0,
    }));
  }, [selectedReports, filteredMetrics, selectedMetricName]);

  const handleAddReport = async (report: CompareReportItem) => {
    if (selectedReports.length >= 4) return;
    if (selectedReports.find(r => r.id === report.id)) return;
    const newSelected = [...selectedReports, report].sort((a, b) => b.year - a.year);
    setSelectedReports(newSelected);
    setShowReportPicker(false);
    await loadCompareData(newSelected.map(r => parseInt(r.id)));
  };

  const handleRemoveReport = async (reportId: string) => {
    if (selectedReports.length <= 2) return;
    const newSelected = selectedReports.filter(r => r.id !== reportId);
    setSelectedReports(newSelected);
    await loadCompareData(newSelected.map(r => parseInt(r.id)));
  };

  const handleExport = async () => {
    const ids = selectedReports.map(r => parseInt(r.id)).filter(id => !Number.isNaN(id));
    if (ids.length < 2) {
      showToast('请至少选择 2 份报告进行对比导出', 'warning');
      return;
    }
    setExporting(true);
    setError('');
    try {
      await exportCompareReports(ids, 'xlsx');
      showToast('导出成功', 'success');
    } catch (e: any) {
      setError(e?.message || '导出失败');
      showToast(e?.message || '导出失败', 'error');
    } finally {
      setExporting(false);
    }
  };

  const filteredReports = availableReports.filter(r =>
    !selectedReports.find(s => s.id === r.id) &&
    (r.name.includes(searchQuery) || r.company.includes(searchQuery))
  );

  const formatValue = (value: number, unit: string) => {
    if (unit === '%') return `${value.toFixed(2)}%`;
    if (unit === '万元') return `${value.toLocaleString()}`;
    if (unit === '次') return `${value.toFixed(2)}`;
    return value.toFixed(2);
  };

  const TrendIcon = ({ trend }: { trend: 'up' | 'down' | 'flat' }) => {
    if (trend === 'up') return <TrendingUp className="w-3.5 h-3.5 text-emerald-500" />;
    if (trend === 'down') return <TrendingDown className="w-3.5 h-3.5 text-red-500" />;
    return <Minus className="w-3.5 h-3.5 text-slate-400" />;
  };

  const latestReportId = selectedReports[0]?.id || '';

  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 对比标题栏 */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {onBack && (
            <button
              onClick={onBack}
              className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-slate-600 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 hover:text-slate-800 transition-colors"
            >
              <ArrowLeft className="w-4 h-4" />
              返回列表
            </button>
          )}
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary-50 flex items-center justify-center">
              <GitCompare className="w-4 h-4 text-primary-600" />
            </div>
            <h2 className="text-base font-semibold text-slate-800">多期对比</h2>
          </div>
        </div>
        <button
          onClick={handleExport}
          disabled={metrics.length === 0 || selectedReports.length < 2 || exporting}
          className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-slate-600 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
          <span className="hidden sm:inline">导出对比报告</span>
          <span className="sm:hidden">导出</span>
        </button>
      </div>

      {/* 对比期间选择 */}
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <div className="flex items-center gap-3 flex-wrap">
          <span className="text-sm text-slate-500 flex-shrink-0">对比期间：</span>
          {selectedReports.map(report => (
            <div
              key={report.id}
              className="inline-flex items-center gap-2 px-3 py-1.5 bg-primary-50 text-primary-700 rounded-lg text-sm"
            >
              <FileText className="w-3.5 h-3.5" />
              <span>{report.year ? `${report.year}年` : ''}{report.period}</span>
              {selectedReports.length > 2 && (
                <button
                  onClick={() => handleRemoveReport(report.id)}
                  className="ml-1 p-0.5 rounded hover:bg-primary-100 transition-colors"
                >
                  <X className="w-3 h-3" />
                </button>
              )}
            </div>
          ))}
          {selectedReports.length < 4 && (
            <button
              onClick={() => setShowReportPicker(true)}
              className="inline-flex items-center gap-1 px-3 py-1.5 text-sm text-slate-500 border border-dashed border-slate-300 rounded-lg hover:border-primary-300 hover:text-primary-500 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              添加对比
            </button>
          )}
          {loading && (
            <div className="inline-flex items-center gap-2 text-sm text-slate-400">
              <Loader2 className="w-4 h-4 animate-spin" />
              加载中...
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-red-800">加载失败</p>
            <p className="text-sm text-red-600">{error}</p>
          </div>
        </div>
      )}

      {availableReports.length < 2 && !loadingReports && !error && (
        <div className="bg-white rounded-xl border border-slate-200 p-8 sm:p-12 text-center">
          <div className="w-14 h-14 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
            <FileText className="w-7 h-7 text-slate-400" />
          </div>
          <h3 className="text-base font-medium text-slate-800 mb-2">暂无足够的报告数据</h3>
          <p className="text-sm text-slate-500">请先上传财务报表文件并生成至少2份报告后，再进行多期对比分析</p>
        </div>
      )}

      {metrics.length > 0 && (
        <>
          {/* 指标趋势对比图 */}
          <div className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <BarChart3 className="w-5 h-5 text-slate-600" />
                <h3 className="text-base font-medium text-slate-800">指标趋势对比</h3>
              </div>
              <select
                value={selectedMetricName}
                onChange={(e) => setSelectedMetricName(e.target.value)}
                className="px-2 py-1 text-sm border border-slate-200 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500/20 bg-white max-w-[180px] truncate"
              >
                {filteredMetrics.map(m => (
                  <option key={m.code} value={m.name}>{m.name}</option>
                ))}
              </select>
            </div>
            <InteractiveChart
              data={chartData}
              type={chartType}
              height={280}
              unit={filteredMetrics.find(m => m.name === selectedMetricName)?.unit}
              showDataZoom={selectedReports.length > 3}
              allowTypeSwitch={true}
            />
          </div>

          {/* 分类筛选 */}
          <div className="flex items-center gap-2 flex-wrap overflow-x-auto pb-1">
            {categoriesWithAll.map(cat => (
              <button
                key={cat}
                onClick={() => setActiveCategory(cat)}
                className={clsx(
                  'px-3 py-1.5 text-sm font-medium rounded-lg transition-colors whitespace-nowrap flex-shrink-0',
                  activeCategory === cat
                    ? 'bg-primary-50 text-primary-600'
                    : 'bg-white text-slate-500 hover:text-slate-700 border border-slate-200'
                )}
              >
                {cat}
              </button>
            ))}
          </div>

          {/* 指标对比明细表 */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200">
                    <th className="text-left px-4 py-3 text-xs font-medium text-slate-500 whitespace-nowrap">
                      指标名称
                    </th>
                    {selectedReports.map(report => (
                      <th key={report.id} className="text-right px-4 py-3 text-xs font-medium text-slate-500 whitespace-nowrap">
                        {report.year ? `${report.year}年` : report.period}
                      </th>
                    ))}
                    {selectedReports.length >= 2 && (
                      <th className="text-right px-4 py-3 text-xs font-medium text-slate-500 whitespace-nowrap">
                        同比变动
                      </th>
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredMetrics.map(metric => {
                    const change = metric.changes[latestReportId];

                    return (
                      <tr key={metric.code} className="hover:bg-slate-50/50 transition-colors">
                        <td className="px-4 py-3">
                          <div className="flex flex-col">
                            <span className="text-sm font-medium text-slate-800">{metric.name}</span>
                            <span className="text-xs text-slate-400">{metric.category}</span>
                          </div>
                        </td>
                        {selectedReports.map(report => (
                          <td key={report.id} className="text-right px-4 py-3">
                            <span className="text-sm text-slate-700 font-mono">
                              {formatValue(metric.values[report.id] || 0, metric.unit)}
                            </span>
                            <span className="text-xs text-slate-400 ml-1">{metric.unit}</span>
                          </td>
                        ))}
                        {change && (
                          <td className="text-right px-4 py-3">
                            <div className="inline-flex items-center gap-1">
                              <TrendIcon trend={change.trend} />
                              <span className={clsx(
                                'text-sm font-medium',
                                change.trend === 'up' && 'text-emerald-600',
                                change.trend === 'down' && 'text-red-500',
                                change.trend === 'flat' && 'text-slate-500'
                              )}>
                                {change.value >= 0 ? '+' : ''}{change.value.toFixed(2)}
                                <span className="text-xs ml-1">({change.percentage >= 0 ? '+' : ''}{change.percentage.toFixed(2)}%)</span>
                              </span>
                            </div>
                          </td>
                        )}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* 报告选择器弹窗 */}
      {showReportPicker && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="absolute inset-0 bg-slate-900/50 backdrop-blur-sm"
            onClick={() => setShowReportPicker(false)}
          />
          <div className="relative w-full max-w-md bg-white rounded-2xl shadow-2xl flex flex-col max-h-[80vh]">
            <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
              <h3 className="text-lg font-semibold text-slate-900">选择对比报告</h3>
              <button
                onClick={() => setShowReportPicker(false)}
                className="p-2 rounded-xl text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-4 border-b border-slate-100">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="搜索报告..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
                />
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-2">
              {loadingReports ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-5 h-5 text-slate-400 animate-spin" />
                </div>
              ) : (
                <>
                  {filteredReports.map(report => (
                    <button
                      key={report.id}
                      onClick={() => handleAddReport(report)}
                      className="w-full flex items-center gap-3 p-3 rounded-lg hover:bg-slate-50 transition-colors text-left"
                    >
                      <div className="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0">
                        <FileText className="w-5 h-5 text-slate-500" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-slate-800 truncate">{report.name}</div>
                        <div className="text-xs text-slate-400">{report.company} · {report.createTime}</div>
                      </div>
                      <Plus className="w-4 h-4 text-slate-400 flex-shrink-0" />
                    </button>
                  ))}
                  {filteredReports.length === 0 && (
                    <div className="text-center py-8 text-slate-400 text-sm">
                      暂无更多报告可选
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default ReportComparePanel;
