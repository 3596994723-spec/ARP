import { Sparkles, Bot, Layers, Cpu, HelpCircle } from 'lucide-react';

interface WelcomeScreenProps {
  onQuestionClick: (question: string) => void;
}

// 快捷问题列表
const quickQuestions = [
  { id: 'q1', text: '支持哪些格式的报表？' },
  { id: 'q2', text: '怎么使用审报通？' },
  { id: 'q3', text: '什么是勾稽校验？' },
  { id: 'q4', text: '可以分析哪些财务指标？' },
  { id: 'q5', text: '如何查看数据来源？' },
  { id: 'q6', text: '报告可以导出吗？' },
];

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

function WelcomeScreen({ onQuestionClick }: WelcomeScreenProps) {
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
          {quickQuestions.map((q) => (
            <button
              key={q.id}
              onClick={() => onQuestionClick(q.text)}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-btn bg-white border border-slate-200 text-sm text-slate-700 hover:border-primary-300 hover:bg-primary-50/50 hover:text-primary-700 transition-all duration-150 active:scale-[0.98]"
            >
              <HelpCircle className="w-4 h-4 text-slate-400 flex-shrink-0" />
              <span>{q.text}</span>
            </button>
          ))}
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
