import { useState, useEffect, useCallback } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { FileText, Plus, Grid3X3, List, AlertTriangle, BarChart3, Trash2, GitCompare } from 'lucide-react';
import Header from '@/components/layout/Header';
import ReportCard from '@/components/report/ReportCard';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import SearchInput from '@/components/common/SearchInput';
import { useReportStore } from '@/stores/useReportStore';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import { useUIStore } from '@/stores/useUIStore';
import EmptyState from '@/components/common/EmptyState';
import Skeleton from '@/components/common/Skeleton';
import type { RiskLevel, ReportValidityStatus } from '@/types';
import clsx from 'clsx';
import ReportComparePanel from '@/components/report/ReportComparePanel';
import { formatDate } from '@/utils/format';
import { getValidityMeta, formatCountValue } from '@/utils/reportValidity';

type ReportType = 'financial' | 'risk';

const reportTypeTabs = [
  { key: 'financial', label: '财务分析报告', icon: <BarChart3 className="w-4 h-4" /> },
  { key: 'risk', label: '风险分析报告', icon: <AlertTriangle className="w-4 h-4" /> },
];

const statusTabs = [
  { key: 'all', label: '全部' },
  { key: 'generated', label: '已生成' },
  { key: 'generating', label: '生成中' },
  { key: 'draft', label: '草稿' },
];

const levelColors: Record<RiskLevel, string> = {
  high: 'text-red-600',
  medium: 'text-orange-600',
  warning: 'text-amber-600',
  normal: 'text-emerald-600',
};

const levelLabels: Record<RiskLevel, string> = {
  high: '高风险',
  medium: '中风险',
  warning: '需关注',
  normal: '正常',
};

