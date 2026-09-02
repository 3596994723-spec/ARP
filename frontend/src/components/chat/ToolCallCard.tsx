import React, { useState } from 'react';
import { ChevronDown, ChevronRight, Loader2, CheckCircle2, XCircle, Sparkles } from 'lucide-react';

// 工具名称映射（显示中文名称）
const toolDisplayName: Record<string, string> = {
  parse_statement: '解析财务报表',
  calculate_metrics: '计算财务指标',
  check_articulation: '勾稽关系校验',
  generate_report: '生成分析报告',
  get_task_progress: '获取任务进度',
  get_financial_metrics: '查询财务指标详情',
  get_conflict_list: '获取勾稽冲突列表',
  get_report_preview: '获取报告预览',
};

export interface ToolCallInfo {
  name: string;
  status: 'pending' | 'running' | 'success' | 'failed';
  params?: Record<string, any>;
  result?: string;
  error?: string;
}

interface ToolCallCardProps {
  toolName: string;
  status: 'pending' | 'running' | 'success' | 'failed';
  params?: Record<string, any>;
  result?: string;
  error?: string;
  defaultExpanded?: boolean;
}

export const ToolCallCard: React.FC<ToolCallCardProps> = ({
  toolName,
  status,
  params,
  result,
  error,
  defaultExpanded = false,
}) => {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const displayName = toolDisplayName[toolName] || toolName;

  const statusConfig = {
    pending: {
      icon: Sparkles,
      color: 'text-gray-400',
      spin: false,
      bg: 'bg-gray-50',
      border: 'border-gray-200',
    },
    running: {
      icon: Loader2,
      color: 'text-blue-500',
      spin: true,
      bg: 'bg-blue-50',
      border: 'border-blue-200',
    },
    success: {
      icon: CheckCircle2,
      color: 'text-green-500',
      spin: false,
      bg: 'bg-green-50',
      border: 'border-green-200',
    },
    failed: {
      icon: XCircle,
      color: 'text-red-500',
      spin: false,
      bg: 'bg-red-50',
      border: 'border-red-200',
    },
  };

  const config = statusConfig[status];
  const Icon = config.icon;

  const statusText = {
    pending: '准备调用',
    running: '正在调用',
    success: '调用完成',
    failed: '调用失败',
  };

  return (
    <div
      className={`my-2 rounded-lg border ${config.bg} ${config.border} overflow-hidden max-w-md`}
    >
      <div
        className="flex items-center gap-2 px-3 py-2 cursor-pointer hover:bg-black/5 transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <Icon className={`w-4 h-4 ${config.color} ${config.spin ? 'animate-spin' : ''} flex-shrink-0`} />
        <div className="flex items-center gap-1.5 flex-1 min-w-0">
          <span className="text-sm font-medium text-gray-700 truncate">
            {statusText[status]}：{displayName}
          </span>
          {/* MCP协议标识 */}
          <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-slate-100 text-[10px] font-medium text-slate-500 flex-shrink-0">
            <svg viewBox="0 0 24 24" className="w-2.5 h-2.5" fill="currentColor">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            MCP
          </span>
        </div>
        {expanded ? (
          <ChevronDown className="w-4 h-4 text-gray-400 flex-shrink-0" />
        ) : (
          <ChevronRight className="w-4 h-4 text-gray-400 flex-shrink-0" />
        )}
      </div>

      {expanded && (
        <div className="px-3 pb-3 space-y-2 border-t border-gray-200/50 pt-2">
          {params && Object.keys(params).length > 0 && (
            <div>
              <div className="text-xs text-gray-500 mb-1 font-medium">参数</div>
              <pre className="text-xs bg-white p-2 rounded border border-gray-200 overflow-x-auto max-h-32">
                {JSON.stringify(params, null, 2)}
              </pre>
            </div>
          )}

          {result && (
            <div>
              <div className="text-xs text-gray-500 mb-1 font-medium">结果</div>
              <pre className="text-xs bg-white p-2 rounded border border-gray-200 overflow-x-auto max-h-40 text-gray-600">
                {result.length > 800 ? result.slice(0, 800) + '...' : result}
              </pre>
            </div>
          )}

          {error && (
            <div>
              <div className="text-xs text-red-500 mb-1 font-medium">错误</div>
              <div className="text-xs bg-red-50 p-2 rounded border border-red-200 text-red-600">
                {error}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

// 工具调用列表组件
interface ToolCallListProps {
  tools: ToolCallInfo[];
}

export const ToolCallList: React.FC<ToolCallListProps> = ({ tools }) => {
  if (!tools || tools.length === 0) return null;

  // 找到第一个已完成（成功或失败）的工具调用，默认展开它
  const firstCompletedIndex = tools.findIndex(
    (t) => t.status === 'success' || t.status === 'failed'
  );

  return (
    <div className="space-y-1">
      {tools.map((tool, index) => (
        <ToolCallCard
          key={`${tool.name}-${index}`}
          toolName={tool.name}
          status={tool.status}
          params={tool.params}
          result={tool.result}
          error={tool.error}
          defaultExpanded={index === firstCompletedIndex}
        />
      ))}
    </div>
  );
};

export default ToolCallCard;
