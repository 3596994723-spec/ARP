import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { AlertTriangle, Shield, Filter, RefreshCw, CheckCircle, XCircle, AlertCircle, Zap, Target, FileText, Info, LayoutGrid, List, ChevronDown, ChevronRight, FileBarChart, ArrowRight, Search, Database, Clock, User, Link2 } from 'lucide-react';
import clsx from 'clsx';
import Header from '@/components/layout/Header';
import ConflictCard from '@/components/conflict/ConflictCard';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import Badge from '@/components/common/Badge';
import SearchInput from '@/components/common/SearchInput';
import Modal from '@/components/common/Modal';
import EmptyState from '@/components/common/EmptyState';
import PieChart from '@/components/charts/PieChart';
import VBarChart from '@/components/charts/BarChart';
import { getConflicts, batchResolveConflicts, batchIgnoreLowRisk, redetectConflicts } from '@/api/conflict';
import { useUploadStore } from '@/stores/useUploadStore';
import { useReportStore } from '@/stores/useReportStore';
import { useUIStore } from '@/stores/useUIStore';
import type { ConflictResult } from '@/types';

const severityTabs = [
  { key: 'all', label: '全部' },
  { key: 'high', label: '严重' },
  { key: 'medium', label: '中等' },
  { key: 'low', label: '轻微' },
];

const statusTabs = [
  { key: 'pending', label: '未解决' },
  { key: 'resolved', label: '已解决' },
  { key: 'all', label: '全部' },
];

const typeTabs = [
  { key: 'all', label: '全部类型' },
  { key: 'arithmetic', label: '算术勾稽' },
  { key: 'identity', label: '恒等式校验' },
  { key: 'cross_statement', label: '跨表勾稽' },
  { key: 'consistency', label: '一致性校验' },
];

/** 冲突类型分组名称 */
const TYPE_GROUP_NAMES: Record<string, string> = {
  arithmetic: '算术勾稽',
  identity: '恒等式校验',
  cross_statement: '跨表勾稽',
  cross_table: '跨表勾稽',
  consistency: '一致性校验',
  validation: '比率校验',
  articulation: '勾稽关系',
  balance: '平衡校验',
};

