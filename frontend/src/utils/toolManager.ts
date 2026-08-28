export interface ToolParam {
  name: string;
  type: 'string' | 'number' | 'boolean' | 'object' | 'array';
  description: string;
  required: boolean;
  default?: any;
  enum?: string[];
}

export interface ToolDefinition {
  name: string;
  displayName: string;
  description: string;
  category: string;
  icon?: string;
  params: ToolParam[];
  enabled: boolean;
  usageCount?: number;
  lastUsed?: string;
}

export interface ToolExecutionResult {
  success: boolean;
  data?: any;
  error?: string;
  duration?: number;
}

export interface ToolWorkflowStep {
  id: string;
  toolName: string;
  params: Record<string, any>;
  condition?: string;
  outputKey?: string;
}

export interface ToolWorkflow {
  id: string;
  name: string;
  description: string;
  steps: ToolWorkflowStep[];
  enabled: boolean;
  createdAt: string;
}

const defaultTools: ToolDefinition[] = [
  {
    name: 'parse_statement',
    displayName: '解析财务报表',
    description: '解析上传的财务报表文件，提取结构化数据',
    category: '报表处理',
    icon: 'file-text',
    params: [
      { name: 'file_id', type: 'string', description: '文件ID', required: true },
      { name: 'statement_type', type: 'string', description: '报表类型', required: false, enum: ['资产负债表', '利润表', '现金流量表', '自动识别'] },
    ],
    enabled: true,
    usageCount: 128,
    lastUsed: '2024-01-15T10:30:00Z',
  },
  {
    name: 'calculate_metrics',
    displayName: '计算财务指标',
    description: '根据财务数据计算各类财务分析指标',
    category: '指标计算',
    icon: 'calculator',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
      { name: 'metric_types', type: 'array', description: '指标类型列表', required: false },
    ],
    enabled: true,
    usageCount: 256,
    lastUsed: '2024-01-15T11:00:00Z',
  },
  {
    name: 'check_articulation',
    displayName: '勾稽关系校验',
    description: '校验财务报表之间的勾稽关系是否正确',
    category: '数据校验',
    icon: 'check-circle',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
      { name: 'strict_mode', type: 'boolean', description: '严格模式', required: false, default: false },
    ],
    enabled: true,
    usageCount: 96,
    lastUsed: '2024-01-14T16:20:00Z',
  },
  {
    name: 'generate_report',
    displayName: '生成分析报告',
    description: '自动生成财务分析报告文档',
    category: '报告生成',
    icon: 'file-bar-chart',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
      { name: 'report_type', type: 'string', description: '报告类型', required: false, enum: ['标准报告', '简化报告', '详细报告'] },
      { name: 'template_id', type: 'string', description: '模板ID', required: false },
    ],
    enabled: true,
    usageCount: 64,
    lastUsed: '2024-01-15T09:15:00Z',
  },
  {
    name: 'get_task_progress',
    displayName: '获取任务进度',
    description: '查询当前任务的执行进度和状态',
    category: '任务管理',
    icon: 'loader',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
    ],
    enabled: true,
    usageCount: 512,
    lastUsed: '2024-01-15T14:00:00Z',
  },
  {
    name: 'get_financial_metrics',
    displayName: '查询财务指标',
    description: '查询已计算的财务指标详情',
    category: '指标计算',
    icon: 'trending-up',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
      { name: 'metric_name', type: 'string', description: '指标名称', required: false },
    ],
    enabled: true,
    usageCount: 180,
    lastUsed: '2024-01-15T13:45:00Z',
  },
  {
    name: 'get_conflict_list',
    displayName: '获取勾稽冲突',
    description: '获取勾稽关系校验发现的冲突列表',
    category: '数据校验',
    icon: 'alert-triangle',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
      { name: 'severity', type: 'string', description: '严重程度过滤', required: false, enum: ['高', '中', '低', '全部'] },
    ],
    enabled: true,
    usageCount: 72,
    lastUsed: '2024-01-14T17:30:00Z',
  },
  {
    name: 'get_report_preview',
    displayName: '获取报告预览',
    description: '获取生成的报告预览内容',
    category: '报告生成',
    icon: 'eye',
    params: [
      { name: 'task_id', type: 'number', description: '任务ID', required: true },
      { name: 'format', type: 'string', description: '预览格式', required: false, enum: ['markdown', 'html', 'text'] },
    ],
    enabled: true,
    usageCount: 45,
    lastUsed: '2024-01-15T10:00:00Z',
  },
  {
    name: 'knowledge_search',
    displayName: '知识库搜索',
    description: '在知识库中搜索相关文档和信息',
    category: '知识检索',
    icon: 'search',
    params: [
      { name: 'query', type: 'string', description: '搜索查询', required: true },
      { name: 'top_k', type: 'number', description: '返回结果数量', required: false, default: 5 },
      { name: 'knowledge_base', type: 'string', description: '知识库名称', required: false },
    ],
    enabled: true,
    usageCount: 200,
    lastUsed: '2024-01-15T12:00:00Z',
  },
];

