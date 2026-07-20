import { useNavigate } from 'react-router-dom';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import EnterpriseInfoCard from '@/components/riskReport/EnterpriseInfoCard';
import RiskSummaryCard from '@/components/riskReport/RiskSummaryCard';
import Header from '@/components/layout/Header';
import Button from '@/components/common/Button';
import Card from '@/components/common/Card';
import {
  RefreshCw,
  FileText,
  ChevronRight,
  AlertTriangle,
  FileCheck,
  BarChart3,
  TrendingUp,
  Sparkles,
} from 'lucide-react';
import clsx from 'clsx';

function RiskAnalysisReportView() {
  const navigate = useNavigate();
  const { overview, overviewLoading, refreshReport } = useRiskReportStore();

  if (!overview) return null;

  const moduleCards = [
    {
      no: '01',
      title: '企业基本信息',
      desc: '企业名称、行业、报告期间等基础信息',
      icon: FileText,
      color: 'from-blue-500 to-cyan-500',
    },
    {
      no: '02',
      title: '风险评估总览',
      desc: '整体风险等级及各类风险汇总统计',
      icon: AlertTriangle,
      color: 'from-orange-500 to-red-500',
    },
    {
      no: '03',
      title: '财务指标风险',
      desc: '盈利能力、偿债能力、营运能力、成长能力分析',
      icon: BarChart3,
      color: 'from-violet-500 to-purple-500',
    },
    {
      no: '04',
      title: '勾稽校验风险',
      desc: '报表内部及跨表勾稽关系校验结果',
      icon: FileCheck,
      color: 'from-emerald-500 to-teal-500',
    },
    {
      no: '05',
      title: '数据质量风险',
      desc: '数据完整性、一致性、异常波动检测',
      icon: Sparkles,
      color: 'from-amber-500 to-orange-500',
    },
    {
      no: '06',
      title: '综合风险评估',
      desc: '财务健康度综合评分与改进建议',
      icon: TrendingUp,
      color: 'from-pink-500 to-rose-500',
    },
  ];

  const handleViewDetail = () => {
    navigate(`/risk-report/${overview.report_id}/detail`);
  };

  return (
    <div className="min-h-full">
      <Header
        title="风险分析报告"
        subtitle="基于财务报表数据的多维度风险识别与评估"
        actions={
          <>
            <Button
              variant="ghost"
              size="md"
              leftIcon={<RefreshCw className={clsx('w-4 h-4', overviewLoading && 'animate-spin')} />}
              onClick={() => refreshReport()}
              disabled={overviewLoading}
            >
              重新生成
            </Button>
            <Button
              variant="primary"
              size="md"
              rightIcon={<ChevronRight className="w-4 h-4" />}
              onClick={handleViewDetail}
            >
              查看详细分析
            </Button>
          </>
        }
      />

      <div className="page-container space-y-6 md:space-y-8">
        {/* 报告信息条 */}
        <div className="bg-gradient-to-r from-primary-50 to-accent-50 rounded-xl px-5 py-3 md:px-6 md:py-4 border border-primary-100">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 sm:gap-4">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
              <span className="text-slate-600">
                报告名称：<span className="font-medium text-slate-800">{overview.report_title}</span>
              </span>
              <span className="hidden sm:inline text-slate-400">|</span>
              <span className="text-slate-600">
                生成时间：<span className="font-medium text-slate-800">{overview.generated_at}</span>
              </span>
            </div>
            <div className="text-sm text-slate-600">
              检测项：<span className="font-semibold text-primary-600">{overview.total_risk_count}</span> 项
            </div>
          </div>
        </div>

        {/* 模块卡片网格 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {moduleCards.map((card) => {
            const Icon = card.icon;
            return (
              <Card
                key={card.no}
                hover
                className="p-5 md:p-6"
                onClick={handleViewDetail}
              >
                <div className="flex items-start justify-between mb-4">
                  <div
                    className={clsx(
                      'text-4xl font-bold bg-gradient-to-r bg-clip-text text-transparent',
                      card.color
                    )}
                  >
                    {card.no}
                  </div>
                  <div
                    className={clsx(
                      'w-10 h-10 rounded-lg bg-gradient-to-br flex items-center justify-center shadow-sm',
                      card.color
                    )}
                  >
                    <Icon className="w-5 h-5 text-white" />
                  </div>
                </div>
                <h3 className="text-base font-semibold text-slate-800 group-hover:text-primary-600 transition-colors">
                  {card.title}
                </h3>
                <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">{card.desc}</p>
                <div className="mt-4 flex items-center text-sm text-primary-600 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                  查看详情
                  <ChevronRight className="w-4 h-4 ml-1" />
                </div>
              </Card>
            );
          })}
        </div>

        {/* 企业基本信息 + 风险汇总 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1">
            <EnterpriseInfoCard info={overview.enterprise_info} variant="compact" />
          </div>
          <div className="lg:col-span-2">
            <RiskSummaryCard
              items={overview.risk_summary}
              totalRiskCount={overview.total_risk_count}
              overallLevel={overview.overall_level}
              onClick={() => handleViewDetail()}
            />
          </div>
        </div>

        {/* 总体分析 */}
        <Card className="overflow-hidden">
          <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-5 md:px-6 py-3 md:py-4 border-b border-emerald-100">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-600" />
              <span className="text-sm font-semibold text-emerald-700">总体分析结论</span>
            </div>
          </div>
          <div className="p-5 md:p-6">
            <p className="text-sm text-slate-600 leading-relaxed">{overview.overall_analysis}</p>

            {/* 重点风险提示 */}
            <div className="mt-5 md:mt-6">
              <div className="text-sm font-medium text-slate-700 mb-3">重点风险提示</div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {overview.key_risks.map((risk, index) => (
                  <div
                    key={index}
                    className="flex items-start gap-2 p-3 md:p-4 bg-red-50/50 rounded-lg border border-red-100"
                  >
                    <AlertTriangle className="w-4 h-4 text-red-500 mt-0.5 flex-shrink-0" />
                    <span className="text-sm text-red-700">{risk}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default RiskAnalysisReportView;
