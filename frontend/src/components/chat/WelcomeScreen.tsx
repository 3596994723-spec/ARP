import { Sparkles, Bot, Layers, Cpu, HelpCircle, Upload, BarChart3, FileText, CheckCircle2, Loader2 } from 'lucide-react';
import type { QuickQuestion } from '@/api/chat';

interface WelcomeScreenProps {
  onQuestionClick: (question: string) => void;
  quickQuestions?: QuickQuestion[];
  isLoading?: boolean;
}

// 技术亮点
const techHighlights = [
  {
    icon: Bot,
    title: 'TRAE智能体',
    desc: '基于TRAE平台打造的专业财务分析Agent',
    color: 'from-primary-500 to-accent-500',
  },
  {
    icon: Layers,
    title: 'MCP协议',
    desc: '通过MCP协议调用多类财务分析工具',
    color: 'from-violet-500 to-purple-500',
  },
  {
    icon: Cpu,
    title: '多Agent协作',
    desc: '解析、计算、报告多智能体协同工作',
    color: 'from-emerald-500 to-teal-500',
  },
];

function WelcomeScreen({ onQuestionClick, quickQuestions, isLoading }: WelcomeScreenProps) {
  return (
    <div className="flex items-center justify-center h-full overflow-y-auto">
      <div className="text-center max-w-xl mx-auto px-6 py-10">
        {/* Icon */}
        <div className="w-14 h-14 mx-auto mb-5 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg shadow-primary-500/25">
          <Sparkles className="w-7 h-7 text-white" />
        </div>

        {/* Title */}
        <h2 className="text-xl font-semibold text-slate-900 mb-1.5">
          智能财务分析助手
        </h2>
        <p className="text-sm text-slate-500 mb-6 leading-relaxed">
          上传审计报告后，我可以帮您分析财务数据、解答专业疑问
        </p>

        {/* 基于TRAE平台标识 */}
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-gradient-to-r from-primary-50 to-accent-50 border border-primary-100 mb-8">
          <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 text-primary-500" fill="currentColor">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <span className="text-xs font-medium text-primary-600">基于 TRAE 平台打造</span>
        </div>

        {/* 快捷问题 - 简洁按钮列表 */}
        <div className="flex flex-col gap-2 mb-8 text-left">
          {isLoading ? (
            <div className="flex items-center justify-center py-6">
              <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />
              <span className="ml-2 text-sm text-slate-500">加载推荐问题...</span>
            </div>
          ) : quickQuestions && quickQuestions.length > 0 ? (
            quickQuestions.map((q) => (
              <button
                key={q.id}
                onClick={() => onQuestionClick(q.text)}
                className="w-full flex items-center gap-3 px-4 py-3 rounded-btn bg-white border border-slate-200 text-sm text-slate-700 hover:border-primary-300 hover:bg-primary-50/50 hover:text-primary-700 transition-all duration-150 active:scale-[0.98]"
              >
                <HelpCircle className="w-4 h-4 text-slate-400 flex-shrink-0" />
                <span className="flex-1 text-left">{q.text}</span>
                {q.category && (
                  <span className="text-xs text-slate-400 flex-shrink-0">{q.category}</span>
                )}
              </button>
            ))
          ) : null}
        </div>

        {/* 使用流程 - 新手引导 */}
        <div className="mb-8 text-left">
          <div className="flex items-center gap-2 mb-4 justify-center">
            <CheckCircle2 className="w-4 h-4 text-primary-500" />
            <span className="text-sm font-semibold text-slate-700">三步开始使用</span>
          </div>
          <div className="grid grid-cols-3 gap-3">
            {[
              {
                icon: Upload,
                step: '01',
                title: '上传报表',
                desc: '点击下方附件按钮，上传 PDF/Excel 等格式财务报表',
                color: 'from-primary-500 to-primary-600',
                bgColor: 'bg-primary-50',
                textColor: 'text-primary-600',
              },
              {
                icon: BarChart3,
                step: '02',
                title: '智能分析',
                desc: 'AI 自动解析数据、计算指标、检测勾稽冲突',
                color: 'from-violet-500 to-violet-600',
                bgColor: 'bg-violet-50',
                textColor: 'text-violet-600',
              },
              {
                icon: FileText,
                step: '03',
                title: '生成报告',
                desc: '一键生成专业分析报告，支持在线查看和导出',
                color: 'from-emerald-500 to-emerald-600',
                bgColor: 'bg-emerald-50',
                textColor: 'text-emerald-600',
              },
            ].map((item, index) => {
              const Icon = item.icon;
              return (
                <div
                  key={index}
                  className="relative p-3 rounded-xl bg-white border border-slate-200 hover:border-slate-300 hover:shadow-sm transition-all duration-200"
                >
                  <span className="absolute -top-2.5 left-3 px-2 py-0.5 text-[10px] font-bold text-white rounded-full bg-gradient-to-r from-primary-500 to-accent-500">
                    STEP {item.step}
                  </span>
                  <div className={`w-8 h-8 mx-auto mb-2 mt-2 rounded-lg ${item.bgColor} flex items-center justify-center`}>
                    <Icon className={`w-4 h-4 ${item.textColor}`} />
                  </div>
                  <div className="text-xs font-semibold text-slate-700 text-center mb-1">{item.title}</div>
                  <div className="text-[10px] text-slate-500 text-center leading-tight">{item.desc}</div>
                </div>
              );
            })}
          </div>
        </div>

        {/* 技术亮点 */}
        <div className="grid grid-cols-3 gap-3 mb-8">
          {techHighlights.map((item, index) => {
            const Icon = item.icon;
            return (
              <div
                key={index}
                className="p-3 rounded-xl bg-slate-50 border border-slate-100 hover:border-slate-200 transition-colors"
              >
                <div className={`w-8 h-8 mx-auto mb-2 rounded-lg bg-gradient-to-br ${item.color} flex items-center justify-center`}>
                  <Icon className="w-4 h-4 text-white" />
                </div>
                <div className="text-xs font-medium text-slate-700 mb-0.5">{item.title}</div>
                <div className="text-[10px] text-slate-400 leading-tight">{item.desc}</div>
              </div>
            );
          })}
        </div>

        {/* Tips */}
        <div className="mt-8 flex items-center justify-center gap-2 text-xs text-slate-400">
          <div className="flex items-center gap-1">
            <kbd className="px-1.5 py-0.5 bg-slate-100 rounded text-slate-500 font-mono text-[11px]">Enter</kbd>
            <span>发送</span>
          </div>
          <span className="text-slate-300">·</span>
          <div className="flex items-center gap-1">
            <kbd className="px-1.5 py-0.5 bg-slate-100 rounded text-slate-500 font-mono text-[11px]">Shift+Enter</kbd>
            <span>换行</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default WelcomeScreen;
