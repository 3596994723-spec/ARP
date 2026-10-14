import { XCircle, AlertTriangle, Info, CheckCircle2 } from 'lucide-react';

/**
 * 后端勾稽校验工具返回的原始结构
 * （来自 articulation_checker.py 的 ArticulationResult + ArticulationCheckResult）
 */
export interface RawArticulationResult {
  checks: RawArticulationCheck[];
  total_checked: number;
  passed_count: number;
  warning_count: number;
  failed_count: number;
  pass_rate: number;
  conflicts: Array<Record<string, any>>;
  success: boolean;
  error_message?: string;
}

export interface RawArticulationCheck {
  check_code: string;
  check_name: string;
  check_category: string;
  status: 'passed' | 'warning' | 'failed' | 'pending';
  severity: 'high' | 'medium' | 'low';
  expected_value: number | null;
  actual_value: number | null;
  difference: number | null;
  difference_ratio: number | null;
  threshold_value: number;
  check_formula: string;
  is_blocking: boolean;
  message: string;
  source_items_a: string[];
  source_items_b: string[];
  suggestion: string;
}

/** 前端统一的严重等级 */
export type SeverityLevel = 'severe' | 'medium' | 'mild' | 'passed';

/** 前端统一的单条规则结果 */
export interface ArticulationRuleItem {
  id: string;
  code: string;
  name: string;
  category: string;
  status: 'passed' | 'warning' | 'failed';
  severity: SeverityLevel;
  expectedValue: number | null;
  actualValue: number | null;
  deviationAmount: number;
  deviationRate: number;
  formula: string;
  isBlocking: boolean;
  conclusion: string;
  suggestion: string;
}

/** 前端统一的汇总 */
export interface ArticulationSummaryData {
  total: number;
  passed: number;
  warning: number;
  failed: number;
  passRate: number;
  blocking: number;
  success: boolean;
  errorMessage?: string;
}

/** 前端统一的完整结果 */
export interface ArticulationResultData {
  summary: ArticulationSummaryData;
  rules: ArticulationRuleItem[];
}

/**
 * 工具调用信息类型（与 ToolCallCard 中一致的最小子集）
 */
export interface ToolCallInfoLite {
  name: string;
  status: 'pending' | 'running' | 'success' | 'failed';
  result?: string;
  error?: string;
}

/**
 * 从 tool_calls 中提取勾稽校验结果
 * 找到 name === 'check_articulation' 且 status === 'success' 的工具调用，
 * 尝试将其 result 解析为后端 RawArticulationResult 结构，
 * 然后映射为前端统一的 ArticulationResultData。
 * 解析失败或找不到时返回 null（静默降级）。
 */
export function extractArticulationResult(
  toolCalls?: ToolCallInfoLite[]
): ArticulationResultData | null {
  if (!toolCalls || toolCalls.length === 0) return null;

  const articulationTool = toolCalls.find(
    (t) =>
      t.name === 'check_articulation' &&
      t.status === 'success' &&
      t.result
  );

  if (!articulationTool?.result) return null;

  try {
    const raw = JSON.parse(articulationTool.result) as RawArticulationResult;

    // 类型守卫：检查核心字段
    if (!raw || typeof raw !== 'object') return null;
    if (!Array.isArray(raw.checks)) return null;
    if (typeof raw.total_checked !== 'number') return null;

    return mapRawToFrontend(raw);
  } catch {
    return null;
  }
}

/**
 * 将后端原始结构映射为前端统一结构
 */
function mapRawToFrontend(raw: RawArticulationResult): ArticulationResultData {
  const rules: ArticulationRuleItem[] = raw.checks.map((c, idx) => ({
    id: `${c.check_code}-${idx}`,
    code: c.check_code,
    name: c.check_name,
    category: c.check_category,
    status: c.status === 'pending' ? 'warning' : (c.status as 'passed' | 'warning' | 'failed'),
    severity: mapSeverity(c.severity, c.status),
    expectedValue: c.expected_value ?? null,
    actualValue: c.actual_value ?? null,
    deviationAmount: c.difference ?? 0,
    deviationRate: c.difference_ratio ?? 0,
    formula: c.check_formula || '',
    isBlocking: c.is_blocking ?? false,
    conclusion: c.message || '',
    suggestion: c.suggestion || '',
  }));

  const blocking = raw.checks.filter((c) => c.is_blocking).length;

  return {
    summary: {
      total: raw.total_checked,
      passed: raw.passed_count,
      warning: raw.warning_count,
      failed: raw.failed_count,
      passRate: raw.pass_rate,
      blocking,
      success: raw.success,
      errorMessage: raw.error_message,
    },
    rules,
  };
}

/**
 * 后端 severity (high/medium/low) + status → 前端 severity (severe/medium/mild/passed)
 */
function mapSeverity(
  backendSeverity: string,
  status: string
): SeverityLevel {
  if (status === 'passed') return 'passed';
  if (status === 'failed') return 'severe';
  // warning 状态，按严重程度映射
  switch (backendSeverity) {
    case 'high':
      return 'severe';
    case 'medium':
      return 'medium';
    case 'low':
      return 'mild';
    default:
      return 'medium';
  }
}

/**
 * 按状态分组规则结果
 */
export function groupRulesByStatus(rules: ArticulationRuleItem[]): {
  passed: ArticulationRuleItem[];
  warnings: ArticulationRuleItem[];
} {
  const passed: ArticulationRuleItem[] = [];
  const warnings: ArticulationRuleItem[] = [];

  for (const rule of rules) {
    if (rule.status === 'passed') {
      passed.push(rule);
    } else {
      warnings.push(rule);
    }
  }

  return { passed, warnings };
}

/** 严重程度权重 */
const SEVERITY_WEIGHT: Record<SeverityLevel, number> = {
  severe: 4,
  medium: 3,
  mild: 2,
  passed: 1,
};

/**
 * 按严重程度从高到低排序
 */
export function sortRulesBySeverity(rules: ArticulationRuleItem[]): ArticulationRuleItem[] {
  return [...rules].sort((a, b) => {
    const wa = SEVERITY_WEIGHT[a.severity] ?? 0;
    const wb = SEVERITY_WEIGHT[b.severity] ?? 0;
    return wb - wa;
  });
}

/** 严重等级前端视觉配置（与 ConflictCard 语义一致） */
export const SEVERITY_CONFIG = {
  severe: {
    icon: XCircle,
    color: 'text-red-500',
    bg: 'bg-red-50',
    border: 'border-red-200',
    label: '严重',
    badgeVariant: 'danger' as const,
  },
  medium: {
    icon: AlertTriangle,
    color: 'text-amber-500',
    bg: 'bg-amber-50',
    border: 'border-amber-200',
    label: '中等',
    badgeVariant: 'warning' as const,
  },
  mild: {
    icon: Info,
    color: 'text-blue-500',
    bg: 'bg-blue-50',
    border: 'border-blue-200',
    label: '轻微',
    badgeVariant: 'info' as const,
  },
  passed: {
    icon: CheckCircle2,
    color: 'text-emerald-500',
    bg: 'bg-emerald-50',
    border: 'border-emerald-200',
    label: '通过',
    badgeVariant: 'success' as const,
  },
} as const;

/** 根据严重等级获取配置 */
export function getSeverityConfig(level: SeverityLevel) {
  return SEVERITY_CONFIG[level] || SEVERITY_CONFIG.medium;
}

/** 状态显示文本 */
export function getStatusLabel(status: 'passed' | 'warning' | 'failed'): string {
  const map = { passed: '通过', warning: '警告', failed: '失败' };
  return map[status] || status;
}
