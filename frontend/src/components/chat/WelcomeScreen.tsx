import { Sparkles, HelpCircle, Loader2, ChevronRight, MessageCircle } from 'lucide-react';
import type { QuickQuestion } from '@/api/chat';

interface WelcomeScreenProps {
  onQuestionClick: (question: string) => void;
  quickQuestions?: QuickQuestion[];
  isLoading?: boolean;
}

function WelcomeScreen({ onQuestionClick, quickQuestions, isLoading }: WelcomeScreenProps) {
  // 最多显示 4 个快捷问题，突出重点
  const displayQuestions = quickQuestions?.slice(0, 4) || [];

  return (
    <div className="relative flex items-center justify-center h-full overflow-y-auto">
      {/* 背景光晕装饰 */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[500px] h-[350px] bg-gradient-to-b from-primary-100/50 via-primary-50/30 to-transparent rounded-full blur-3xl pointer-events-none" />
      <div className="absolute top-16 right-1/4 w-[180px] h-[180px] bg-gradient-to-br from-accent-200/25 to-transparent rounded-full blur-2xl pointer-events-none" />

      <div className="relative text-center max-w-xl mx-auto px-6 py-12 w-full">
        {/* 头像 Logo */}
        <div
          className="relative w-[80px] h-[80px] mx-auto mb-6 animate-fade-in"
          style={{ animationDelay: '0ms', animationFillMode: 'both' }}
        >
          {/* 外层发光 */}
          <div className="absolute inset-0 bg-gradient-to-br from-primary-400 to-accent-500 rounded-2xl blur-xl opacity-30 animate-pulse" />
          {/* 主图标 */}
          <div className="relative w-full h-full rounded-2xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-xl shadow-primary-500/30 ring-4 ring-primary-100/60 animate-float">
            <Sparkles className="w-10 h-10 text-white" />
          </div>
        </div>

        {/* 标题 */}
        <h2
          className="text-2xl sm:text-3xl font-bold text-slate-900 mb-2.5 tracking-tight animate-fade-in"
          style={{ animationDelay: '100ms', animationFillMode: 'both' }}
        >
          <span className="bg-gradient-to-r from-primary-600 to-accent-500 bg-clip-text text-transparent">
            申报通 · 智能财务分析助手
          </span>
        </h2>
        <p
          className="text-base text-slate-600 mb-6 leading-relaxed max-w-md mx-auto animate-fade-in"
          style={{ animationDelay: '200ms', animationFillMode: 'both' }}
        >
          上传审计报告后，我可以帮您分析财务数据、解答专业疑问
        </p>

        {/* 基于TRAE平台标识 */}
        <div
          className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-gradient-to-r from-primary-50 to-accent-50 border border-primary-200/60 mb-10 shadow-sm animate-fade-in"
          style={{ animationDelay: '300ms', animationFillMode: 'both' }}
        >
          <svg viewBox="0 0 24 24" className="w-4 h-4 text-primary-500 drop-shadow-sm" fill="currentColor">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <span className="text-xs font-semibold text-primary-600">基于 TRAE 平台打造</span>
        </div>

        {/* 快捷问题 */}
        {displayQuestions.length > 0 && (
          <div
            className="mb-10 text-left animate-fade-in"
            style={{ animationDelay: '400ms', animationFillMode: 'both' }}
          >
            <div className="flex items-center gap-2 mb-4 justify-center">
              <MessageCircle className="w-4 h-4 text-primary-500" />
              <span className="text-sm font-semibold text-slate-700">你可以这样问</span>
            </div>
            <div className="flex flex-col gap-2.5">
              {displayQuestions.map((q, idx) => (
                <button
                  key={q.id}
                  onClick={() => onQuestionClick(q.text)}
                  className="group w-full flex items-center gap-3 px-5 py-3.5 rounded-xl bg-white border border-slate-200 text-sm text-slate-700 hover:shadow-md hover:-translate-y-0.5 hover:border-primary-300 hover:bg-primary-50/30 hover:text-primary-700 transition-all duration-200 active:scale-[0.99]"
                  style={{ animationDelay: `${500 + idx * 80}ms` }}
                >
                  <div className="w-8 h-8 rounded-lg bg-slate-100 group-hover:bg-primary-100 flex items-center justify-center flex-shrink-0 transition-colors">
                    <HelpCircle className="w-4 h-4 text-slate-400 group-hover:text-primary-500 transition-colors" />
                  </div>
                  <span className="flex-1 text-left font-medium">{q.text}</span>
                  {q.category && (
                    <span className="px-2 py-0.5 text-[10px] font-medium rounded-full bg-slate-100 text-slate-500 group-hover:bg-primary-100 group-hover:text-primary-600 transition-colors flex-shrink-0">
                      {q.category}
                    </span>
                  )}
                  <ChevronRight className="w-4 h-4 text-slate-300 opacity-0 group-hover:opacity-100 group-hover:text-primary-500 group-hover:translate-x-0.5 transition-all" />
                </button>
              ))}
            </div>
          </div>
        )}

        {/* 加载状态 */}
        {isLoading && (
          <div className="flex items-center justify-center py-6 mb-10">
            <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
              <Loader2 className="w-4 h-4 text-primary-500 animate-spin" />
            </div>
            <span className="ml-3 text-sm text-slate-500">加载推荐问题...</span>
          </div>
        )}

        {/* 快捷键提示 */}
        <div
          className="flex items-center justify-center animate-fade-in"
          style={{ animationDelay: '700ms', animationFillMode: 'both' }}
        >
          <div className="inline-flex items-center gap-3 px-5 py-2.5 bg-white/60 backdrop-blur-sm border border-slate-200/50 rounded-full shadow-sm">
            <div className="flex items-center gap-1.5">
              <kbd className="px-2 py-1 bg-gradient-to-b from-white to-slate-100 border border-slate-300 rounded-md shadow-sm text-[11px] font-mono text-slate-600">Enter</kbd>
              <span className="text-xs text-slate-500">发送</span>
            </div>
            <span className="text-slate-300">·</span>
            <div className="flex items-center gap-1.5">
              <kbd className="px-2 py-1 bg-gradient-to-b from-white to-slate-100 border border-slate-300 rounded-md shadow-sm text-[11px] font-mono text-slate-600">Shift+Enter</kbd>
              <span className="text-xs text-slate-500">换行</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default WelcomeScreen;
