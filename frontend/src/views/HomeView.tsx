import { useEffect, useState } from 'react';
import { Upload, BarChart3, FileText, AlertTriangle, MessageSquare, Sparkles, Zap, Shield, Clock, ArrowRight, CheckCircle2, TrendingDown, Plus } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import UploadPanel from '@/components/upload/UploadPanel';
import AgentProgressPanel from '@/components/upload/AgentProgressPanel';
import { useUploadStore } from '@/stores/useUploadStore';
import { useReportStore } from '@/stores/useReportStore';
import { useRiskReportStore } from '@/stores/useRiskReportStore';
import { useAuthStore } from '@/stores/useAuthStore';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Header from '@/components/layout/Header';

const features = [
  {
    icon: BarChart3,
    title: '智能指标计算',
    desc: '自动计算偿债能力、盈利能力、营运效率等 6 大类 30+ 财务指标',
    color: 'from-blue-500 to-cyan-500',
  },
  {
    icon: FileText,
    title: '报告自动生成',
    desc: 'AI 驱动的分析报告自动撰写，专业财务分析框架，可直接使用',
    color: 'from-violet-500 to-purple-500',
  },
  {
    icon: TrendingDown,
    title: '风险自动分析',
    desc: '智能识别财务风险点，自动生成风险分析报告，支持分级分类查看',
    color: 'from-rose-500 to-pink-500',
  },
  {
    icon: AlertTriangle,
    title: '冲突检测溯源',
    desc: '自动检测报表数据冲突，精确定位差异来源，数据可信度一目了然',
    color: 'from-amber-500 to-orange-500',
  },
  {
    icon: MessageSquare,
    title: '智能对话分析',
    desc: '自然语言问答，深入解读财务数据，支持数据溯源验证',
    color: 'from-emerald-500 to-teal-500',
  },
  {
    icon: Shield,
    title: '数据安全可靠',
    desc: '本地处理数据，隐私安全有保障，支持多格式文件上传解析',
    color: 'from-indigo-500 to-blue-500',
  },
];

const stats = [
  { label: '分析任务', value: '12,847', icon: Clock, suffix: '次' },
  { label: '生成报告', value: '8,293', icon: FileText, suffix: '份' },
  { label: '检测冲突', value: '45,621', icon: Shield, suffix: '处' },
  { label: '平均耗时', value: '2.5', icon: Zap, suffix: '分钟' },
];