function ConflictView() {
  const { taskId: urlTaskId } = useParams<{ taskId: string }>();
  const storeTaskId = useUploadStore((state) => state.currentTaskId);
  const taskId = urlTaskId ? parseInt(urlTaskId, 10) : storeTaskId;
  const { reportList, fetchReportList } = useReportStore();
  const { showToast } = useUIStore();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [conflictData, setConflictData] = useState<ConflictResult | null>(null);
  const [severityFilter, setSeverityFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('pending');
  const [typeFilter, setTypeFilter] = useState('all');
  const [searchKeyword, setSearchKeyword] = useState('');
  const [selectedConflict, setSelectedConflict] = useState<any>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [viewMode, setViewMode] = useState<'grid' | 'group'>('grid');
  const [highlightedType, setHighlightedType] = useState<string | null>(null);
  const [reportSelectorOpen, setReportSelectorOpen] = useState(false);
  const [mobileSearchOpen, setMobileSearchOpen] = useState(false);
  const [selectedConflictIds, setSelectedConflictIds] = useState<number[]>([]);
  const [batchActionLoading, setBatchActionLoading] = useState(false);
  const [batchMode, setBatchMode] = useState(false);
  const selectorRef = useRef<HTMLDivElement>(null);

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

  const fetchData = async () => {
    if (!taskId) return;
    setLoading(true);
    try {
      const data = await getConflicts(taskId);
      setConflictData(data);
    } catch (error) {
      console.error('获取冲突数据失败:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    fetchReportList();
  }, [taskId]);

  // 监听分析完成事件，自动刷新冲突数据
  useEffect(() => {
    const handler = (e: Event) => {
      const { taskId: completedTaskId } = (e as CustomEvent).detail || {};
      if (completedTaskId && completedTaskId === taskId) {
        fetchData();
        fetchReportList();
      }
    };
    window.addEventListener('analysis-complete', handler);
    return () => window.removeEventListener('analysis-complete', handler);
  }, [taskId]);

  const conflicts = conflictData?.conflicts || [];

  // 获取关联报告的项目信息
  const currentReport = reportList.find((r: any) => r.task_id === taskId);
  const companyName = (currentReport as any)?.company_name || '';
  const reportPeriod = (currentReport as any)?.report_period || '';
  const reportTitle = (currentReport as any)?.report_title || (currentReport as any)?.title || '';

  // 已完成的报告列表（用于切换）
  // 兼容多种状态字段命名：report_status / status / generation_status
  const completedReports = reportList.filter((r: any) => {
    const status = r.report_status || r.status || r.generation_status || '';
    return status === 'generated' || status === 'completed';
  });

  const filteredConflicts = conflicts.filter((c) => {
    const severityMatch = severityFilter === 'all' || c.severity === severityFilter;
    const statusMatch = statusFilter === 'all' || c.status === statusFilter;
    const typeMatch = typeFilter === 'all' || c.conflict_type === typeFilter;
    const keywordMatch = !searchKeyword ||
      c.metric_name.toLowerCase().includes(searchKeyword.toLowerCase()) ||
      c.conflict_type_name.toLowerCase().includes(searchKeyword.toLowerCase());
    return severityMatch && statusMatch && typeMatch && keywordMatch;
  });

  // 冲突类型分布数据（用于图表）
  const conflictTypeData = useMemo(() => {
    const typeCounts: Record<string, number> = {};
    conflicts.forEach((c: any) => {
      const typeKey = c.conflict_type || c.rule_category || 'other';
      const typeName = TYPE_GROUP_NAMES[typeKey] || c.conflict_type_name || typeKey;
      typeCounts[typeName] = (typeCounts[typeName] || 0) + 1;
    });
    return Object.entries(typeCounts)
      .sort((a, b) => b[1] - a[1])
      .map(([name, value]) => ({ name, value }));
  }, [conflicts]);

  const handleOpenDetail = (conflict: any) => {
    setSelectedConflict(conflict);
    setDetailOpen(true);
  };

  // 跳转到关联报告章节
  const handleChapterJump = useCallback((chapterNo: string) => {
    const currentReport = reportList.find((r: any) => r.task_id === taskId);
    if (currentReport) {
      const reportId = (currentReport as any).report_id || (currentReport as any).id;
      if (reportId) {
        navigate(`/reports/${reportId}`);
      }
    }
  }, [reportList, taskId, navigate]);

  // 切换报告
  const handleSelectReport = (report: any) => {
    const reportTaskId = report.task_id;
    if (reportTaskId === taskId) {
      setReportSelectorOpen(false);
      return;
    }
    navigate(`/conflict/${reportTaskId}`);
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

  // 切换冲突选择
  const toggleConflictSelection = (conflictId: number) => {
    setSelectedConflictIds((prev) =>
      prev.includes(conflictId)
        ? prev.filter((id) => id !== conflictId)
        : [...prev, conflictId]
    );
  };

  // 全选/取消全选
  const toggleSelectAll = () => {
    if (selectedConflictIds.length === filteredConflicts.length) {
      setSelectedConflictIds([]);
    } else {
      setSelectedConflictIds(filteredConflicts.map((c) => c.conflict_id || c.id));
    }
  };

  // 批量解决
  const handleBatchResolve = async () => {
    if (selectedConflictIds.length === 0 || !taskId) return;
    setBatchActionLoading(true);
    try {
      await batchResolveConflicts(taskId, selectedConflictIds, '批量解决');
      const count = selectedConflictIds.length;
      showToast(`已批量解决 ${count} 项冲突${statusFilter === 'pending' ? '（可切换到"全部"或"已解决"查看）' : ''}`, 'success');
      setSelectedConflictIds([]);
      // 如果当前筛选"未解决"，批量解决后自动切换到"全部"以便查看结果
      if (statusFilter === 'pending') {
        setStatusFilter('all');
      }
      fetchData();
    } catch (error: any) {
      console.error('批量解决失败:', error);
      showToast(error.message || '批量解决失败', 'error');
    } finally {
      setBatchActionLoading(false);
    }
  };

  // 批量忽略低风险
  const handleBatchIgnoreLowRisk = async () => {
    if (!taskId) return;
    setBatchActionLoading(true);
    try {
      const result: any = await batchIgnoreLowRisk(taskId, 'low');
      const count = result?.resolved_count || 0;
      showToast(`已忽略 ${count} 项低风险冲突${statusFilter === 'pending' ? '（可切换到"全部"或"已解决"查看）' : ''}`, 'success');
      setSelectedConflictIds([]);
      // 如果当前筛选"未解决"，批量忽略后自动切换到"全部"以便查看结果
      if (statusFilter === 'pending') {
        setStatusFilter('all');
      }
      fetchData();
    } catch (error: any) {
      console.error('批量忽略失败:', error);
      showToast(error.message || '批量忽略失败', 'error');
    } finally {
      setBatchActionLoading(false);
    }
  };

  // 重新检测
  const handleRedetect = async () => {
    if (!taskId) return;
    try {
      await redetectConflicts(taskId);
      showToast('重新检测完成', 'success');
      setSelectedConflictIds([]);
      fetchData();
    } catch (error: any) {
      console.error('重新检测失败:', error);
      showToast(error.message || '重新检测失败', 'error');
    }
  };

  // 按类型分组的冲突数据
  const groupedConflicts = viewMode === 'group'
    ? filteredConflicts.reduce((groups: Record<string, any[]>, conflict) => {
        const typeKey = conflict.conflict_type || 'other';
        if (!groups[typeKey]) groups[typeKey] = [];
        groups[typeKey].push(conflict);
        return groups;
      }, {})
    : {};

  const severityCounts = {
    high: conflicts.filter((c) => c.severity === 'high').length,
    medium: conflicts.filter((c) => c.severity === 'medium').length,
    low: conflicts.filter((c) => c.severity === 'low').length,
  };

  return (
    <div className="h-full flex flex-col">
      <Header
        title="冲突检测"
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
                      const isActive = reportTaskId === taskId;
                      return (
                        <button
                          key={report.report_id || report.id}
                          onClick={() => handleSelectReport(report)}
                          className={clsx(
                            'w-full px-3 py-2.5 text-left hover:bg-slate-50 transition-colors',
                            isActive && 'bg-amber-50'
                          )}
                        >
                          <div className="flex items-center gap-2">
                            <FileText className={clsx('w-4 h-4 flex-shrink-0', isActive ? 'text-amber-500' : 'text-slate-400')} />
                            <div className="flex-1 min-w-0">
                              <p className={clsx('text-sm font-medium truncate', isActive ? 'text-amber-700' : 'text-slate-700')}>
                                {report.report_title || report.title || report.company_name || '未命名报告'}
                              </p>
                              <p className="text-xs text-slate-400 truncate">
                                {report.report_period || ''}
                              </p>
                            </div>
                            {isActive && (
                              <div className="w-2 h-2 rounded-full bg-amber-500 flex-shrink-0" />
                            )}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
            {/* 移动端搜索按钮 */}
            <button
              onClick={() => setMobileSearchOpen(!mobileSearchOpen)}
              className="sm:hidden p-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors min-w-10 min-h-10 flex items-center justify-center active:scale-95"
              aria-label="搜索"
            >
              <Search className="w-4 h-4" />
            </button>
            <Button
              variant="ghost"
              size="sm"
              leftIcon={<RefreshCw className="w-4 h-4" />}
              onClick={handleRedetect}
              className="hidden sm:inline-flex"
            >
              重新检测
            </Button>
          </>
        }
      />

      {/* 移动端搜索框 */}
      {mobileSearchOpen && (
        <div className="sm:hidden px-3 pb-3 bg-white/80 backdrop-blur-md border-b border-slate-200">
          <SearchInput
            value={searchKeyword}
            onChange={setSearchKeyword}
            placeholder="搜索冲突项..."
            className="w-full"
            autoFocus
          />
        </div>
      )}

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="page-container space-y-4 sm:space-y-6 px-3 sm:px-4 md:px-6 py-4 sm:py-6">
        {/* 加载状态 */}
        {loading && (
          <div className="flex items-center justify-center py-16 sm:py-20">
            <div className="text-center">
              <div className="w-10 h-10 border-4 border-amber-200 border-t-amber-600 rounded-full animate-spin mx-auto mb-4"></div>
              <p className="text-slate-500">正在加载冲突检测数据...</p>
            </div>
          </div>
        )}

        {/* 无数据空状态 */}
        {!loading && !conflictData && (
          <Card>
            <EmptyState
              type="no-data"
              title="暂无冲突数据"
              description="上传财务报表后系统将自动进行勾稽校验"
              action={
                <Button
                  variant="primary"
                  onClick={() => navigate('/')}
                  leftIcon={<FileText className="w-4 h-4" />}
                  size="sm"
                >
                  去上传报表
                </Button>
              }
            />
          </Card>
        )}

        {!loading && conflictData && (
          <>
            {/* 项目信息 */}
            {(companyName || reportPeriod || reportTitle) && (
              <Card className="p-4 sm:p-5 bg-gradient-to-r from-amber-50/50 to-slate-50 border-amber-100">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-amber-100 flex items-center justify-center flex-shrink-0">
                      <Target className="w-5 h-5 text-amber-600" />
                    </div>
                    <div className="min-w-0">
                      <h2 className="text-base sm:text-lg font-semibold text-slate-900 truncate">
                        {companyName || reportTitle || '待分析公司'}
                      </h2>
                      <p className="text-xs sm:text-sm text-slate-500">
                        报告期间：{reportPeriod || '--'} · 勾稽校验 {conflictData?.total_checked ?? 0} 项，发现 {conflictData?.total_conflicts ?? 0} 处不一致
                      </p>
                    </div>
                  </div>
                  {currentReport && (
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={handleGoToReport}
                      rightIcon={<ArrowRight className="w-4 h-4" />}
                      className="self-start sm:self-auto w-full sm:w-auto justify-center"
                    >
                      查看报告
                    </Button>
                  )}
                </div>
              </Card>
            )}

            {/* 概览卡片 */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
              <Card className="p-4 sm:p-5">
                <div className="flex items-center justify-between mb-1.5 sm:mb-2">
                  <p className="text-xs sm:text-sm text-slate-500">检测项目</p>
                  <Zap className="w-4 h-4 sm:w-5 sm:h-5 text-primary-500" />
                </div>
                <p className="text-xl sm:text-2xl font-bold text-slate-900">{conflictData?.total_checked ?? 0}</p>
                <p className="text-xs text-slate-400 mt-1">项勾稽关系校验</p>
              </Card>
              <Card className="p-4 sm:p-5">
                <div className="flex items-center justify-between mb-1.5 sm:mb-2">
                  <p className="text-xs sm:text-sm text-slate-500">严重冲突</p>
                  <XCircle className="w-4 h-4 sm:w-5 sm:h-5 text-red-500" />
                </div>
                <p className="text-xl sm:text-2xl font-bold text-red-600">{severityCounts.high}</p>
                <div className="mt-1.5 sm:mt-2 h-1.5 bg-red-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-red-500 rounded-full"
                    style={{ width: `${conflictData?.total_conflicts ? (severityCounts.high / conflictData.total_conflicts) * 100 : 0}%` }}
                  />
                </div>
              </Card>
              <Card className="p-4 sm:p-5">
                <div className="flex items-center justify-between mb-1.5 sm:mb-2">
                  <p className="text-xs sm:text-sm text-slate-500">中等冲突</p>
                  <AlertCircle className="w-4 h-4 sm:w-5 sm:h-5 text-amber-500" />
                </div>
                <p className="text-xl sm:text-2xl font-bold text-amber-600">{severityCounts.medium}</p>
                <div className="mt-1.5 sm:mt-2 h-1.5 bg-amber-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-amber-500 rounded-full"
                    style={{ width: `${conflictData?.total_conflicts ? (severityCounts.medium / conflictData.total_conflicts) * 100 : 0}%` }}
                  />
                </div>
              </Card>
              <Card className="p-4 sm:p-5">
                <div className="flex items-center justify-between mb-1.5 sm:mb-2">
                  <p className="text-xs sm:text-sm text-slate-500">通过率</p>
                  <Shield className="w-4 h-4 sm:w-5 sm:h-5 text-emerald-500" />
                </div>
                <p className="text-xl sm:text-2xl font-bold text-emerald-600">{conflictData?.pass_rate ?? 0}%</p>
                <p className="text-xs text-slate-400 mt-1">{conflictData?.passed_checks ?? 0} 项通过</p>
              </Card>
            </div>

            {/* 数据可视化 */}
            {conflicts.length > 0 && (
              <div className="grid sm:grid-cols-2 gap-4 sm:gap-6">
                <Card className="p-4 sm:p-5">
                  <PieChart
                    title="严重程度分布"
                    data={[
                      { name: '严重', value: severityCounts.high, color: '#ef4444' },
                      { name: '中等', value: severityCounts.medium, color: '#f59e0b' },
                      { name: '轻微', value: severityCounts.low, color: '#3b82f6' },
                    ].filter((d) => d.value > 0)}
                    height={220}
                  />
                </Card>
                <Card className="p-4 sm:p-5">
                  <VBarChart
                    title="冲突类型分布"
                    data={conflictTypeData}
                    height={220}
                    layout="vertical"
                    unit="项"
                  />
                </Card>
              </div>
            )}

            {/* 筛选栏 */}
            <Card className="pt-4 sm:pt-5 pb-3 sm:pb-4 px-3 sm:px-4 space-y-3 sm:space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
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
                <div className="flex items-center gap-2 sm:gap-3">
                  <div className="hidden sm:block">
                    <SearchInput
                      value={searchKeyword}
                      onChange={setSearchKeyword}
                      placeholder="搜索冲突项..."
                      className="w-full sm:w-64"
                    />
                  </div>
                  <Button
                    variant={batchMode ? 'primary' : 'secondary'}
                    size="sm"
                    leftIcon={<CheckCircle className="w-4 h-4" />}
                    onClick={() => {
                      setBatchMode(!batchMode);
                      if (batchMode) {
                        setSelectedConflictIds([]);
                      }
                    }}
                  >
                    {batchMode ? '退出批量' : '批量处理'}
                  </Button>
                </div>
              </div>

              {/* 状态筛选 */}
              <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0">
                <Tabs
                  tabs={statusTabs}
                  activeKey={statusFilter}
                  onChange={setStatusFilter}
                  variant="pills"
                  size="sm"
                  className="min-w-max"
                />
              </div>

              {/* 批量操作工具栏 - 仅在批量模式下显示 */}
              {batchMode && filteredConflicts.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
                  <div className="flex items-center gap-3">
                    <label className="flex items-center gap-2 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={selectedConflictIds.length === filteredConflicts.length && filteredConflicts.length > 0}
                        onChange={toggleSelectAll}
                        className="w-4 h-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                      />
                      <span className="text-sm text-slate-600">
                        已选 <span className="font-medium text-blue-600">{selectedConflictIds.length}</span> / {filteredConflicts.length}
                      </span>
                    </label>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={handleBatchIgnoreLowRisk}
                      disabled={batchActionLoading || severityCounts.low === 0}
                    >
                      忽略全部低风险
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={handleBatchResolve}
                      disabled={batchActionLoading || selectedConflictIds.length === 0}
                    >
                      批量解决
                    </Button>
                  </div>
                </div>
              )}

              <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0">
                <Tabs
                  tabs={typeTabs}
                  activeKey={typeFilter}
                  onChange={setTypeFilter}
                  variant="underline"
                  size="sm"
                  className="min-w-max"
                />
              </div>
            </Card>

            {/* 冲突列表标题和视图切换 */}
            <div className="flex items-center justify-between text-xs sm:text-sm">
              <span className="text-slate-500">
                共发现 <span className="font-medium text-slate-700">{filteredConflicts.length}</span> 处冲突
              </span>
              {/* 视图切换 */}
              <div className="flex items-center gap-1 bg-slate-100 rounded-lg p-1">
                <button
                  onClick={() => setViewMode('grid')}
                  className={clsx(
                    'flex items-center gap-1 px-2.5 sm:px-3 py-1.5 rounded-md text-xs font-medium transition-all active:scale-95',
                    viewMode === 'grid'
                      ? 'bg-white text-slate-700 shadow-sm'
                      : 'text-slate-500 hover:text-slate-700'
                  )}
                  aria-label="网格视图"
                >
                  <LayoutGrid className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">网格</span>
                </button>
                <button
                  onClick={() => setViewMode('group')}
                  className={clsx(
                    'flex items-center gap-1 px-2.5 sm:px-3 py-1.5 rounded-md text-xs font-medium transition-all active:scale-95',
                    viewMode === 'group'
                      ? 'bg-white text-slate-700 shadow-sm'
                      : 'text-slate-500 hover:text-slate-700'
                  )}
                  aria-label="分组视图"
                >
                  <List className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">分组</span>
                </button>
              </div>
            </div>

            {filteredConflicts.length === 0 ? (
              <Card>
                <EmptyState
                  type="no-results"
                  title="未找到冲突"
                  description="当前筛选条件下没有冲突记录"
                />
              </Card>
            ) : viewMode === 'group' ? (
              /* 分组视图 */
              <div className="space-y-5 sm:space-y-6">
                {Object.entries(groupedConflicts).map(([typeKey, groupConflicts]) => (
                  <div key={typeKey}>
                    <div className="flex items-center gap-2 sm:gap-3 mb-2.5 sm:mb-3">
                      <h3 className="text-sm sm:text-base font-semibold text-slate-800 truncate">
                        {TYPE_GROUP_NAMES[typeKey] || typeKey}
                      </h3>
                      <Badge variant="default" size="sm">
                        {(groupConflicts as any[]).length} 项
                      </Badge>
                      <button
                        onMouseEnter={() => setHighlightedType(typeKey)}
                        onMouseLeave={() => setHighlightedType(null)}
                        className="text-xs text-primary-500 hover:text-primary-700 transition-colors flex-shrink-0"
                      >
                        高亮关联
                      </button>
                    </div>
                    <div className="grid sm:grid-cols-2 gap-3 sm:gap-4">
                      {(groupConflicts as any[]).map((conflict) => (
                        <ConflictCard
                          key={conflict.conflict_id}
                          conflict={conflict}
                          onClick={() => handleOpenDetail(conflict)}
                          onChapterClick={handleChapterJump}
                          isHighlighted={highlightedType === typeKey}
                          showCheckbox={batchMode}
                          selected={selectedConflictIds.includes(conflict.conflict_id || conflict.id)}
                          onSelectChange={(selected) => toggleConflictSelection(conflict.conflict_id || conflict.id)}
                        />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              /* 网格视图 */
              <div className="grid sm:grid-cols-2 gap-3 sm:gap-4">
                {filteredConflicts.map((conflict) => (
                  <ConflictCard
                    key={conflict.conflict_id}
                    conflict={conflict}
                    onClick={() => handleOpenDetail(conflict)}
                    onChapterClick={handleChapterJump}
                    showCheckbox={batchMode}
                    selected={selectedConflictIds.includes(conflict.conflict_id || conflict.id)}
                    onSelectChange={(selected) => toggleConflictSelection(conflict.conflict_id || conflict.id)}
                  />
                ))}
              </div>
            )}
          </>
        )}
        </div>
      </div>

      {/* 详情弹窗 */}
      <Modal
        open={detailOpen}
        onClose={() => setDetailOpen(false)}
        title="冲突详情"
        size="xl"
      >
        {selectedConflict && (
          <div className="space-y-4 sm:space-y-5">
            {/* 冲突信息 */}
            <div className="bg-red-50 rounded-xl p-3 sm:p-4 border border-red-100">
              <div className="flex items-center gap-2 mb-2 flex-wrap">
                <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0" />
                <span className="font-semibold text-red-700">{selectedConflict.conflict_type_name}</span>
                <Badge variant="danger" dot>
                  {selectedConflict.severity === 'high' ? '严重' : selectedConflict.severity === 'medium' ? '中等' : '轻微'}
                </Badge>
              </div>
              <p className="text-sm text-red-600">{selectedConflict.description}</p>
            </div>

            {/* 数据对比 */}
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3">数据对比</h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
                <div className="bg-slate-50 rounded-xl p-3 sm:p-4">
                  <p className="text-xs text-slate-500 mb-1">报表值 (来源A)</p>
                  <p className="text-sm font-medium text-slate-700 mb-2 truncate">{selectedConflict.statement_source_a}</p>
                  <p className="text-xl sm:text-2xl font-bold text-slate-900">{selectedConflict.value_a_display}</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-3 sm:p-4">
                  <p className="text-xs text-slate-500 mb-1">计算/勾稽值 (来源B)</p>
                  <p className="text-sm font-medium text-slate-700 mb-2 truncate">{selectedConflict.check_type_name}</p>
                  <p className="text-xl sm:text-2xl font-bold text-slate-900">{selectedConflict.value_b_display}</p>
                </div>
              </div>
            </div>

            {/* 差异 */}
            <div className="bg-amber-50 rounded-xl p-3 sm:p-4 border border-amber-100">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-amber-700">差异金额</span>
                <span className="text-base sm:text-lg font-bold text-amber-600">
                  {selectedConflict.difference_ratio != null
                    ? (selectedConflict.difference_ratio * 100).toFixed(2) + '%'
                    : '--'}
                </span>
              </div>
              <div className="mt-2 h-2 bg-amber-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-amber-500 rounded-full"
                  style={{
                    width: `${Math.min(
                      (selectedConflict.difference_ratio || 0) * 100 * 10,
                      100
                    )}%`,
                  }}
                />
              </div>
            </div>

            {/* 计算过程 */}
            {selectedConflict.calc_process && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-3">计算过程</h4>
                <div className="bg-slate-900 rounded-xl p-3 sm:p-4 font-mono text-xs sm:text-sm overflow-x-auto">
                  <p className="text-slate-300 whitespace-pre-wrap">{selectedConflict.calc_process}</p>
                </div>
              </div>
            )}

            {/* 数据来源追溯 */}
            {(selectedConflict.data_source_info || selectedConflict.source_items_detail) && (
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <div className="bg-slate-50 px-4 py-3 border-b border-slate-200 flex items-center gap-2">
                  <Database className="w-4 h-4 text-primary-600" />
                  <h4 className="text-sm font-semibold text-slate-700">数据来源追溯</h4>
                  {selectedConflict.data_quality_level && (
                    <span className={clsx(
                      "ml-auto px-2 py-0.5 text-xs font-medium rounded-full",
                      selectedConflict.data_quality_level === 'verified' && "bg-emerald-100 text-emerald-700",
                      selectedConflict.data_quality_level === 'warning' && "bg-amber-100 text-amber-700",
                      selectedConflict.data_quality_level === 'error' && "bg-red-100 text-red-700",
                      !['verified', 'warning', 'error'].includes(selectedConflict.data_quality_level) && "bg-slate-100 text-slate-700",
                    )}>
                      数据质量: {selectedConflict.data_quality_level === 'verified' ? '已验证' : selectedConflict.data_quality_level === 'warning' ? '待复核' : selectedConflict.data_quality_level}
                    </span>
                  )}
                </div>
                <div className="p-4 space-y-4 sm:space-y-5">
                  {/* 来源报表 */}
                  {selectedConflict.source_statements && selectedConflict.source_statements.length > 0 && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-2">来源报表</p>
                      <div className="flex flex-wrap gap-2">
                        {selectedConflict.source_statements.map((stmt: any, idx: number) => (
                          <span key={idx} className="inline-flex items-center gap-1 px-2.5 py-1 bg-primary-50 text-primary-700 text-xs rounded-md">
                            <FileBarChart className="w-3 h-3" />
                            {stmt.statement_name || stmt.statement_type}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 来源项目明细 */}
                  {selectedConflict.source_items_detail && selectedConflict.source_items_detail.length > 0 && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-2">来源科目明细</p>
                      <div className="bg-slate-50 rounded-lg overflow-x-auto">
                        <table className="w-full text-xs">
                          <thead>
                            <tr className="bg-slate-100 text-slate-600">
                              <th className="text-left px-3 py-2 font-medium">科目名称</th>
                              <th className="text-right px-3 py-2 font-medium">本期值</th>
                              <th className="text-left px-3 py-2 font-medium">来源端</th>
                              <th className="text-left px-3 py-2 font-medium">单元格</th>
                            </tr>
                          </thead>
                          <tbody>
                            {selectedConflict.source_items_detail.map((item: any, idx: number) => (
                              <tr key={idx} className="border-t border-slate-200">
                                <td className="px-3 py-2 text-slate-700">{item.subject_name}</td>
                                <td className="px-3 py-2 text-right text-slate-700 font-mono">{item.current_value?.toLocaleString?.() ?? item.current_value}</td>
                                <td className="px-3 py-2 text-slate-500">
                                  <span className={clsx(
                                    "px-1.5 py-0.5 rounded text-xs",
                                    item.side === 'a' ? "bg-blue-100 text-blue-700" : "bg-purple-100 text-purple-700"
                                  )}>
                                    {item.side === 'a' ? '端A' : '端B'}
                                  </span>
                                </td>
                                <td className="px-3 py-2 text-slate-500 font-mono">{item.cell_address || '-'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}

                  {/* 检测方法 */}
                  {selectedConflict.check_method && (
                    <div>
                      <p className="text-xs font-medium text-slate-500 mb-1.5">检测方法</p>
                      <p className="text-sm text-slate-700 leading-relaxed">{selectedConflict.check_method}</p>
                    </div>
                  )}

                  {/* 采集与验证信息 */}
                  <div className="grid grid-cols-2 gap-3 sm:gap-4 pt-3 border-t border-slate-100">
                    {selectedConflict.collected_at && (
                      <div className="flex items-start gap-2">
                        <Clock className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-xs text-slate-500 mb-0.5">检测时间</p>
                          <p className="text-sm text-slate-700">{selectedConflict.collected_at}</p>
                        </div>
                      </div>
                    )}
                    {selectedConflict.responsible_person && (
                      <div className="flex items-start gap-2">
                        <User className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-xs text-slate-500 mb-0.5">责任人</p>
                          <p className="text-sm text-slate-700">{selectedConflict.responsible_person}</p>
                        </div>
                      </div>
                    )}
                    {selectedConflict.verification_status && (
                      <div className="flex items-start gap-2">
                        {selectedConflict.verification_status === 'auto_verified' || selectedConflict.verification_status === 'verified' ? (
                          <CheckCircle className="w-4 h-4 text-emerald-500 mt-0.5 flex-shrink-0" />
                        ) : (
                          <AlertCircle className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
                        )}
                        <div>
                          <p className="text-xs text-slate-500 mb-0.5">验证状态</p>
                          <p className="text-sm text-slate-700 leading-relaxed">
                            {selectedConflict.verification_status === 'auto_verified' ? '自动验证通过' :
                             selectedConflict.verification_status === 'verified' ? '已验证' :
                             selectedConflict.verification_status === 'needs_review' ? '待人工复核' :
                             selectedConflict.verification_status === 'pending' ? '待验证' :
                             selectedConflict.verification_status}
                          </p>
                        </div>
                      </div>
                    )}
                    {selectedConflict.verified_at && (
                      <div className="flex items-start gap-2">
                        <CheckCircle className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-xs text-slate-500 mb-0.5">验证时间</p>
                          <p className="text-sm text-slate-700">{selectedConflict.verified_at}</p>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* 验证说明 */}
                  {selectedConflict.verification_note && (
                    <div className="bg-blue-50 border border-blue-100 rounded-lg p-3">
                      <p className="text-xs font-medium text-blue-700 mb-1">验证说明</p>
                      <p className="text-sm text-blue-600">{selectedConflict.verification_note}</p>
                    </div>
                  )}

                  {/* 数据追溯ID */}
                  {selectedConflict.data_trace_id && (
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      <Link2 className="w-3.5 h-3.5" />
                      <span>数据追溯ID:</span>
                      <code className="font-mono bg-slate-100 px-1.5 py-0.5 rounded">{selectedConflict.data_trace_id}</code>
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

export default ConflictView;
