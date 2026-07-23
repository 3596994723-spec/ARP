import Modal from '@/components/common/Modal';
import { Sparkles, Bot, Layers, Cpu, Shield, Zap, Workflow } from 'lucide-react';

interface AboutModalProps {
  open: boolean;
  onClose: () => void;
}

const techStack = [
  {
    icon: Bot,
    title: 'TRAE 智能体平台',
    desc: '基于 TRAE 平台构建的专业财务分析 Agent，集成大语言模型与领域知识库',
    color: 'from-primary-500 to-accent-500',
  },
  {
    icon: Layers,
    title: 'MCP 协议',
    desc: '通过 MCP（Model Context Protocol）协议统一调用各类财务分析工具与数据源',
    color: 'from-violet-500 to-purple-500',
  },
  {
    icon: Workflow,
    title: '多 Agent 协作',
    desc: '解析 Agent、计算 Agent、报告 Agent 多智能体协同，实现自动化分析流水线',
    color: 'from-emerald-500 to-teal-500',
  },
];

const features = [
  { icon: Zap, text: '秒级财务指标计算' },
  { icon: Shield, text: '勾稽关系智能校验' },
  { icon: Sparkles, text: 'AI 报告自动生成' },
];

function AboutModal({ open, onClose }: AboutModalProps) {
  return (
    <Modal open={open} onClose={onClose} title="关于审报通" size="lg">
      <div className="space-y-6">
        {/* 头部信息 */}
        <div className="text-center pb-4 border-b border-slate-100">
          <div className="w-14 h-14 mx-auto mb-3 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg shadow-primary-500/25">
            <Sparkles className="w-7 h-7 text-white" />
          </div>
          <h3 className="text-lg font-bold text-slate-900">审报通</h3>
          <p className="text-sm text-slate-500 mt-1">财务分析报告智能生成系统</p>
          <div className="inline-flex items-center gap-1.5 mt-3 px-3 py-1 rounded-full bg-gradient-to-r from-primary-50 to-accent-50 border border-primary-100">
            <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 text-primary-500" fill="currentColor">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <span className="text-xs font-medium text-primary-600">Powered by TRAE</span>
          </div>
        </div>

        {/* 技术架构 */}
        <div>
          <h4 className="text-sm font-semibold text-slate-800 mb-3">技术架构</h4>
          <div className="space-y-3">
            {techStack.map((item, index) => {
              const Icon = item.icon;
              return (
                <div
                  key={index}
                  className="flex items-start gap-3 p-3 rounded-xl bg-slate-50 border border-slate-100"
                >
                  <div className={`w-9 h-9 rounded-lg bg-gradient-to-br ${item.color} flex items-center justify-center flex-shrink-0 shadow-sm`}>
                    <Icon className="w-4.5 h-4.5 text-white" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-semibold text-slate-800">{item.title}</div>
                    <div className="text-xs text-slate-500 mt-0.5 leading-relaxed">{item.desc}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* 核心功能 */}
        <div>
          <h4 className="text-sm font-semibold text-slate-800 mb-3">核心能力</h4>
          <div className="grid grid-cols-3 gap-2">
            {features.map((item, index) => {
              const Icon = item.icon;
              return (
                <div
                  key={index}
                  className="flex flex-col items-center p-3 rounded-xl bg-slate-50 border border-slate-100 text-center"
                >
                  <Icon className="w-5 h-5 text-primary-500 mb-1.5" />
                  <span className="text-xs text-slate-600 font-medium">{item.text}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* 底部版本信息 */}
        <div className="pt-4 border-t border-slate-100 text-center">
          <p className="text-xs text-slate-400">版本 v1.0.0</p>
          <p className="text-xs text-slate-400 mt-1">© 2025 审报通团队 · 基于 TRAE 平台构建</p>
        </div>
      </div>
    </Modal>
  );
}

export default AboutModal;