const defaultWorkflows: ToolWorkflow[] = [
  {
    id: 'wf-1',
    name: '完整财务分析流程',
    description: '上传报表→计算指标→勾稽校验→生成报告',
    steps: [
      { id: 'step-1', toolName: 'parse_statement', params: {}, outputKey: 'parseResult' },
      { id: 'step-2', toolName: 'calculate_metrics', params: {}, outputKey: 'metricsResult' },
      { id: 'step-3', toolName: 'check_articulation', params: {}, outputKey: 'conflictResult' },
      { id: 'step-4', toolName: 'generate_report', params: {}, outputKey: 'reportResult' },
    ],
    enabled: true,
    createdAt: '2024-01-01T00:00:00Z',
  },
  {
    id: 'wf-2',
    name: '快速数据校验',
    description: '快速检查报表数据质量',
    steps: [
      { id: 'step-1', toolName: 'parse_statement', params: {}, outputKey: 'parseResult' },
      { id: 'step-2', toolName: 'check_articulation', params: { strict_mode: true }, outputKey: 'conflictResult' },
    ],
    enabled: true,
    createdAt: '2024-01-05T00:00:00Z',
  },
];

class ToolManager {
  private tools: ToolDefinition[] = defaultTools;
  private workflows: ToolWorkflow[] = defaultWorkflows;

  getAllTools(): ToolDefinition[] {
    return [...this.tools];
  }

  getToolByName(name: string): ToolDefinition | undefined {
    return this.tools.find(t => t.name === name);
  }

  getToolsByCategory(category: string): ToolDefinition[] {
    return this.tools.filter(t => t.category === category);
  }

  getCategories(): string[] {
    return [...new Set(this.tools.map(t => t.category))];
  }

  toggleTool(name: string, enabled: boolean): boolean {
    const tool = this.tools.find(t => t.name === name);
    if (tool) {
      tool.enabled = enabled;
      return true;
    }
    return false;
  }

  validateToolParams(toolName: string, params: Record<string, any>): { valid: boolean; errors: string[] } {
    const tool = this.getToolByName(toolName);
    if (!tool) {
      return { valid: false, errors: [`工具 ${toolName} 不存在`] };
    }

    const errors: string[] = [];

    for (const param of tool.params) {
      const value = params[param.name];

      if (param.required && (value === undefined || value === null || value === '')) {
        errors.push(`参数 ${param.name} 是必填项`);
        continue;
      }

      if (value === undefined || value === null) continue;

      switch (param.type) {
        case 'number':
          if (typeof value !== 'number' && isNaN(Number(value))) {
            errors.push(`参数 ${param.name} 必须是数字类型`);
          }
          break;
        case 'boolean':
          if (typeof value !== 'boolean') {
            errors.push(`参数 ${param.name} 必须是布尔类型`);
          }
          break;
        case 'array':
          if (!Array.isArray(value)) {
            errors.push(`参数 ${param.name} 必须是数组类型`);
          }
          break;
        case 'string':
          if (typeof value !== 'string') {
            errors.push(`参数 ${param.name} 必须是字符串类型`);
          } else if (param.enum && !param.enum.includes(value)) {
            errors.push(`参数 ${param.name} 的值必须是 ${param.enum.join('、')} 之一`);
          }
          break;
      }
    }

    const validParamNames = tool.params.map(p => p.name);
    const unknownParams = Object.keys(params).filter(p => !validParamNames.includes(p));
    if (unknownParams.length > 0) {
      errors.push(`未知参数: ${unknownParams.join('、')}`);
    }

    return { valid: errors.length === 0, errors };
  }

  getAllWorkflows(): ToolWorkflow[] {
    return [...this.workflows];
  }

  getWorkflowById(id: string): ToolWorkflow | undefined {
    return this.workflows.find(w => w.id === id);
  }

  createWorkflow(name: string, description: string, steps: ToolWorkflowStep[]): ToolWorkflow {
    const newWorkflow: ToolWorkflow = {
      id: `wf-${Date.now()}`,
      name,
      description,
      steps,
      enabled: true,
      createdAt: new Date().toISOString(),
    };
    this.workflows.push(newWorkflow);
    return newWorkflow;
  }

  deleteWorkflow(id: string): boolean {
    const index = this.workflows.findIndex(w => w.id === id);
    if (index > -1) {
      this.workflows.splice(index, 1);
      return true;
    }
    return false;
  }

  toggleWorkflow(id: string, enabled: boolean): boolean {
    const workflow = this.workflows.find(w => w.id === id);
    if (workflow) {
      workflow.enabled = enabled;
      return true;
    }
    return false;
  }
}

export const toolManager = new ToolManager();
export default toolManager;
