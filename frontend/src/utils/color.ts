import type { EvaluationLevel, AuditStatus, SeverityLevel } from '@/types';

// 评价等级颜色映射
export const levelColors: Record<EvaluationLevel, { bg: string; text: string; border: string; dot: string }> = {
  excellent: { bg: 'bg-emerald-50', text: 'text-emerald-700', border: 'border-emerald-200', dot: 'bg-emerald-500' },
  good: { bg: 'bg-green-50', text: 'text-green-700', border: 'border-green-200', dot: 'bg-green-500' },
  normal: { bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200', dot: 'bg-amber-500' },
  warning: { bg: 'bg-orange-50', text: 'text-orange-700', border: 'border-orange-200', dot: 'bg-orange-500' },
  danger: { bg: 'bg-red-50', text: 'text-red-700', border: 'border-red-200', dot: 'bg-red-500' },
  unknown: { bg: 'bg-slate-50', text: 'text-slate-600', border: 'border-slate-200', dot: 'bg-slate-400' },
};

// 评价等级中文名称
export const levelLabels: Record<EvaluationLevel, string> = {
  excellent: '优秀',
  good: '良好',
  normal: '一般',
  warning: '警告',
  danger: '危险',
  unknown: '无法评价',
};

// 勾稽校验状态颜色
export const auditStatusColors: Record<AuditStatus, { bg: string; text: string; border: string; icon: string }> = {
  passed: { bg: 'bg-emerald-50', text: 'text-emerald-700', border: 'border-emerald-200', icon: '✓' },
  warning: { bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200', icon: '⚠' },
  failed: { bg: 'bg-red-50', text: 'text-red-700', border: 'border-red-200', icon: '✗' },
  skipped: { bg: 'bg-slate-50', text: 'text-slate-500', border: 'border-slate-200', icon: '—' },
};

// 严重程度颜色
export const severityColors: Record<SeverityLevel, { bg: string; text: string; dot: string }> = {
  severe: { bg: 'bg-red-50', text: 'text-red-700', dot: 'bg-red-500' },
  medium: { bg: 'bg-amber-50', text: 'text-amber-700', dot: 'bg-amber-500' },
  mild: { bg: 'bg-green-50', text: 'text-green-700', dot: 'bg-green-500' },
  info: { bg: 'bg-blue-50', text: 'text-blue-700', dot: 'bg-blue-500' },
};

// 严重程度标签
export const severityLabels: Record<SeverityLevel, string> = {
  severe: '严重',
  medium: '中等',
  mild: '轻微',
  info: '信息',
};

// 获取渐变颜色（用于图表）
export function getChartGradient(color1: string, color2: string): (string | number)[][] {
  return [
    [0, color1],
    [1, color2],
  ];
}

// 主色板
export const primaryChartColors = [
  '#0ea5e9', // primary-500
  '#06b6d4', // accent-500
  '#10b981', // success
  '#f59e0b', // warning
  '#ef4444', // danger
  '#8b5cf6', // violet
  '#ec4899', // pink
  '#f97316', // orange
];

// 默认主题颜色配置
const defaultExportedColors = {
  primary: '#0ea5e9',
  secondary: '#06b6d4',
  success: '#10b981',
  warning: '#f59e0b',
  danger: '#ef4444',
  info: '#3b82f6',
  background: '#ffffff',
  surface: '#f8fafc',
  text: '#0f172a',
  textSecondary: '#64748b',
  border: '#e2e8f0',
};

export interface ThemeColors {
  primary?: string;
  secondary?: string;
  success?: string;
  warning?: string;
  danger?: string;
  info?: string;
  background?: string;
  surface?: string;
  text?: string;
  textSecondary?: string;
  border?: string;
  [key: string]: string | undefined;
}

export interface ThemeConfig {
  exportedColors?: ThemeColors;
  [key: string]: any;
}

export function getThemeColors(themeConfig?: ThemeConfig | null): ThemeColors {
  // 更完善的空值保护：检查 null、undefined、非对象类型、以及数组（typeof array 也是 'object'）
  if (themeConfig == null || typeof themeConfig !== 'object' || Array.isArray(themeConfig)) {
    return { ...defaultExportedColors };
  }

  try {
    // 安全地获取 exportedColors，避免使用解构可能导致的问题
    const exportedColors = themeConfig?.exportedColors;
    
    // 同样对 exportedColors 做完善的空值保护
    if (exportedColors == null || typeof exportedColors !== 'object' || Array.isArray(exportedColors)) {
      return { ...defaultExportedColors };
    }

    // 过滤掉无效的值（undefined、null、非字符串）
    const validColors: ThemeColors = {};
    Object.keys(exportedColors).forEach((key) => {
      const value = exportedColors[key];
      if (typeof value === 'string' && value.trim() !== '') {
        validColors[key] = value;
      }
    });

    return {
      ...defaultExportedColors,
      ...validColors,
    };
  } catch (error) {
    console.warn('[getThemeColors] 解析主题配置出错:', error);
    // 出错时返回默认值，确保不会导致页面崩溃
    try {
      return { ...defaultExportedColors };
    } catch {
      // 终极兜底：直接返回一个新对象
      return {
        primary: '#0ea5e9',
        secondary: '#06b6d4',
        success: '#10b981',
        warning: '#f59e0b',
        danger: '#ef4444',
        info: '#3b82f6',
        background: '#ffffff',
        surface: '#f8fafc',
        text: '#0f172a',
        textSecondary: '#64748b',
        border: '#e2e8f0',
      };
    }
  }
}
