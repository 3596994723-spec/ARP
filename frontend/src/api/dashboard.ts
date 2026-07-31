import { get } from './index';

export interface StatsCards {
  total_tasks: number;
  completed_tasks: number;
  processing_tasks: number;
  failed_tasks: number;
  total_reports: number;
  total_conflicts: number;
}

export interface RiskDistributionItem {
  name: string;
  value: number;
  color: string;
}

export interface RiskDistribution {
  healthy: number;
  warning: number;
  critical: number;
  items: RiskDistributionItem[];
}

export interface TrendDataItem {
  date: string;
  tasks_created: number;
  tasks_completed: number;
  reports_generated: number;
}

export interface DashboardRecentTask {
  id: number;
  task_name: string;
  status: string;
  created_at: string;
  report_generated: boolean;
  conflict_count: number;
}

export interface DashboardStats {
  stats_cards: StatsCards;
  risk_distribution: RiskDistribution;
  trend_data: TrendDataItem[];
  recent_tasks: DashboardRecentTask[];
}

export const getDashboardStats = () => {
  return get<DashboardStats>('/dashboard/stats');
};
