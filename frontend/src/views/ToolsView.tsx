import { useState, useMemo } from 'react';
import {
  Wrench,
  Search,
  ChevronDown,
  ChevronRight,
  Settings,
  Play,
  Pause,
  Layers,
  Plus,
  Trash2,
  GripVertical,
  ArrowRight,
  CheckCircle2,
  XCircle,
  Zap,
} from 'lucide-react';
import clsx from 'clsx';
import { toolManager } from '@/utils/toolManager';
import type { ToolDefinition, ToolWorkflow, ToolWorkflowStep } from '@/utils/toolManager';
import Modal from '@/components/common/Modal';
import Button from '@/components/common/Button';

function ToolsView() {
  const [activeTab, setActiveTab] = useState<'tools' | 'workflows'>('tools');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('全部');
  const [expandedTool, setExpandedTool] = useState<string | null>(null);
  const [showWorkflowModal, setShowWorkflowModal] = useState(false);
  const [editingWorkflow, setEditingWorkflow] = useState<ToolWorkflow | null>(null);
  const [workflowName, setWorkflowName] = useState('');
  const [workflowDesc, setWorkflowDesc] = useState('');
  const [workflowSteps, setWorkflowSteps] = useState<ToolWorkflowStep[]>([]);
  const [tools, setTools] = useState<ToolDefinition[]>(toolManager.getAllTools());
  const [workflows, setWorkflows] = useState<ToolWorkflow[]>(toolManager.getAllWorkflows());

  const categories = ['全部', ...toolManager.getCategories()];

  const refreshTools = () => {
    setTools([...toolManager.getAllTools()]);
  };

  const refreshWorkflows = () => {
    setWorkflows([...toolManager.getAllWorkflows()]);
  };

  const filteredTools = useMemo(() => {
    return tools.filter(tool => {
      const matchSearch = !searchQuery ||
        tool.displayName.toLowerCase().includes(searchQuery.toLowerCase()) ||
        tool.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
        tool.name.toLowerCase().includes(searchQuery.toLowerCase());
      const matchCategory = selectedCategory === '全部' || tool.category === selectedCategory;
      return matchSearch && matchCategory;
    });
  }, [tools, searchQuery, selectedCategory]);

  const handleToggleTool = (name: string, enabled: boolean) => {
    toolManager.toggleTool(name, enabled);
    refreshTools();
  };

  const handleOpenCreateWorkflow = () => {
    setEditingWorkflow(null);
    setWorkflowName('');
    setWorkflowDesc('');
    setWorkflowSteps([]);
    setShowWorkflowModal(true);
  };

  const handleEditWorkflow = (workflow: ToolWorkflow) => {
    setEditingWorkflow(workflow);
    setWorkflowName(workflow.name);
    setWorkflowDesc(workflow.description);
    setWorkflowSteps([...workflow.steps]);
    setShowWorkflowModal(true);
  };

  const handleSaveWorkflow = () => {
    if (!workflowName.trim()) return;

    if (editingWorkflow) {
      toolManager.deleteWorkflow(editingWorkflow.id);
    }

    toolManager.createWorkflow(workflowName, workflowDesc, workflowSteps);
    setShowWorkflowModal(false);
    refreshWorkflows();
  };

  const handleDeleteWorkflow = (id: string) => {
    toolManager.deleteWorkflow(id);
    refreshWorkflows();
  };

  const addStep = () => {
    const firstTool = tools[0];
    if (firstTool) {
      setWorkflowSteps([
        ...workflowSteps,
        {
          id: `step-${Date.now()}`,
          toolName: firstTool.name,
          params: {},
          outputKey: `result${workflowSteps.length + 1}`,
        },
      ]);
    }
  };

  const removeStep = (stepId: string) => {
    setWorkflowSteps(workflowSteps.filter(s => s.id !== stepId));
  };

  const moveStep = (fromIndex: number, toIndex: number) => {
    if (toIndex < 0 || toIndex >= workflowSteps.length) return;
    const newSteps = [...workflowSteps];
    const [removed] = newSteps.splice(fromIndex, 1);
    newSteps.splice(toIndex, 0, removed);
    setWorkflowSteps(newSteps);
  };

  const updateStep = (stepId: string, updates: Partial<ToolWorkflowStep>) => {
    setWorkflowSteps(workflowSteps.map(s =>
      s.id === stepId ? { ...s, ...updates } : s
    ));
  };

  return (
    <div className="h-full flex flex-col bg-slate-50">
      {/* 头部 */}
      <div className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary-50 flex items-center justify-center">
              <Wrench className="w-5 h-5 text-primary-600" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-slate-800">工具管理</h1>
              <p className="text-sm text-slate-500">管理可用工具和工作流编排</p>
            </div>
          </div>
          {activeTab === 'workflows' && (
            <Button
              variant="primary"
              size="sm"
              leftIcon={<Plus className="w-4 h-4" />}
              onClick={handleOpenCreateWorkflow}
            >
              新建工作流
            </Button>
          )}
        </div>

        {/* 标签切换 */}
        <div className="flex gap-1">
          <button
            onClick={() => setActiveTab('tools')}
            className={clsx(
              'px-4 py-2 text-sm font-medium rounded-lg transition-colors',
              activeTab === 'tools'
                ? 'bg-primary-50 text-primary-600'
                : 'text-slate-500 hover:text-slate-700 hover:bg-slate-50'
            )}
          >
            <span className="flex items-center gap-2">
              <Settings className="w-4 h-4" />
              工具列表
              <span className="text-xs bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded-full">
                {tools.length}
              </span>
            </span>
          </button>
          <button
            onClick={() => setActiveTab('workflows')}
            className={clsx(
              'px-4 py-2 text-sm font-medium rounded-lg transition-colors',
              activeTab === 'workflows'
                ? 'bg-primary-50 text-primary-600'
                : 'text-slate-500 hover:text-slate-700 hover:bg-slate-50'
            )}
          >
            <span className="flex items-center gap-2">
              <Layers className="w-4 h-4" />
              工作流编排
              <span className="text-xs bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded-full">
                {workflows.length}
              </span>
            </span>
          </button>
        </div>
      </div>

      {/* 内容区 */}
      <div className="flex-1 overflow-auto p-6">
        {activeTab === 'tools' ? (
          <div className="space-y-4">
            {/* 搜索和筛选 */}
            <div className="flex gap-3 flex-wrap">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="搜索工具..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
                />
              </div>
              <div className="flex gap-1 flex-wrap">
                {categories.map(cat => (
                  <button
                    key={cat}
                    onClick={() => setSelectedCategory(cat)}
                    className={clsx(
                      'px-3 py-2 text-sm font-medium rounded-lg transition-colors',
                      selectedCategory === cat
                        ? 'bg-primary-50 text-primary-600'
                        : 'bg-white text-slate-500 hover:text-slate-700 border border-slate-200'
                    )}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>

            {/* 工具列表 */}
            <div className="space-y-2">
              {filteredTools.map(tool => (
                <div
                  key={tool.name}
                  className="bg-white rounded-xl border border-slate-200 overflow-hidden"
                >
                  <div
                    className="flex items-center gap-4 p-4 cursor-pointer hover:bg-slate-50/50 transition-colors"
                    onClick={() => setExpandedTool(expandedTool === tool.name ? null : tool.name)}
                  >
                    <div className={clsx(
                      'w-10 h-10 rounded-lg flex items-center justify-center',
                      tool.enabled ? 'bg-primary-50 text-primary-600' : 'bg-slate-50 text-slate-400'
                    )}>
                      <Zap className="w-5 h-5" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <h3 className={clsx(
                          'text-sm font-medium',
                          tool.enabled ? 'text-slate-800' : 'text-slate-400'
                        )}>
                          {tool.displayName}
                        </h3>
                        <span className="text-xs px-2 py-0.5 bg-slate-100 text-slate-500 rounded-full">
                          {tool.category}
                        </span>
                        {tool.enabled ? (
                          <span className="inline-flex items-center gap-1 text-xs text-emerald-600">
                            <CheckCircle2 className="w-3 h-3" />
                            已启用
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-xs text-slate-400">
                            <XCircle className="w-3 h-3" />
                            已禁用
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5 truncate">
                        {tool.description}
                      </p>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="text-right hidden sm:block">
                        <div className="text-xs text-slate-400">调用次数</div>
                        <div className="text-sm font-medium text-slate-600">
                          {tool.usageCount?.toLocaleString() || 0}
                        </div>
                      </div>
                      {expandedTool === tool.name ? (
                        <ChevronDown className="w-5 h-5 text-slate-400" />
                      ) : (
                        <ChevronRight className="w-5 h-5 text-slate-400" />
                      )}
                    </div>
                  </div>

                  {expandedTool === tool.name && (
                    <div className="px-4 pb-4 border-t border-slate-100">
                      <div className="pt-4 space-y-4">
                        {/* 工具信息 */}
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <div className="text-xs text-slate-400 mb-1">工具标识</div>
                            <div className="text-sm font-mono text-slate-700 bg-slate-50 px-2 py-1 rounded">
                              {tool.name}
                            </div>
                          </div>
                          <div>
                            <div className="text-xs text-slate-400 mb-1">所属分类</div>
                            <div className="text-sm text-slate-700">{tool.category}</div>
                          </div>
                        </div>

                        {/* 参数列表 */}
                        <div>
                          <div className="text-xs font-medium text-slate-600 mb-2">参数定义</div>
                          <div className="bg-slate-50 rounded-lg overflow-hidden">
                            <table className="w-full text-sm">
                              <thead>
                                <tr className="text-left border-b border-slate-200">
                                  <th className="px-3 py-2 text-xs font-medium text-slate-500">参数名</th>
                                  <th className="px-3 py-2 text-xs font-medium text-slate-500">类型</th>
                                  <th className="px-3 py-2 text-xs font-medium text-slate-500">必填</th>
                                  <th className="px-3 py-2 text-xs font-medium text-slate-500">说明</th>
                                </tr>
                              </thead>
                              <tbody>
                                {tool.params.map(param => (
                                  <tr key={param.name} className="border-b border-slate-100 last:border-0">
                                    <td className="px-3 py-2 font-mono text-xs text-slate-700">{param.name}</td>
                                    <td className="px-3 py-2">
                                      <span className="text-xs px-1.5 py-0.5 bg-blue-50 text-blue-600 rounded">
                                        {param.type}
                                      </span>
                                    </td>
                                    <td className="px-3 py-2">
                                      {param.required ? (
                                        <span className="text-xs text-red-500">是</span>
                                      ) : (
                                        <span className="text-xs text-slate-400">否</span>
                                      )}
                                    </td>
                                    <td className="px-3 py-2 text-slate-600 text-xs">{param.description}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>

                        {/* 操作按钮 */}
                        <div className="flex justify-end">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleToggleTool(tool.name, !tool.enabled);
                            }}
                            className={clsx(
                              'inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg transition-colors',
                              tool.enabled
                                ? 'bg-red-50 text-red-600 hover:bg-red-100'
                                : 'bg-emerald-50 text-emerald-600 hover:bg-emerald-100'
                            )}
                          >
                            {tool.enabled ? (
                              <><Pause className="w-4 h-4" />禁用工具</>
                            ) : (
                              <><Play className="w-4 h-4" />启用工具</>
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {workflows.map(workflow => (
              <div
                key={workflow.id}
                className="bg-white rounded-xl border border-slate-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-start gap-3">
                    <div className={clsx(
                      'w-10 h-10 rounded-lg flex items-center justify-center',
                      workflow.enabled ? 'bg-primary-50 text-primary-600' : 'bg-slate-50 text-slate-400'
                    )}>
                      <Layers className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="text-sm font-medium text-slate-800">{workflow.name}</h3>
                      <p className="text-xs text-slate-500 mt-0.5">{workflow.description}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => handleEditWorkflow(workflow)}
                      className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
                    >
                      <Settings className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDeleteWorkflow(workflow.id)}
                      className="p-1.5 rounded text-slate-400 hover:text-red-500 hover:bg-red-50 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* 步骤流程 */}
                <div className="flex items-center gap-1 flex-wrap py-2">
                  {workflow.steps.map((step, index) => {
                    const tool = toolManager.getToolByName(step.toolName);
                    return (
                      <div key={step.id} className="flex items-center gap-1">
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-slate-50 text-slate-600 rounded text-xs">
                          <span className="w-4 h-4 rounded-full bg-slate-200 text-slate-600 text-[10px] flex items-center justify-center font-medium">
                            {index + 1}
                          </span>
                          {tool?.displayName || step.toolName}
                        </span>
                        {index < workflow.steps.length - 1 && (
                          <ArrowRight className="w-3 h-3 text-slate-300" />
                        )}
                      </div>
                    );
                  })}
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                  <span className="text-xs text-slate-400">
                    {workflow.steps.length} 个步骤
                  </span>
                  <span className={clsx(
                    'text-xs',
                    workflow.enabled ? 'text-emerald-600' : 'text-slate-400'
                  )}>
                    {workflow.enabled ? '已启用' : '已禁用'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 工作流编辑弹窗 */}
      <Modal
        open={showWorkflowModal}
        onClose={() => setShowWorkflowModal(false)}
        title={editingWorkflow ? '编辑工作流' : '新建工作流'}
        size="lg"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">工作流名称</label>
            <input
              type="text"
              value={workflowName}
              onChange={(e) => setWorkflowName(e.target.value)}
              placeholder="请输入工作流名称"
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">工作流描述</label>
            <textarea
              value={workflowDesc}
              onChange={(e) => setWorkflowDesc(e.target.value)}
              placeholder="请输入工作流描述"
              rows={2}
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 resize-none"
            />
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-sm font-medium text-slate-700">步骤编排</label>
              <Button
                variant="secondary"
                size="sm"
                leftIcon={<Plus className="w-3.5 h-3.5" />}
                onClick={addStep}
              >
                添加步骤
              </Button>
            </div>
            <div className="space-y-2">
              {workflowSteps.map((step, index) => {
                const tool = toolManager.getToolByName(step.toolName);
                return (
                  <div
                    key={step.id}
                    className="flex items-center gap-2 p-3 bg-slate-50 rounded-lg border border-slate-200"
                  >
                    <div className="flex flex-col gap-0.5">
                      <button
                        onClick={() => moveStep(index, index - 1)}
                        className="p-0.5 text-slate-400 hover:text-slate-600"
                        disabled={index === 0}
                      >
                        <ChevronRight className="w-3 h-3 -rotate-90" />
                      </button>
                      <button
                        onClick={() => moveStep(index, index + 1)}
                        className="p-0.5 text-slate-400 hover:text-slate-600"
                        disabled={index === workflowSteps.length - 1}
                      >
                        <ChevronRight className="w-3 h-3 rotate-90" />
                      </button>
                    </div>
                    <div className="w-6 h-6 rounded-full bg-primary-100 text-primary-600 text-xs font-medium flex items-center justify-center flex-shrink-0">
                      {index + 1}
                    </div>
                    <select
                      value={step.toolName}
                      onChange={(e) => updateStep(step.id, { toolName: e.target.value })}
                      className="flex-1 px-2 py-1.5 text-sm border border-slate-200 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 bg-white"
                    >
                      {tools.map(t => (
                        <option key={t.name} value={t.name}>{t.displayName}</option>
                      ))}
                    </select>
                    <button
                      onClick={() => removeStep(step.id)}
                      className="p-1.5 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                );
              })}
              {workflowSteps.length === 0 && (
                <div className="text-center py-8 text-slate-400 text-sm border-2 border-dashed border-slate-200 rounded-lg">
                  暂无步骤，点击上方按钮添加
                </div>
              )}
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={() => setShowWorkflowModal(false)}>
              取消
            </Button>
            <Button variant="primary" onClick={handleSaveWorkflow}>
              {editingWorkflow ? '保存修改' : '创建工作流'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default ToolsView;
