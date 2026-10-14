import { useState, useEffect, useRef } from 'react';
import { Loader2, AlertCircle } from 'lucide-react';
import { useChatStore } from '@/stores/useChatStore';
import type { ToolCallInfoLite, ArticulationResultData } from '@/utils/articulation';
import { extractArticulationResult } from '@/utils/articulation';
import { getAuditResults } from '@/api/analyze';
import ArticulationResultView from './ArticulationResultView';

interface ArticulationResultProps {
  toolCalls?: ToolCallInfoLite[];
  content?: string;
  /** 是否是最后一条消息（流式输出中的最新消息） */
  isLast?: boolean;
}

/**
 * 勾稽校验结果展示容器组件
 *
 * 触发条件（满足其一即可）：
 * 1. tool_calls 中有 check_articulation 成功调用 → 所有消息都检查
 * 2. 消息内容含勾稽关键词 + 有 activeTaskId → 仅最后一条消息检查（避免历史消息重复请求）
 */
function ArticulationResult({ toolCalls, content, isLast }: ArticulationResultProps) {
  const activeTaskId = useChatStore((s) => s.activeTaskId);

  const [data, setData] = useState<ArticulationResultData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestedRef = useRef(false);
  const taskIdRef = useRef<number | null>(null);

  useEffect(() => {
    // 已经成功请求过，不再重复
    if (requestedRef.current && (data || error)) return;

    let shouldShow = false;
    let taskId: number | null = null;

    // 条件1：有 check_articulation 工具成功调用
    if (toolCalls && toolCalls.length > 0) {
      const articulationTool = toolCalls.find(
        (t) =>
          t.name === 'check_articulation' &&
          t.status === 'success' &&
          t.result
      );
      if (articulationTool?.result) {
        shouldShow = true;
        try {
          const p = JSON.parse(articulationTool.result);
          taskId = p.task_id || p.id || null;
        } catch {
          const match = articulationTool.result.match(/task_id["\s:]+(\d+)/i);
          if (match) taskId = parseInt(match[1], 10);
        }
      }
    }

    // 条件2：消息内容是勾稽校验结果 + 有 activeTaskId + 是最后一条消息
    if (!shouldShow && isLast && content && activeTaskId) {
      const text = content.slice(0, 300);
      const hasArticulationKeywords =
        (text.includes('勾稽') && (text.includes('校验') || text.includes('结果'))) ||
        (text.includes('通过项') && (text.includes('警告项') || text.includes('异常项')));
      if (hasArticulationKeywords) {
        shouldShow = true;
        taskId = activeTaskId;
      }
    }

    if (!shouldShow || !taskId) return;

    // 同一个 taskId 已经请求过，跳过
    if (requestedRef.current && taskIdRef.current === taskId) return;

    // 先尝试直接从 tool result 解析（如果完整）
    if (toolCalls) {
      const parsed = extractArticulationResult(toolCalls);
      if (parsed && parsed.rules.length > 0 && parsed.summary.total > 0) {
        setData(parsed);
        requestedRef.current = true;
        taskIdRef.current = taskId;
        return;
      }
    }

    // 通过 API 获取完整勾稽结果
    requestedRef.current = true;
    taskIdRef.current = taskId;
    setLoading(true);
    setError(null);

    getAuditResults(taskId)
      .then((res) => {
        if (res && res.results && res.results.length > 0) {
          const total = res.summary?.total_rules || res.results.length;
          const passed = res.summary?.passed || 0;
          const warning = res.summary?.warning || 0;
          const failed = res.summary?.failed || 0;

          const mapped: ArticulationResultData = {
            summary: {
              total,
              passed,
              warning,
              failed,
              passRate: total > 0 ? (passed / total) * 100 : 0,
              blocking: 0,
              success: true,
            },
            rules: res.results.map((a: any) => ({
              id: String(a.audit_id),
              code: a.rule_code,
              name: a.rule_name,
              category: a.rule_category,
              status: a.check_status,
              severity: mapApiSeverity(a.severity_level, a.check_status),
              expectedValue: a.expected_value ?? null,
              actualValue: a.actual_value ?? null,
              deviationAmount: a.deviation_amount ?? 0,
              deviationRate: a.deviation_rate ?? 0,
              formula: a.check_formula || '',
              isBlocking: false,
              conclusion: a.analysis_conclusion || '',
              suggestion: a.suggestion || '',
            })),
          };
          setData(mapped);
        } else {
          setError('暂无勾稽校验数据');
        }
      })
      .catch((err) => {
        setError(err?.message || '加载勾稽数据失败');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [toolCalls, content, activeTaskId, isLast, data, error]);

  if (loading) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-4 flex items-center gap-2 text-sm text-slate-500">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>加载勾稽校验结果...</span>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2">
        <AlertCircle className="w-4 h-4 text-amber-500 flex-shrink-0 mt-0.5" />
        <div className="text-xs text-amber-700">
          <p className="font-medium">勾稽结果加载提示</p>
          <p className="opacity-80 mt-0.5">{error}</p>
        </div>
      </div>
    );
  }

  if (data) {
    return <ArticulationResultView result={data} />;
  }

  return null;
}

function mapApiSeverity(
  apiSeverity: string,
  status: string
): 'severe' | 'medium' | 'mild' | 'passed' {
  if (status === 'passed') return 'passed';
  if (status === 'failed') return 'severe';
  switch (apiSeverity) {
    case 'high':
    case 'severe':
      return 'severe';
    case 'medium':
      return 'medium';
    case 'low':
    case 'mild':
      return 'mild';
    case 'info':
      return 'passed';
    default:
      return 'medium';
  }
}

export default ArticulationResult;
