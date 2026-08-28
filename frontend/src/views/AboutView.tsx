import { Sparkles, Shield, Zap, Brain, FileText, BarChart3, MessageSquare, BookOpen } from 'lucide-react';
import Header from '@/components/layout/Header';
import Card from '@/components/common/Card';

function AboutView() {
  const features = [
    { icon: FileText, title: '智能报告生成', desc: '上传财务报表，一键生成专业分析报告，覆盖9大核心章节' },
    { icon: BarChart3, title: '多维指标分析', desc: '6大类32项财务指标智能计算，可视化图表直观展示' },
    { icon: Brain, title: 'AI智能对话', desc: '基于RAG技术的智能问答，精准检索报表数据与知识库' },
    { icon: Shield, title: '风险智能预警', desc: '自动识别财务风险点，分级分类展示，风险趋势追踪' },
    { icon: Zap, title: '工具与工作流', desc: '可扩展的工具管理，支持自定义工作流编排' },
    { icon: BookOpen, title: '知识库管理', desc: '企业级知识库，支持向量检索、混合检索、重排序优化' },
  ];

  return (
    <div className="h-full flex flex-col">
      <Header title="关于审报通" subtitle="智能财务报告生成系统" />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="p-4 md:p-6 max-w-4xl mx-auto space-y-6">
          {/* 品牌介绍 */}
          <Card>
            <Card.Body>
              <div className="flex items-start gap-5">
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0 shadow-lg shadow-primary-500/20">
                  <Sparkles className="w-8 h-8 text-white" />
                </div>
                <div className="flex-1">
                  <h2 className="text-xl font-bold text-slate-900 mb-1">审报通</h2>
                  <p className="text-sm text-primary-600 font-medium mb-3">智能财务报告生成系统</p>
                  <p className="text-sm text-slate-600 leading-relaxed">
                    审报通是一款基于大语言模型的智能财务分析报告生成系统。
                    用户只需上传企业财务报表，系统将自动完成报表解析、指标计算、
                    勾稽校验、风险分析，并生成结构完整、内容专业的财务分析报告，
                    大幅提升财务分析效率和报告质量。
                  </p>
                </div>
              </div>
            </Card.Body>
          </Card>

          {/* 版本信息 */}
          <Card>
            <Card.Header>
              <h3 className="text-base font-semibold text-slate-800">版本信息</h3>
            </Card.Header>
            <Card.Body>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-3 bg-slate-50 rounded-xl">
                  <p className="text-xs text-slate-500 mb-1">系统版本</p>
                  <p className="text-lg font-bold text-slate-800">v1.0.0</p>
                </div>
                <div className="p-3 bg-slate-50 rounded-xl">
                  <p className="text-xs text-slate-500 mb-1">发布日期</p>
                  <p className="text-lg font-bold text-slate-800">2025</p>
                </div>
                <div className="p-3 bg-emerald-50 rounded-xl">
                  <p className="text-xs text-slate-500 mb-1">运行状态</p>
                  <p className="text-lg font-bold text-emerald-600">正常运行</p>
                </div>
                <div className="p-3 bg-primary-50 rounded-xl">
                  <p className="text-xs text-slate-500 mb-1">技术栈</p>
                  <p className="text-sm font-bold text-primary-600">React + FastAPI</p>
                </div>
              </div>
            </Card.Body>
          </Card>

          {/* 核心功能 */}
          <Card>
            <Card.Header>
              <h3 className="text-base font-semibold text-slate-800">核心功能</h3>
            </Card.Header>
            <Card.Body>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {features.map((feature, idx) => {
                  const Icon = feature.icon;
                  return (
                    <div key={idx} className="flex items-start gap-3 p-3 rounded-xl hover:bg-slate-50 transition-colors">
                      <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-100 to-accent-100 text-primary-600 flex items-center justify-center flex-shrink-0">
                        <Icon className="w-5 h-5" />
                      </div>
                      <div>
                        <h4 className="text-sm font-semibold text-slate-800 mb-1">{feature.title}</h4>
                        <p className="text-xs text-slate-500 leading-relaxed">{feature.desc}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </Card.Body>
          </Card>

          {/* 技术支持 */}
          <Card>
            <Card.Header>
              <h3 className="text-base font-semibold text-slate-800">技术支持</h3>
            </Card.Header>
            <Card.Body>
              <div className="space-y-3 text-sm text-slate-600">
                <p>
                  如在使用过程中遇到问题或有功能建议，可通过以下方式反馈：
                </p>
                <ul className="space-y-2 pl-4">
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary-500 flex-shrink-0" />
                    <span>系统内置智能对话助手，可随时咨询使用问题</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-primary-500 flex-shrink-0" />
                    <span>知识库提供详细的功能说明和操作指南</span>
                  </li>
                </ul>
              </div>
            </Card.Body>
          </Card>

          {/* 底部版权 */}
          <div className="text-center py-4 text-xs text-slate-400">
            <p>© 2025 审报通 · 智能财务报告生成系统</p>
            <p className="mt-1">Powered by TRAE</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AboutView;
