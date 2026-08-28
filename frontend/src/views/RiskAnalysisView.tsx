import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Search,
  FileText,
  Building2,
  Calendar,
  ChevronRight,
  TrendingUp,
  AlertCircle,
  Shield,
} from 'lucide-react';
import Header from '@/components/layout/Header';
import Card from '@/components/common/Card';
import Badge from '@/components/common/Badge';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import type { RiskReportItem, RiskLevel } from '@/types';
import clsx from 'clsx';

function RiskAnalysisView() {
  const navigate = useNavigate();
  const { riskReportList, listLoading, listTotal, fetchRiskReportList } = useRiskReportStore();
  const [searchKeyword, setSearchKeyword] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    fetchRiskReportList();
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchRiskReportList({
      keyword: searchKeyword || undefined,
      status: statusFilter === 'all' ? undefined : statusFilter,
    });
  };

  const getLevelConfig = (level: RiskLevel) => {
    switch (level) {
      case 'high':
        return { label: '高风险', color: 'text-red-600', bg: 'bg-red-50', border: 'border-red-200', icon: AlertTriangle };
      case 'medium':
        return { label: '中风险', color: 'text-orange-600', bg: 'bg-orange-50', border: 'border-orange-200', icon: AlertCircle };
      case 'warning':
        return { label: '低风险', color: 'text-amber-600', bg: 'bg-amber-50', border: 'border-amber-200', icon: Shield };
      case 'normal':
        return { label: '正常', color: 'text-emerald-600', bg: 'bg-emerald-50', border: 'border-emerald-200', icon: Shield };
      default:
        return { label: '未知', color: 'text-slate-600', bg: 'bg-slate-50', border: 'border-slate-200', icon: Shield };
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <Badge variant="success">已完成</Badge>;
      case 'processing':
        return <Badge variant="primary">分析中</Badge>;
      case 'pending':
        return <Badge variant="secondary">待分析</Badge>;
      case 'failed':
        return <Badge variant="danger">失败</Badge>;
      default:
        return <Badge variant="secondary">{status}</Badge>;
    }
  };

  // 统计数据
  const stats = {
    total: listTotal,
    highRisk: riskReportList.filter(r => r.overall_level === 'high').length,
    mediumRisk: riskReportList.filter(r => r.overall_level === 'medium').length,
    normal: riskReportList.filter(r => r.overall_level === 'normal').length,
  };

  return (
    <div className="h-full flex flex-col">
      <Header title="风险分析" subtitle="企业财务风险智能分析与预警" />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="p-4 md:p-6 space-y-6">
          {/* 统计卡片 */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-primary-50 text-primary-600 flex items-center justify-center">
                  <FileText className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.total}</p>
                  <p className="text-xs text-slate-500">报告总数</p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-red-50 text-red-600 flex items-center justify-center">
                  <AlertTriangle className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.highRisk}</p>
                  <p className="text-xs text-slate-500">高风险</p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-orange-50 text-orange-600 flex items-center justify-center">
                  <AlertCircle className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.mediumRisk}</p>
                  <p className="text-xs text-slate-500">中风险</p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                  <Shield className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{stats.normal}</p>
                  <p className="text-xs text-slate-500">风险正常</p>
                </div>
              </div>
            </Card>
          </div>

          {/* 搜索和筛选 */}
          <Card>
            <Card.Body>
              <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
                <div className="flex-1 relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <input
                    type="text"
                    value={searchKeyword}
                    onChange={(e) => setSearchKeyword(e.target.value)}
                    placeholder="搜索企业名称、报告标题..."
                    className="w-full pl-10 pr-4 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                  />
                </div>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="px-4 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors bg-white"
                >
                  <option value="all">全部状态</option>
                  <option value="completed">已完成</option>
                  <option value="processing">分析中</option>
                  <option value="pending">待分析</option>
                  <option value="failed">失败</option>
                </select>
                <button
                  type="submit"
                  className="px-5 py-2.5 bg-primary-500 text-white text-sm font-medium rounded-lg hover:bg-primary-600 transition-colors"
                >
                  搜索
                </button>
              </form>
            </Card.Body>
          </Card>

          {/* 报告列表 */}
          {listLoading ? (
            <div className="text-center py-12 text-slate-500">
              <div className="animate-spin w-8 h-8 border-2 border-primary-500 border-t-transparent rounded-full mx-auto mb-3" />
              <p className="text-sm">加载中...</p>
            </div>
          ) : riskReportList.length === 0 ? (
            <Card>
              <Card.Body>
                <div className="text-center py-12">
                  <div className="w-16 h-16 rounded-full bg-slate-100 flex items-center justify-center mx-auto mb-4">
                    <FileText className="w-8 h-8 text-slate-400" />
                  </div>
                  <h3 className="text-base font-medium text-slate-700 mb-1">暂无风险分析报告</h3>
                  <p className="text-sm text-slate-500 mb-4">上传财务报表后系统将自动生成风险分析报告</p>
                  <button
                    onClick={() => navigate('/home')}
                    className="px-4 py-2 bg-primary-500 text-white text-sm font-medium rounded-lg hover:bg-primary-600 transition-colors"
                  >
                    去上传报表
                  </button>
                </div>
              </Card.Body>
            </Card>
          ) : (
            <div className="space-y-3">
              {riskReportList.map((report: RiskReportItem) => {
                const levelConfig = getLevelConfig(report.overall_level);
                const LevelIcon = levelConfig.icon;
                return (
                  <Card
                    key={report.report_id}
                    className="cursor-pointer hover:shadow-md transition-shadow"
                    onClick={() => navigate(`/reports/${report.report_id}/risk`)}
                  >
                    <Card.Body>
                      <div className="flex items-start gap-4">
                        <div className={clsx(
                          'w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0',
                          levelConfig.bg,
                          levelConfig.color
                        )}>
                          <LevelIcon className="w-6 h-6" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-start justify-between gap-4">
                            <div className="min-w-0">
                              <h3 className="text-base font-semibold text-slate-900 truncate">
                                {report.report_title}
                              </h3>
                              <div className="flex items-center gap-4 mt-1 text-sm text-slate-500">
                                <span className="flex items-center gap-1">
                                  <Building2 className="w-3.5 h-3.5" />
                                  {report.enterprise_name}
                                </span>
                                <span className="flex items-center gap-1">
                                  <Calendar className="w-3.5 h-3.5" />
                                  {report.report_period}
                                </span>
                              </div>
                            </div>
                            <div className="flex items-center gap-2 flex-shrink-0">
                              {getStatusBadge(report.report_status)}
                              <Badge variant={report.overall_level === 'high' ? 'danger' : report.overall_level === 'medium' ? 'warning' : 'success'}>
                                {levelConfig.label}
                              </Badge>
                            </div>
                          </div>
                          <div className="flex items-center gap-6 mt-3">
                            <div className="flex items-center gap-1.5 text-sm">
                              <span className="text-slate-500">风险总数</span>
                              <span className="font-semibold text-slate-700">{report.total_risk_count}</span>
                            </div>
                            <div className="flex items-center gap-1.5 text-sm">
                              <span className="text-slate-500">高风险</span>
                              <span className="font-semibold text-red-600">{report.high_risk_count}</span>
                            </div>
                            <div className="flex items-center gap-1.5 text-sm">
                              <span className="text-slate-500">风险分类</span>
                              <span className="font-semibold text-slate-700">{report.category_count} 类</span>
                            </div>
                          </div>
                          {report.summary && (
                            <p className="text-sm text-slate-500 mt-2 line-clamp-2">
                              {report.summary}
                            </p>
                          )}
                        </div>
                        <ChevronRight className="w-5 h-5 text-slate-400 flex-shrink-0 mt-2" />
                      </div>
                    </Card.Body>
                  </Card>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default RiskAnalysisView;
