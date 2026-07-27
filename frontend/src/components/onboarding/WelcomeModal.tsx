import { Sparkles } from 'lucide-react';
import Button from '@/components/common/Button';

interface WelcomeModalProps {
  onStart: () => void;
  onSkip: () => void;
}

function WelcomeModal({ onStart, onSkip }: WelcomeModalProps) {
  return (
    <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 overflow-hidden animate-in fade-in zoom-in-95 duration-300">
        {/* 顶部渐变装饰 */}
        <div className="h-2 bg-gradient-to-r from-primary-500 to-accent-500" />

        <div className="p-8 text-center">
          {/* Logo */}
          <div className="mx-auto w-16 h-16 rounded-2xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg shadow-primary-500/30 mb-5">
            <Sparkles className="w-8 h-8 text-white" />
          </div>

          {/* 标题 */}
          <h2 className="text-2xl font-bold text-slate-900 mb-3">
            欢迎使用审报通
          </h2>

          {/* 介绍文字 */}
          <p className="text-sm text-slate-500 leading-relaxed mb-8">
            审报通是您的智能财务分析助手，支持多格式财报上传，自动解析数据、计算指标、检测冲突，一键生成专业级财务分析报告。
          </p>

          {/* 按钮组 */}
          <div className="space-y-3">
            <Button
              variant="primary"
              size="lg"
              fullWidth
              className="bg-gradient-to-r from-primary-500 to-accent-500 hover:shadow-lg hover:shadow-primary-500/25"
              onClick={onStart}
            >
              开始引导
            </Button>
            <button
              onClick={onSkip}
              className="w-full py-2.5 text-sm text-slate-500 hover:text-slate-700 transition-colors"
            >
              跳过，直接使用
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default WelcomeModal;
