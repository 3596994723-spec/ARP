import { useState, useEffect } from 'react';
import { FileText, Plus, Filter, Grid3X3, List, Search } from 'lucide-react';
import Header from '@/components/layout/Header';
import ReportCard from '@/components/report/ReportCard';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import SearchInput from '@/components/common/SearchInput';
import { useReportStore } from '@/stores/useReportStore';
import EmptyState from '@/components/common/EmptyState';
import Skeleton from '@/components/common/Skeleton';

const statusTabs = [
  { key: 'all', label: '全部' },
  { key: 'generated', label: '已生成' },
  { key: 'generating', label: '生成中' },
  { key: 'draft', label: '草稿' },
];

function ReportListView() {
  const {
    reportList,
    listLoading,
    total,
    searchKeyword,
    statusFilter,
    fetchReportList,
    setSearchKeyword,
    setStatusFilter,
  } = useReportStore();

  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');

  useEffect(() => {
    fetchReportList({ keyword: searchKeyword, status: statusFilter });
  }, [searchKeyword, statusFilter, fetchReportList]);

  const handleSearch = (value: string) => {
    setSearchKeyword(value);
  };

  const handleStatusChange = (key: string) => {
    setStatusFilter(key);
  };

  return (
    <div className="min-h-full">
      <Header
        title="报告列表"
        actions={
          <Button
            variant="primary"
            size="md"
            leftIcon={<Plus className="w-4 h-4" />}
          >
            新建报告
          </Button>
        }
      />

      <div className="page-container space-y-4 md:space-y-6">
        {/* 筛选栏 */}
        <Card className="p-3 md:p-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 md:gap-4">
            <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0">
              <Tabs
                tabs={statusTabs}
                activeKey={statusFilter}
                onChange={handleStatusChange}
                variant="pills"
                size="sm"
              />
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
                  className={`p-1.5 rounded ${viewMode === 'grid' ? 'bg-white text-primary-600 shadow-sm' : 'text-slate-400 hover:text-slate-600'}`}
                >
                  <Grid3X3 className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setViewMode('list')}
                  className={`p-1.5 rounded ${viewMode === 'list' ? 'bg-white text-primary-600 shadow-sm' : 'text-slate-400 hover:text-slate-600'}`}
                >
                  <List className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </Card>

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
        ) : viewMode === 'grid' ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {reportList.map((report) => (
              <ReportCard key={report.report_id} report={report} />
            ))}
          </div>
        ) : (
          <div className="space-y-2">
            {reportList.map((report) => (
              <Card key={report.report_id} hover className="p-3 md:p-4">
                <div className="flex items-center gap-3 md:gap-4">
                  <div className="w-8 h-8 md:w-10 md:h-10 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
                    <FileText className="w-4 h-4 md:w-5 md:h-5 text-primary-500" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="font-medium text-slate-900 truncate text-sm md:text-base">{report.report_title}</h3>
                      <span className="text-xs text-slate-400 hidden sm:inline">{report.report_type_name}</span>
                    </div>
                    <p className="text-xs md:text-sm text-slate-500 truncate mt-0.5">{report.summary}</p>
                  </div>
                  <div className="hidden md:flex items-center gap-6 flex-shrink-0">
                    <div className="text-center">
                      <p className="text-sm font-semibold text-slate-700">{report.chapter_count}</p>
                      <p className="text-xs text-slate-400">章节</p>
                    </div>
                    <div className="text-center">
                      <p className="text-sm font-semibold text-slate-700">{report.metric_count}</p>
                      <p className="text-xs text-slate-400">指标</p>
                    </div>
                    <div className="text-center">
                      <p className="text-sm font-semibold text-slate-700">{report.conflict_count}</p>
                      <p className="text-xs text-slate-400">冲突</p>
                    </div>
                    <div className="text-right w-24">
                      <p className="text-sm text-slate-600">
                        {new Date(report.generated_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  <div className="md:hidden text-right flex-shrink-0">
                    <p className="text-xs text-slate-500">
                      {new Date(report.generated_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default ReportListView;
