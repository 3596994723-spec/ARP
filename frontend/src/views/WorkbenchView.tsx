import { useState, useEffect } from 'react';
import {
  LayoutDashboard,
  FileText,
  CheckCircle2,
  Loader2,
  AlertTriangle,
  TrendingUp,
  Clock,
  ArrowRight,
  RefreshCw,
  Upload,
  FileBarChart,
  Activity,
  Sparkles,
  ChevronRight,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import clsx from 'clsx';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Badge from '@/components/common/Badge';
import PieChart from '@/components/charts/PieChart';
import BarChart from '@/components/charts/BarChart';
import Header from '@/components/layout/Header';
import { getDashboardStats, DashboardStats } from '@/api/dashboard';
import { useUIStore } from '@/stores/useUIStore';

function WorkbenchView() {
  const navigate = useNavigate();
  const { showToast } = useUIStore();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState<DashboardStats | null>(null);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const data = await getDashboardStats();
      setStats(data);
    } catch (error) {
      console.error('获取工作台统计失败:', error);
      showToast('获取统计数据失败', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const statsCards = stats?.stats_cards;
  const riskDistribution = stats?.risk_distribution;
  const trendData = stats?.trend_data;
  const recentTasks = stats?.recent_tasks;

  const totalTasks = statsCards?.total_tasks || 0;
  const completedTasks = statsCards?.completed_tasks || 0;
  const processingTasks = statsCards?.processing_tasks || 0;
  const totalReports = statsCards?.total_reports || 0;

  const getTaskStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <Badge variant="success">已完成</Badge>;
      case 'processing':
      case 'parsing':
      case 'analyzing':
        return <Badge variant="warning">处理中</Badge>;
      case 'failed':
        return <Badge variant="danger">失败</Badge>;
      default:
        return <Badge variant="default">{status}</Badge>;
    }
  };

  // 统计卡片数据
  const statCardData = [
    {
      key: 'total',
      label: '总任务数',
      value: totalTasks,
      icon: FileText,
      gradient: 'from-primary-500 to-accent-500',
      bgLight: 'bg-primary-50',
      textColor: 'text-primary-600',
      progressColor: 'bg-primary-500',
      progressBg: 'bg-primary-100',
      progress: totalTasks > 0 ? 100 : 0,
      subtitle: '全部分析任务',
      decorative: true,
    },
    {
      key: 'completed',
      label: '已完成',
      value: completedTasks,
      icon: CheckCircle2,
      gradient: 'from-emerald-500 to-teal-500',
      bgLight: 'bg-emerald-50',
      textColor: 'text-emerald-600',
      progressColor: 'bg-emerald-500',
      progressBg: 'bg-emerald-100',
      progress: totalTasks > 0 ? (completedTasks / totalTasks) * 100 : 0,
      subtitle: '完成率',
      progressText: totalTasks > 0 ? `${Math.round((completedTasks / totalTasks) * 100)}%` : '0%',
    },
    {
      key: 'processing',
      label: '处理中',
      value: processingTasks,
      icon: Loader2,
      gradient: 'from-amber-500 to-orange-500',
      bgLight: 'bg-amber-50',
      textColor: 'text-amber-600',
      progressColor: 'bg-amber-500',
      progressBg: 'bg-amber-100',
      progress: totalTasks > 0 ? (processingTasks / totalTasks) * 100 : 0,
      subtitle: '进行中占比',
      progressText: totalTasks > 0 ? `${Math.round((processingTasks / totalTasks) * 100)}%` : '0%',
    },
    {
      key: 'reports',
      label: '生成报告',
      value: totalReports,
      icon: FileBarChart,
      gradient: 'from-violet-500 to-purple-500',
      bgLight: 'bg-violet-50',
      textColor: 'text-violet-600',
      progressColor: 'bg-violet-500',
      progressBg: 'bg-violet-100',
      progress: totalTasks > 0 ? (totalReports / totalTasks) * 100 : 0,
      subtitle: '报告转化率',
      progressText: totalTasks > 0 ? `${Math.round((totalReports / totalTasks) * 100)}%` : '0%',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <Header
        title="工作台"
        subtitle="欢迎回来，快速查看审计报告处理情况"
        actions={
          <>
            <Button
              variant="ghost"
              size="sm"
              leftIcon={<RefreshCw className={clsx('w-4 h-4', loading && 'animate-spin')} />}
              onClick={fetchStats}
              disabled={loading}
              className="hidden sm:inline-flex"
            >
              刷新
            </Button>
            <Button
              variant="primary"
              size="sm"
              leftIcon={<Upload className="w-4 h-4" />}
              onClick={() => navigate('/home')}
            >
              上传报表
            </Button>
          </>
        }
      />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="page-container space-y-4 sm:space-y-6">
        {loading ? (
          <div className="flex items-center justify-center py-16 sm:py-20">
            <div className="text-center">
              <div className="w-10 h-10 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin mx-auto mb-4"></div>
              <p className="text-slate-500">正在加载工作台数据...</p>
            </div>
          </div>
        ) : (
          <>
            {/* 欢迎横幅 */}
            <Card className="p-4 sm:p-5 bg-gradient-to-r from-primary-50/80 via-accent-50/50 to-slate-50 border-primary-100 overflow-hidden relative">
              <div className="absolute top-0 right-0 w-32 h-32 bg-gradient-to-br from-primary-100/50 to-accent-100/50 rounded-full -mr-16 -mt-16 blur-2xl" />
              <div className="relative flex items-center gap-3 sm:gap-4">
                <div className="w-11 h-11 sm:w-12 sm:h-12 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0 shadow-lg shadow-primary-500/25">
                  <LayoutDashboard className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-2 mb-0.5">
                    <Sparkles className="w-4 h-4 text-primary-500" />
                    <h2 className="text-base sm:text-lg font-semibold text-slate-900">工作台概览</h2>
                  </div>
                  <p className="text-xs sm:text-sm text-slate-500">
                    共 {totalTasks} 个任务 · {completedTasks} 个已完成 · {totalReports} 份报告
                  </p>
                </div>
              </div>
            </Card>

            {/* 统计卡片 */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
              {statCardData.map((card) => (
                <Card key={card.key} className="p-4 sm:p-5 relative overflow-hidden group hover:shadow-card-hover transition-all duration-300">
                  {/* 装饰性渐变背景 */}
                  <div className={clsx(
                    'absolute top-0 right-0 w-16 h-16 sm:w-20 sm:h-20 rounded-bl-full opacity-50 -mr-3 -mt-3 sm:-mr-4 sm:-mt-4 transition-opacity duration-300 group-hover:opacity-70',
                    card.bgLight
                  )} />
                  
                  <div className="relative">
                    {/* 图标 + 标签 */}
                    <div className="flex items-center justify-between mb-2 sm:mb-3">
                      <div className="flex items-center gap-2">
                        <div className={clsx(
                          'w-8 h-8 sm:w-9 sm:h-9 rounded-lg bg-gradient-to-br flex items-center justify-center shadow-md',
                          card.gradient
                        )}>
                          <card.icon className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
                        </div>
                        <p className="text-xs sm:text-sm text-slate-500 font-medium">{card.label}</p>
                      </div>
                    </div>

                    {/* 数值 */}
                    <p className={clsx('text-2xl sm:text-3xl font-bold', card.textColor)}>
                      {card.value}
                    </p>

                    {/* 进度条 + 说明 */}
                    <div className="mt-2 sm:mt-3">
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-xs text-slate-400">{card.subtitle}</span>
                        {card.progressText && (
                          <span className={clsx('text-xs font-semibold', card.textColor)}>
                            {card.progressText}
                          </span>
                        )}
                      </div>
                      <div className={clsx('h-1.5 sm:h-2 rounded-full overflow-hidden', card.progressBg)}>
                        <div
                          className={clsx('h-full rounded-full transition-all duration-700 ease-out', card.progressColor)}
                          style={{ width: `${Math.min(card.progress, 100)}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </Card>
              ))}
            </div>

            {/* 图表区域 */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">
              {/* 风险分布饼图 */}
              <Card className="p-4 sm:p-5 lg:col-span-1">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-lg bg-amber-50 flex items-center justify-center">
                      <AlertTriangle className="w-4 h-4 text-amber-500" />
                    </div>
                    <h3 className="font-semibold text-slate-800 text-sm sm:text-base">风险分布</h3>
                  </div>
                </div>

                {riskDistribution && riskDistribution.items && riskDistribution.items.length > 0 ? (
                  <div>
                    <PieChart
                      data={riskDistribution.items}
                      height={180}
                      showLegend={false}
                    />
                    <div className="grid grid-cols-3 gap-2 sm:gap-3 mt-2">
                      <div className="text-center p-2 sm:p-3 bg-emerald-50/50 rounded-lg">
                        <p className="text-xs text-slate-500 mb-1">健康</p>
                        <p className="text-lg sm:text-xl font-bold text-emerald-600">
                          {riskDistribution.healthy ?? 0}
                        </p>
                      </div>
                      <div className="text-center p-2 sm:p-3 bg-amber-50/50 rounded-lg">
                        <p className="text-xs text-slate-500 mb-1">警告</p>
                        <p className="text-lg sm:text-xl font-bold text-amber-600">
                          {riskDistribution.warning ?? 0}
                        </p>
                      </div>
                      <div className="text-center p-2 sm:p-3 bg-red-50/50 rounded-lg">
                        <p className="text-xs text-slate-500 mb-1">异常</p>
                        <p className="text-lg sm:text-xl font-bold text-red-600">
                          {riskDistribution.critical ?? 0}
                        </p>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center py-10 sm:py-12 text-slate-400">
                    <div className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-slate-100 flex items-center justify-center mb-3">
                      <Activity className="w-7 h-7 sm:w-8 sm:h-8 text-slate-300" />
                    </div>
                    <p className="text-sm font-medium text-slate-500">暂无风险数据</p>
                    <p className="text-xs text-slate-400 mt-1">上传报表后将自动分析风险分布</p>
                  </div>
                )}
              </Card>

              {/* 近7天任务趋势柱状图 */}
              <Card className="p-4 sm:p-5 lg:col-span-2">
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-lg bg-primary-50 flex items-center justify-center">
                      <TrendingUp className="w-4 h-4 text-primary-500" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-slate-800 text-sm sm:text-base">近7天任务趋势</h3>
                      <p className="text-xs text-slate-400 hidden sm:block">每日新建任务数量统计</p>
                    </div>
                  </div>
                </div>

                {trendData && trendData.length > 0 ? (
                  <div className="h-56 sm:h-64">
                    <BarChart
                      data={trendData.map((item) => ({
                        name: item.date,
                        value: item.tasks_created,
                        color: '#0ea5e9',
                      }))}
                      height={220}
                      layout="horizontal"
                      unit="个"
                    />
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center h-56 sm:h-64 text-slate-400">
                    <div className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-slate-100 flex items-center justify-center mb-3">
                      <TrendingUp className="w-7 h-7 sm:w-8 sm:h-8 text-slate-300" />
                    </div>
                    <p className="text-sm font-medium text-slate-500">暂无趋势数据</p>
                    <p className="text-xs text-slate-400 mt-1">持续使用后将展示7天趋势变化</p>
                  </div>
                )}
              </Card>
            </div>

            {/* 最近任务列表 */}
            <Card className="overflow-hidden">
              <div className="px-4 sm:px-5 py-4 border-b border-slate-100 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 rounded-lg bg-slate-50 flex items-center justify-center">
                    <Clock className="w-4 h-4 text-slate-500" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-800 text-sm sm:text-base">最近任务</h3>
                    <p className="text-xs text-slate-400 hidden sm:block">最新上传的分析任务状态</p>
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => navigate('/home')}
                  rightIcon={<ArrowRight className="w-4 h-4" />}
                  className="text-xs sm:text-sm"
                >
                  查看全部
                </Button>
              </div>

              {recentTasks && recentTasks.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="text-left text-xs text-slate-500 bg-slate-50/50">
                        <th className="px-4 sm:px-5 py-3 font-medium">任务名称</th>
                        <th className="px-4 sm:px-5 py-3 font-medium">状态</th>
                        <th className="px-4 sm:px-5 py-3 font-medium hidden sm:table-cell">报告</th>
                        <th className="px-4 sm:px-5 py-3 font-medium hidden md:table-cell">冲突数</th>
                        <th className="px-4 sm:px-5 py-3 font-medium hidden lg:table-cell">创建时间</th>
                        <th className="px-4 sm:px-5 py-3 font-medium text-right">操作</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {recentTasks.map((task, index) => (
                        <tr
                          key={task.id}
                          className="hover:bg-slate-50/80 transition-colors"
                        >
                          <td className="px-4 sm:px-5 py-3.5">
                            <div className="flex items-center gap-3">
                              <div className={clsx(
                                'w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0',
                                index === 0 ? 'bg-primary-50' : 'bg-slate-50'
                              )}>
                                <FileText className={clsx(
                                  'w-4 h-4',
                                  index === 0 ? 'text-primary-500' : 'text-slate-400'
                                )} />
                              </div>
                              <div className="min-w-0">
                                <p className="text-sm font-medium text-slate-800 truncate max-w-[200px] sm:max-w-none">
                                  {task.task_name}
                                </p>
                                <p className="text-xs text-slate-400 lg:hidden">
                                  {new Date(task.created_at).toLocaleDateString('zh-CN')}
                                </p>
                              </div>
                            </div>
                          </td>
                          <td className="px-4 sm:px-5 py-3.5">
                            {getTaskStatusBadge(task.status)}
                          </td>
                          <td className="px-4 sm:px-5 py-3.5 hidden sm:table-cell">
                            {task.report_generated ? (
                              <Badge variant="success">已生成</Badge>
                            ) : (
                              <Badge variant="default">未生成</Badge>
                            )}
                          </td>
                          <td className="px-4 sm:px-5 py-3.5 hidden md:table-cell">
                            <span
                              className={clsx(
                                'text-sm font-semibold',
                                task.conflict_count > 0
                                  ? 'text-red-600'
                                  : 'text-slate-400'
                              )}
                            >
                              {task.conflict_count}
                              {task.conflict_count > 0 && (
                                <span className="text-xs font-normal ml-1">处冲突</span>
                              )}
                            </span>
                          </td>
                          <td className="px-4 sm:px-5 py-3.5 text-sm text-slate-500 hidden lg:table-cell">
                            {new Date(task.created_at).toLocaleDateString('zh-CN')}
                          </td>
                          <td className="px-4 sm:px-5 py-3.5 text-right">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => navigate(`/dashboard/${task.id}`)}
                              className="text-primary-600 hover:text-primary-700 hover:bg-primary-50"
                            >
                              查看
                              <ChevronRight className="w-3.5 h-3.5 ml-0.5" />
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="text-center py-12 sm:py-16">
                  <div className="w-14 h-14 sm:w-16 sm:h-16 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                    <FileText className="w-7 h-7 sm:w-8 sm:h-8 text-slate-300" />
                  </div>
                  <h3 className="text-base sm:text-lg font-medium text-slate-700 mb-2">暂无任务</h3>
                  <p className="text-sm text-slate-500 mb-4">上传财务报表后系统将自动开始分析</p>
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => navigate('/home')}
                    leftIcon={<Upload className="w-4 h-4" />}
                    className="bg-gradient-to-r from-primary-500 to-accent-500 hover:shadow-lg hover:shadow-primary-500/25"
                  >
                    上传报表
                  </Button>
                </div>
              )}
            </Card>
          </>
        )}
        </div>
      </div>
    </div>
  );
}

export default WorkbenchView;