function ReportListView() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const reportType = (searchParams.get('type') as ReportType) || 'financial';

  // 财务分析报告 store
  const {
    reportList: financialList,
    listLoading: financialLoading,
    total: financialTotal,
    searchKeyword: financialKeyword,
    statusFilter: financialStatus,
    fetchReportList,
    setSearchKeyword: setFinancialKeyword,
    setStatusFilter: setFinancialStatus,
    deleteReport,
  } = useReportStore();

  // 风险分析报告 store
  const {
    riskReportList,
    listLoading: riskLoading,
    listTotal: riskTotal,
    listSearchKeyword: riskKeyword,
    listStatusFilter: riskStatus,
    fetchRiskReportList,
    setListSearchKeyword: setRiskKeyword,
    setListStatusFilter: setRiskStatus,
    deleteRiskReport,
  } = useRiskReportStore();

  const { showToast } = useUIStore();

  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');

  // 多期对比模式
  const compareMode = searchParams.get('compare') === '1' && reportType === 'financial';

  const handleEnterCompare = () => {
    const newParams = new URLSearchParams(searchParams);
    newParams.set('compare', '1');
    setSearchParams(newParams, { replace: true });
  };

  const handleExitCompare = () => {
    const newParams = new URLSearchParams(searchParams);
    newParams.delete('compare');
    setSearchParams(newParams, { replace: true });
  };

  // 删除确认弹窗状态
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<{ id: number; name: string; type: ReportType } | null>(null);
  const [confirmText, setConfirmText] = useState('');
  const [deleting, setDeleting] = useState(false);

  // 当前类型对应的数据
  const isRisk = reportType === 'risk';
  const reportList = isRisk ? riskReportList : financialList;
  const listLoading = isRisk ? riskLoading : financialLoading;
  const total = isRisk ? riskTotal : financialTotal;
  const searchKeyword = isRisk ? riskKeyword : financialKeyword;
  const statusFilter = isRisk ? riskStatus : financialStatus;

  // 切换报告类型
  const handleTypeChange = (key: string) => {
    setSearchParams({ type: key });
  };

  // 搜索
  const handleSearch = (value: string) => {
    if (isRisk) {
      setRiskKeyword(value);
    } else {
      setFinancialKeyword(value);
    }
  };

  // 状态筛选
  const handleStatusChange = (key: string) => {
    if (isRisk) {
      setRiskStatus(key);
    } else {
      setFinancialStatus(key);
    }
  };

  // 获取列表数据
  useEffect(() => {
    if (isRisk) {
      fetchRiskReportList({ keyword: riskKeyword, status: riskStatus });
    } else {
      fetchReportList({ keyword: financialKeyword, status: financialStatus });
    }
  }, [isRisk, riskKeyword, riskStatus, financialKeyword, financialStatus, fetchRiskReportList, fetchReportList]);

  // 监听分析开始和完成事件，自动刷新报告列表
  useEffect(() => {
    const handler = () => {
      if (isRisk) {
        fetchRiskReportList({ keyword: riskKeyword, status: riskStatus });
      } else {
        fetchReportList({ keyword: financialKeyword, status: financialStatus });
      }
    };
    window.addEventListener('analysis-complete', handler);
    window.addEventListener('analysis-started', handler);
    window.addEventListener('report-states-changed', handler);
    return () => {
      window.removeEventListener('analysis-complete', handler);
      window.removeEventListener('analysis-started', handler);
      window.removeEventListener('report-states-changed', handler);
    };
  }, [isRisk, riskKeyword, riskStatus, financialKeyword, financialStatus, fetchRiskReportList, fetchReportList]);

  // 轮询：当存在"生成中"的报告时，每5秒刷新一次列表
  useEffect(() => {
    const hasGenerating = reportList.some(
      (r: any) => r.report_status === 'generating' || r.generation_status === 'generating'
    );
    // 如果当前筛选的是"生成中"或"全部"，且列表为空，也启动轮询（可能是刚上传还没显示出来）
    const shouldPoll = hasGenerating || (statusFilter === 'generating' && listLoading === false && reportList.length === 0);
    if (!shouldPoll) return;

    const interval = setInterval(() => {
      if (isRisk) {
        fetchRiskReportList({ keyword: riskKeyword, status: riskStatus });
      } else {
        fetchReportList({ keyword: financialKeyword, status: financialStatus });
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [reportList, isRisk, riskKeyword, riskStatus, financialKeyword, financialStatus, statusFilter, listLoading, fetchRiskReportList, fetchReportList]);

  // 报告有效性标识（待确认已失效 / 历史版本 / 只读）
  const renderValidityBadge = (
    validityStatus?: ReportValidityStatus,
    isCurrent?: boolean,
    readOnly?: boolean
  ) => {
    const meta = getValidityMeta(validityStatus, isCurrent);
    if (!meta && !readOnly) return null;
    return (
      <>
        {meta && (
          <span
            className={clsx(
              'inline-flex items-center px-2 py-0.5 rounded-full border text-xs font-medium',
              meta.tone === 'warning'
                ? 'bg-amber-50 text-amber-700 border-amber-200'
                : 'bg-slate-50 text-slate-600 border-slate-200'
            )}
          >
            {meta.label}
          </span>
        )}
        {readOnly && (
          <span className="inline-flex items-center px-2 py-0.5 rounded-full border border-slate-200 bg-white text-xs font-medium text-slate-500">
            只读
          </span>
        )}
      </>
    );
  };

  // 点击卡片跳转
  const handleCardClick = (reportId: number) => {
    if (isRisk) {
      navigate(`/reports/${reportId}/risk`);
    } else {
      navigate(`/reports/${reportId}`);
    }
  };

  // 打开删除确认弹窗
  const handleOpenDelete = (e: React.MouseEvent, id: number, name: string, type: ReportType) => {
    e.stopPropagation();
    setDeleteTarget({ id, name, type });
    setConfirmText('');
    setDeleteModalOpen(true);
  };

  // 关闭删除确认弹窗
  const handleCloseDeleteModal = useCallback(() => {
    if (deleting) return;
    setDeleteModalOpen(false);
    setDeleteTarget(null);
    setConfirmText('');
  }, [deleting]);

  // ESC键关闭删除弹窗
  useEffect(() => {
    if (!deleteModalOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        handleCloseDeleteModal();
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [deleteModalOpen, handleCloseDeleteModal]);

  // 确认删除
  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      let success = false;
      if (deleteTarget.type === 'financial') {
        success = await deleteReport(deleteTarget.id);
      } else {
        success = await deleteRiskReport(deleteTarget.id);
      }
      if (success) {
        showToast('报告删除成功', 'success');
        setDeleteModalOpen(false);
        setDeleteTarget(null);
        setConfirmText('');
      } else {
        showToast('删除失败，请重试', 'error');
      }
    } catch {
      showToast('删除失败，请重试', 'error');
    } finally {
      setDeleting(false);
    }
  };

  // 智能生成确认文字：如果名称已包含"报告"则不再追加
  const expectedConfirmText = deleteTarget
    ? deleteTarget.name.includes('报告')
      ? `确认删除${deleteTarget.name}`
      : `确认删除${deleteTarget.name}报告`
    : '';
  const canDelete = confirmText === expectedConfirmText;

  // 风险报告的列表视图渲染
  const renderRiskListMode = () => (
    <div className="space-y-2">
      {riskReportList.map((report) => (
        <div key={report.report_id} className="relative group">
          <Card
          hover
          className="p-3 md:p-4 cursor-pointer"
          onClick={() => handleCardClick(report.report_id)}
        >
          <div className="flex items-center gap-3 md:gap-4">
            <div className="w-8 h-8 md:w-10 md:h-10 rounded-lg bg-orange-50 flex items-center justify-center flex-shrink-0">
              <AlertTriangle className="w-4 h-4 md:w-5 md:h-5 text-orange-500" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <h3 className="font-medium text-slate-900 truncate text-sm md:text-base">
                  {report.report_title}
                </h3>
                <span className="text-xs text-slate-400 hidden sm:inline">
                  {report.report_type_name}
                </span>
              </div>
              <p className="text-xs md:text-sm text-slate-500 truncate mt-0.5">
                {report.enterprise_name} · {report.report_period}
              </p>
            </div>
            <div className="hidden md:flex items-center gap-6 flex-shrink-0">
              <div className="text-center">
                <p className="text-sm font-semibold text-slate-700">{report.total_risk_count}</p>
                <p className="text-xs text-slate-400">检测项</p>
              </div>
              <div className="text-center">
                <p className={clsx('text-sm font-semibold', levelColors[report.overall_level])}>
                  {report.high_risk_count}
                </p>
                <p className="text-xs text-slate-400">高风险</p>
              </div>
              <div className="text-center">
                <p className={clsx('text-sm font-semibold', levelColors[report.overall_level])}>
                  {levelLabels[report.overall_level]}
                </p>
                <p className="text-xs text-slate-400">整体等级</p>
              </div>
              <div className="text-right w-24">
                <p className="text-sm text-slate-600">
                  {formatDate(report.generated_at)}
                </p>
              </div>
            </div>
            <div className="md:hidden text-right flex-shrink-0">
              <p className="text-xs text-slate-500">
                {formatDate(report.generated_at)}
              </p>
            </div>
          </div>
        </Card>
          <button
            onClick={(e) => handleOpenDelete(e, report.report_id, report.report_title, 'risk')}
            className="absolute top-2 right-2 p-1.5 rounded-lg bg-white/90 text-slate-400 hover:text-red-500 hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all shadow-sm"
            title="删除报告"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      ))}
    </div>
  );

  return (
    <div className="h-full flex flex-col">
      <Header
        title="报告列表"
        actions={
          <Button
            variant="primary"
            size="md"
            leftIcon={<Plus className="w-4 h-4" />}
            onClick={() => navigate('/')}
          >
            新建报告
          </Button>
        }
      />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="page-container space-y-4 md:space-y-6">
        {/* 类型切换 Tab */}
        <div className="flex overflow-x-auto -mx-1 px-1">
          <Tabs
            tabs={reportTypeTabs}
            activeKey={reportType}
            onChange={handleTypeChange}
            variant="underline"
            size="md"
          />
        </div>

        {/* 筛选栏 */}
        <Card className="p-3 md:p-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 md:gap-4">
            <div className="flex items-center gap-3 flex-wrap">
              {!isRisk && (
                <button
                  onClick={handleEnterCompare}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-primary-600 bg-primary-50 rounded-lg hover:bg-primary-100 transition-colors flex-shrink-0"
                >
                  <GitCompare className="w-4 h-4" />
                  多期对比
                </button>
              )}
              <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0 flex-1 min-w-0">
                <Tabs
                  tabs={statusTabs}
                  activeKey={statusFilter}
                  onChange={handleStatusChange}
                  variant="pills"
                  size="sm"
                />
              </div>
            </div>
            <div className="flex items-center gap-2 md:gap-3">
              <SearchInput
                value={searchKeyword}
                onChange={handleSearch}
                placeholder="搜索报告..."
                className="w-full sm:w-48 md:w-64"
              />
              <div className="flex items-center bg-slate-100 rounded-lg p-0.5 flex-shrink-0">
                <button
                  onClick={() => setViewMode('grid')}
                  className={clsx(
                    'p-1.5 rounded transition-colors',
                    viewMode === 'grid'
                      ? 'bg-white text-primary-600 shadow-sm'
                      : 'text-slate-400 hover:text-slate-600'
                  )}
                >
                  <Grid3X3 className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setViewMode('list')}
                  className={clsx(
                    'p-1.5 rounded transition-colors',
                    viewMode === 'list'
                      ? 'bg-white text-primary-600 shadow-sm'
                      : 'text-slate-400 hover:text-slate-600'
                  )}
                >
                  <List className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </Card>

        {/* 多期对比面板 */}
        {compareMode && (
          <ReportComparePanel onBack={handleExitCompare} />
        )}

        {/* 统计信息 + 报告列表（非对比模式时显示） */}
        {!compareMode && (
          <>
        {/* 统计信息 */}
        <div className="flex items-center justify-between text-xs md:text-sm">
          <span className="text-slate-500">
            共 <span className="font-medium text-slate-700">{total}</span> 份报告
          </span>
        </div>

        {/* 报告列表 */}
        {listLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-white rounded-card border border-slate-200 shadow-card p-4 md:p-5 space-y-3 md:space-y-4">
                <Skeleton variant="text" width="60%" height="20px" />
                <Skeleton variant="text" width="100%" height="16px" />
                <Skeleton variant="text" width="100%" height="16px" />
                <div className="flex gap-2">
                  <Skeleton variant="rectangular" width="33%" height="48px" className="rounded-lg" />
                  <Skeleton variant="rectangular" width="33%" height="48px" className="rounded-lg" />
                  <Skeleton variant="rectangular" width="34%" height="48px" className="rounded-lg" />
                </div>
              </div>
            ))}
          </div>
        ) : reportList.length === 0 ? (
          <Card>
            <EmptyState
              type="no-results"
              title="暂无报告"
              description="还没有生成任何分析报告，上传财务报表开始生成吧"
            />
          </Card>
        ) : isRisk ? (
          // 风险分析报告
          viewMode === 'grid' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {riskReportList.map((report) => (
                <div key={report.report_id} className="relative group">
                  <ReportCard
                  report={{
                    report_id: report.report_id,
                    report_title: report.report_title,
                    report_type: 'detailed',
                    report_type_name: report.report_type_name,
                    version: 1,
                    report_status: report.report_status,
                    llm_polished: false,
                    chapter_count: report.category_count,
                    metric_count: report.total_risk_count,
                    conflict_count: report.high_risk_count,
                    total_chapters: report.category_count,
                    total_citations: 0,
                    summary: report.summary,
                    file_size: 0,
                    generated_at: report.generated_at,
                    preview_url: '',
                    download_url: '',
                  }}
                  onClickPath={`/reports/${report.report_id}/risk`}
                  accent="risk"
                />
                  <button
                    onClick={(e) => handleOpenDelete(e, report.report_id, report.report_title, 'risk')}
                    className="absolute top-2 right-2 p-1.5 rounded-lg bg-white/90 text-slate-400 hover:text-red-500 hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all shadow-sm z-10"
                    title="删除报告"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            renderRiskListMode()
          )
        ) : (
          // 财务分析报告
          viewMode === 'grid' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {financialList.map((report) => (
                <div key={report.report_id ?? (report as any).id} className="relative group">
                  <ReportCard
                  report={report}
                  onClickPath={`/reports/${report.report_id ?? (report as any).id}`}
                />
                  <button
                    onClick={(e) => handleOpenDelete(e, report.report_id ?? (report as any).id, report.report_title, 'financial')}
                    className="absolute top-2 right-2 p-1.5 rounded-lg bg-white/90 text-slate-400 hover:text-red-500 hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all shadow-sm z-10"
                    title="删除报告"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-2">
              {financialList.map((report) => (
                <div key={report.report_id} className="relative group">
                  <Card
                  hover
                  className="p-3 md:p-4 cursor-pointer"
                  onClick={() => handleCardClick(report.report_id)}
                >
                  <div className="flex items-center gap-3 md:gap-4">
                    <div className="w-8 h-8 md:w-10 md:h-10 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
                      <FileText className="w-4 h-4 md:w-5 md:h-5 text-primary-500" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="font-medium text-slate-900 truncate text-sm md:text-base">
                          {report.report_title}
                        </h3>
                        <span className="text-xs text-slate-400 hidden sm:inline">
                          {report.report_type_name}
                        </span>
                        {renderValidityBadge(report.validity_status, report.is_current, report.read_only)}
                      </div>
                      <p className="text-xs md:text-sm text-slate-500 truncate mt-0.5">
                        {(report as any).company_name ? `${(report as any).company_name} · ` : ''}
                        {(report as any).report_period ? `${(report as any).report_period} · ` : ''}
                        {(report as any).source_filename || report.summary || ''}
                      </p>
                      {report.invalid_reason && (
                        <p className="text-xs text-amber-600 truncate mt-0.5" title={report.invalid_reason}>
                          失效原因：{report.invalid_reason}
                        </p>
                      )}
                    </div>
                    <div className="hidden md:flex items-center gap-6 flex-shrink-0">
                      <div className="text-center">
                        <p className="text-sm font-semibold text-slate-700">{report.chapter_count}</p>
                        <p className="text-xs text-slate-400">章节</p>
                      </div>
                      <div className="text-center">
                        <p className="text-sm font-semibold text-slate-700">
                          {formatCountValue(report.metric_count, report.counts_source)}
                        </p>
                        <p className="text-xs text-slate-400">指标</p>
                      </div>
                      <div className="text-center">
                        <p className="text-sm font-semibold text-slate-700">
                          {formatCountValue(report.conflict_count, report.counts_source)}
                        </p>
                        <p className="text-xs text-slate-400">冲突</p>
                      </div>
                      <div className="text-right w-24">
                        <p className="text-sm text-slate-600">
                          {formatDate(report.generated_at)}
                        </p>
                      </div>
                    </div>
                    <div className="md:hidden text-right flex-shrink-0">
                      <p className="text-xs text-slate-500">
                        {formatDate(report.generated_at)}
                      </p>
                    </div>
                  </div>
                </Card>
                  <button
                    onClick={(e) => handleOpenDelete(e, report.report_id, report.report_title, 'financial')}
                    className="absolute top-2 right-2 p-1.5 rounded-lg bg-white/90 text-slate-400 hover:text-red-500 hover:bg-red-50 opacity-0 group-hover:opacity-100 transition-all shadow-sm"
                    title="删除报告"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )
        )}
          </>
        )}
        </div>
      </div>

      {/* 删除确认弹窗 */}
      {deleteModalOpen && deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          {/* 遮罩层 */}
          <div
            className="absolute inset-0 bg-black/40 backdrop-blur-sm"
            onClick={handleCloseDeleteModal}
          />
          {/* 弹窗内容 */}
          <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 p-6" style={{ animation: 'modalSlideIn 0.2s ease-out' }}>
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center flex-shrink-0">
                <Trash2 className="w-5 h-5 text-red-500" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-slate-900">确认删除报告</h3>
                <p className="text-sm text-slate-500 mt-0.5">此操作不可撤销，请谨慎操作</p>
              </div>
            </div>

            <div className="bg-slate-50 rounded-xl p-4 mb-4">
              <p className="text-sm text-slate-700">
                请输入 <span className="font-semibold text-red-600">{expectedConfirmText}</span> 以确认删除
              </p>
              <input
                type="text"
                value={confirmText}
                onChange={(e) => setConfirmText(e.target.value)}
                placeholder={expectedConfirmText}
                disabled={deleting}
                className="mt-3 w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500 disabled:opacity-50 disabled:cursor-not-allowed"
                autoFocus
              />
            </div>

            <div className="flex gap-3 justify-end">
              <Button
                variant="secondary"
                size="md"
                onClick={handleCloseDeleteModal}
                disabled={deleting}
              >
                取消
              </Button>
              <Button
                variant="danger"
                size="md"
                onClick={handleConfirmDelete}
                disabled={!canDelete || deleting}
                loading={deleting}
              >
                确认删除
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default ReportListView;