function HomeView() {
  const navigate = useNavigate();
  const { showProgress, taskStatus, currentTaskId, currentReportId, initDemoTask, pendingConfirmations } = useUploadStore();
  const { fetchReportList } = useReportStore();
  const { riskReportList, fetchRiskReportList } = useRiskReportStore();
  const { isAuthenticated } = useAuthStore();

  useEffect(() => {
    if (isAuthenticated) {
      initDemoTask();
      fetchReportList();
      fetchRiskReportList();
    }
  }, [isAuthenticated, initDemoTask, fetchReportList, fetchRiskReportList]);

  // 查找当前任务对应的风险报告
  const currentRiskReport = riskReportList.find(
    (r) => currentTaskId && r.task_id === currentTaskId
  );

  return (
    <div className="h-full flex flex-col">
      <Header
        title="审报通 · 财务分析报告智能生成系统"
        actions={
          <button
            onClick={() => navigate('/chat')}
            className="flex items-center gap-2 px-4 py-2.5 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors text-sm font-medium min-h-11"
          >
            <MessageSquare className="w-4 h-4" />
            智能对话
          </button>
        }
      />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="page-container space-y-6 md:space-y-8">
        {/* 进度面板（处理中或完成时显示） */}
        {showProgress && (
          <section>
            <AgentProgressPanel />
          </section>
        )}

        {/* Hero / 上传区域（未处理或已完成时显示） */}
        {(!showProgress || taskStatus === 'completed' || pendingConfirmations.length > 0) && (
          <section className="grid gap-6 md:gap-8 items-start lg:grid-cols-5">
            {/* Left - 介绍 + 使用流程 */}
            <div className="lg:col-span-2 space-y-4 md:space-y-6">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-primary-50 text-primary-600 rounded-full text-xs md:text-sm font-medium">
                <Sparkles className="w-4 h-4" />
                {taskStatus === 'completed' ? '继续分析新报表' : 'AI 驱动的财务分析'}
              </div>
              <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold text-slate-900 leading-snug">
                {taskStatus === 'completed' ? (
                  <>
                    分析已完成，
                    <br />
                    <span className="bg-gradient-to-r from-primary-500 to-accent-500 bg-clip-text text-transparent">
                      上传新报表继续分析
                    </span>
                  </>
                ) : (
                  <>
                    上传报表，
                    <br />
                    <span className="bg-gradient-to-r from-primary-500 to-accent-500 bg-clip-text text-transparent">
                      一键生成专业分析报告
                    </span>
                  </>
                )}
              </h1>
              <p className="text-sm md:text-base text-slate-600 leading-loose">
                基于大模型的财务报表智能分析平台，支持 Excel(.xlsx/.xls)、CSV、PDF 等多格式上传，
                自动解析数据、计算指标、检测冲突，生成专业级财务分析报告。
              </p>

              {/* 使用流程说明 */}
              <div className="space-y-3 pt-2">
                <p className="text-sm font-semibold text-slate-700">使用流程</p>
                <div className="space-y-3">
                  {[
                    { step: '01', title: '上传报表', desc: '支持 PDF、Excel、CSV 等多种格式' },
                    { step: '02', title: '智能处理', desc: 'AI 自动解析、计算指标、检测冲突' },
                    { step: '03', title: '生成报告', desc: '一键生成专业分析报告，支持导出' },
                  ].map((item, index) => (
                    <div key={index} className="flex items-start gap-3">
                      <span className="flex-shrink-0 w-7 h-7 rounded-full bg-primary-100 text-primary-600 text-xs font-bold flex items-center justify-center">
                        {item.step}
                      </span>
                      <div>
                        <p className="text-sm font-medium text-slate-800">{item.title}</p>
                        <p className="text-xs text-slate-500 mt-0.5">{item.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                {taskStatus === 'completed' && currentTaskId ? (
                  <>
                    <Button
                      variant="primary"
                      size="md"
                      className="md:px-6 md:py-3 md:text-base bg-gradient-to-r from-primary-500 to-accent-500 hover:shadow-lg hover:shadow-primary-500/25"
                      onClick={() => {
                        if (currentReportId) {
                          navigate(`/reports/${currentReportId}`);
                        } else {
                          navigate(`/dashboard/${currentTaskId}`);
                        }
                      }}
                      rightIcon={<ArrowRight className="w-4 h-4" />}
                    >
                      查看财务分析报告
                    </Button>
                    {currentRiskReport && (
                      <Button
                        variant="secondary"
                        size="md"
                        className="md:px-6 md:py-3 md:text-base border-rose-200 text-rose-600 hover:bg-rose-50"
                        onClick={() => navigate(`/reports/${currentRiskReport.report_id}/risk`)}
                        leftIcon={<TrendingDown className="w-4 h-4" />}
                      >
                        查看风险分析报告
                      </Button>
                    )}
                    <Button
                      variant="secondary"
                      size="md"
                      className="md:px-6 md:py-3 md:text-base"
                      onClick={() => {
                        useUploadStore.getState().reset();
                      }}
                      leftIcon={<Plus className="w-4 h-4" />}
                    >
                      新建分析
                    </Button>
                  </>
                ) : (
                  <>
                    <Button
                      variant="primary"
                      size="md"
                      className="md:px-6 md:py-3 md:text-base bg-gradient-to-r from-primary-500 to-accent-500 hover:shadow-lg hover:shadow-primary-500/25"
                      onClick={() => navigate(currentTaskId ? `/dashboard/${currentTaskId}` : '/dashboard')}
                      rightIcon={<ArrowRight className="w-4 h-4" />}
                    >
                      查看指标看板
                    </Button>
                    <Button
                      variant="secondary"
                      size="md"
                      className="md:px-6 md:py-3 md:text-base"
                      onClick={() => navigate('/reports')}
                      leftIcon={<FileText className="w-4 h-4" />}
                    >
                      报告列表
                    </Button>
                  </>
                )}
              </div>
            </div>

            {/* Right - 上传面板 */}
            <div className="lg:col-span-3">
              <Card className="p-4 md:p-6">
                <div className="flex items-center gap-2 mb-4">
                  <Upload className="w-5 h-5 text-primary-500" />
                  <h2 className="text-base md:text-lg font-semibold text-slate-900">
                    {taskStatus === 'completed' ? '上传新的财务报表' : '上传财务报表'}
                  </h2>
                </div>
                <UploadPanel />
              </Card>
            </div>
          </section>
        )}

        {/* 功能特性 */}
        <section>
          <div className="text-center mb-6 md:mb-8">
            <h2 className="text-xl md:text-2xl font-bold text-slate-900 mb-2">核心功能</h2>
            <p className="text-sm md:text-base text-slate-500">全方位的财务分析能力，让报告生成更高效、更准确</p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {features.map((feature, index) => (
              <Card key={index} hover className="p-4 md:p-5">
                <div
                  className={`w-10 h-10 md:w-12 md:h-12 rounded-xl bg-gradient-to-br ${feature.color} flex items-center justify-center mb-3 md:mb-4 shadow-lg`}
                >
                  <feature.icon className="w-5 h-5 md:w-6 md:h-6 text-white" />
                </div>
                <h3 className="font-semibold text-slate-900 mb-1 md:mb-2 text-sm md:text-base">{feature.title}</h3>
                <p className="text-xs md:text-sm text-slate-500 leading-relaxed">{feature.desc}</p>
              </Card>
            ))}
          </div>
        </section>

        {/* 统计数据 */}
        <section className="bg-gradient-to-r from-primary-500 to-accent-500 rounded-card p-6 md:p-8 text-white">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 md:gap-6">
            {stats.map((stat, index) => (
              <div key={index} className="text-center">
                <div className="w-10 h-10 md:w-12 md:h-12 mx-auto mb-2 md:mb-3 rounded-xl bg-white/20 backdrop-blur flex items-center justify-center">
                  <stat.icon className="w-5 h-5 md:w-6 md:h-6 text-white" />
                </div>
                <p className="text-xl md:text-3xl font-bold">
                  {stat.value}
                  <span className="text-sm md:text-lg font-normal ml-1">{stat.suffix}</span>
                </p>
                <p className="text-white/70 text-xs md:text-sm mt-1">{stat.label}</p>
              </div>
            ))}
          </div>
        </section>
        </div>
      </div>
    </div>
  );
}

export default HomeView;
