import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { AlertTriangle, Shield, Filter, RefreshCw, CheckCircle, XCircle, AlertCircle, Zap } from 'lucide-react';
import Header from '@/components/layout/Header';
import ConflictCard from '@/components/conflict/ConflictCard';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import Badge from '@/components/common/Badge';
import SearchInput from '@/components/common/SearchInput';
import Modal from '@/components/common/Modal';
import EmptyState from '@/components/common/EmptyState';
import { getConflicts } from '@/api/conflict';
import { useUploadStore } from '@/stores/useUploadStore';
import type { ConflictResult } from '@/types';

const severityTabs = [
  { key: 'all', label: '全部' },
  { key: 'high', label: '严重' },
  { key: 'medium', label: '中等' },
  { key: 'low', label: '轻微' },
];

const typeTabs = [
  { key: 'all', label: '全部类型' },
  { key: 'arithmetic', label: '算术勾稽' },
  { key: 'identity', label: '恒等式校验' },
  { key: 'cross_statement', label: '跨表勾稽' },
  { key: 'consistency', label: '一致性校验' },
];

function ConflictView() {
  const { taskId: urlTaskId } = useParams<{ taskId: string }>();
  const storeTaskId = useUploadStore((state) => state.currentTaskId);
  const taskId = urlTaskId ? parseInt(urlTaskId, 10) : storeTaskId;

  const [loading, setLoading] = useState(false);
  const [conflictData, setConflictData] = useState<ConflictResult | null>(null);
  const [severityFilter, setSeverityFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');
  const [searchKeyword, setSearchKeyword] = useState('');
  const [selectedConflict, setSelectedConflict] = useState<any>(null);
  const [detailOpen, setDetailOpen] = useState(false);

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
  }, [taskId]);

  const conflicts = conflictData?.conflicts || [];

  const filteredConflicts = conflicts.filter((c) => {
    const severityMatch = severityFilter === 'all' || c.severity === severityFilter;
    const typeMatch = typeFilter === 'all' || c.conflict_type === typeFilter;
    const keywordMatch = !searchKeyword ||
      c.metric_name.toLowerCase().includes(searchKeyword.toLowerCase()) ||
      c.conflict_type_name.toLowerCase().includes(searchKeyword.toLowerCase());
    return severityMatch && typeMatch && keywordMatch;
  });

  const handleOpenDetail = (conflict: any) => {
    setSelectedConflict(conflict);
    setDetailOpen(true);
  };

  const severityCounts = {
    high: conflicts.filter((c) => c.severity === 'high').length,
    medium: conflicts.filter((c) => c.severity === 'medium').length,
    low: conflicts.filter((c) => c.severity === 'low').length,
  };

  return (
    <div className="min-h-full">
      <Header
        title="冲突检测"
        actions={
          <Button
            variant="ghost"
            size="md"
            leftIcon={<RefreshCw className="w-4 h-4" />}
            onClick={fetchData}
          >
            重新检测
          </Button>
        }
      />

      <div className="page-container space-y-6">
        {/* 加载状态 */}
        {loading && (
          <div className="flex items-center justify-center py-20">
            <p className="text-slate-500">加载中...</p>
          </div>
        )}

        {/* 无数据空状态 */}
        {!loading && !conflictData && (
          <Card>
            <EmptyState
              type="no-data"
              title="暂无冲突数据"
              description="当前任务暂无冲突检测数据"
            />
          </Card>
        )}

        {!loading && conflictData && (
          <>
            {/* 概览卡片 */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <Card className="p-5">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm text-slate-500">检测项目</p>
                  <Zap className="w-5 h-5 text-primary-500" />
                </div>
                <p className="text-2xl font-bold text-slate-900">{conflictData?.total_checked ?? 0}</p>
                <p className="text-xs text-slate-400 mt-1">项勾稽关系</p>
              </Card>
              <Card className="p-5">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm text-slate-500">严重冲突</p>
                  <XCircle className="w-5 h-5 text-red-500" />
                </div>
                <p className="text-2xl font-bold text-red-600">{severityCounts.high}</p>
                <div className="mt-1 h-1.5 bg-red-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-red-500 rounded-full"
                    style={{ width: `${conflictData?.total_conflicts ? (severityCounts.high / conflictData.total_conflicts) * 100 : 0}%` }}
                  />
                </div>
              </Card>
              <Card className="p-5">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm text-slate-500">中等冲突</p>
                  <AlertCircle className="w-5 h-5 text-amber-500" />
                </div>
                <p className="text-2xl font-bold text-amber-600">{severityCounts.medium}</p>
                <div className="mt-1 h-1.5 bg-amber-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-amber-500 rounded-full"
                    style={{ width: `${conflictData?.total_conflicts ? (severityCounts.medium / conflictData.total_conflicts) * 100 : 0}%` }}
                  />
                </div>
              </Card>
              <Card className="p-5">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm text-slate-500">通过率</p>
                  <Shield className="w-5 h-5 text-emerald-500" />
                </div>
                <p className="text-2xl font-bold text-emerald-600">{conflictData?.pass_rate ?? 0}%</p>
                <p className="text-xs text-slate-400 mt-1">{conflictData?.passed_checks ?? 0} 项通过</p>
              </Card>
            </div>

            {/* 筛选栏 */}
            <Card className="p-4 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="overflow-x-auto -mx-1 px-1 sm:overflow-visible sm:mx-0 sm:px-0">
                  <Tabs
                    tabs={severityTabs}
                    activeKey={severityFilter}
                    onChange={setSeverityFilter}
                    variant="pills"
                    size="sm"
                  />
                </div>
                <SearchInput
                  value={searchKeyword}
                  onChange={setSearchKeyword}
                  placeholder="搜索冲突项..."
                  className="w-full sm:w-64"
                />
              </div>
              <div className="overflow-x-auto -mx-1 px-1">
                <Tabs
                  tabs={typeTabs}
                  activeKey={typeFilter}
                  onChange={setTypeFilter}
                  variant="underline"
                  size="sm"
                />
              </div>
            </Card>

            {/* 冲突列表 */}
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">
                共发现 <span className="font-medium text-slate-700">{filteredConflicts.length}</span> 处冲突
              </span>
            </div>

            {filteredConflicts.length === 0 ? (
              <Card>
                <EmptyState
                  type="no-results"
                  title="未找到冲突"
                  description="当前筛选条件下没有冲突记录"
                />
              </Card>
            ) : (
              <div className="grid md:grid-cols-2 gap-4">
                {filteredConflicts.map((conflict) => (
                  <ConflictCard
                    key={conflict.conflict_id}
                    conflict={conflict}
                    onClick={() => handleOpenDetail(conflict)}
                  />
                ))}
              </div>
            )}
          </>
        )}
      </div>

      {/* 详情弹窗 */}
      <Modal
        open={detailOpen}
        onClose={() => setDetailOpen(false)}
        title="冲突详情"
        size="lg"
      >
        {selectedConflict && (
          <div className="space-y-5">
            {/* 冲突信息 */}
            <div className="bg-red-50 rounded-xl p-4 border border-red-100">
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle className="w-5 h-5 text-red-500" />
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
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-slate-50 rounded-xl p-4">
                  <p className="text-xs text-slate-500 mb-1">报表值 (来源A)</p>
                  <p className="text-sm font-medium text-slate-700 mb-2">{selectedConflict.statement_source_a}</p>
                  <p className="text-2xl font-bold text-slate-900">{selectedConflict.value_a_display}</p>
                </div>
                <div className="bg-slate-50 rounded-xl p-4">
                  <p className="text-xs text-slate-500 mb-1">计算/勾稽值 (来源B)</p>
                  <p className="text-sm font-medium text-slate-700 mb-2">{selectedConflict.check_type_name}</p>
                  <p className="text-2xl font-bold text-slate-900">{selectedConflict.value_b_display}</p>
                </div>
              </div>
            </div>

            {/* 差异 */}
            <div className="bg-amber-50 rounded-xl p-4 border border-amber-100">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-amber-700">差异金额</span>
                <span className="text-lg font-bold text-amber-600">
                  {(selectedConflict.difference_ratio * 100).toFixed(2)}%
                </span>
              </div>
              <div className="mt-2 h-2 bg-amber-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-amber-500 rounded-full"
                  style={{ width: `${Math.min(selectedConflict.difference_ratio * 100 * 10, 100)}%` }}
                />
              </div>
            </div>

            {/* 计算过程 */}
            {selectedConflict.calc_process && (
              <div>
                <h4 className="text-sm font-semibold text-slate-700 mb-3">计算过程</h4>
                <div className="bg-slate-900 rounded-xl p-4 font-mono text-sm">
                  <p className="text-slate-300">{selectedConflict.calc_process}</p>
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
