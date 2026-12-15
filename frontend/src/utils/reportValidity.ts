import type { CountsSource, ReportValidityStatus } from '@/types';

export type ValidityTone = 'success' | 'warning' | 'neutral';

export interface ValidityMeta {
  status: ReportValidityStatus;
  label: string;
  tone: ValidityTone;
}

/**
 * 报告有效性展示信息
 * 仅依据 validity_status / is_current（read_only 由调用方单独展示），
 * 不使用 counts_source，避免当前有效报告被误标为历史/失效
 * - pending_confirmation：待确认且已失效
 * - superseded：历史版本
 * - is_current=false：历史版本
 */
export function getValidityMeta(
  validity?: ReportValidityStatus,
  isCurrent?: boolean
): ValidityMeta | null {
  if (validity === 'superseded') {
    return { status: 'superseded', label: '历史版本', tone: 'neutral' };
  }
  if (validity === 'pending_confirmation') {
    return { status: 'pending_confirmation', label: '待确认（已失效）', tone: 'warning' };
  }
  if (isCurrent === false) {
    return { status: 'superseded', label: '历史版本', tone: 'neutral' };
  }
  return null;
}

/**
 * 指标/冲突数展示：unavailable 或缺失时显示 "—"，不使用固定数值兜底
 */
export function formatCountValue(value: number | null | undefined, countsSource?: CountsSource): string {
  if (countsSource === 'unavailable') return '—';
  if (value === null || value === undefined) return '—';
  return String(value);
}

/** 指标是否为历史快照数据 */
export function isSnapshotCounts(countsSource?: CountsSource): boolean {
  return countsSource === 'snapshot';
}
