import { create } from 'zustand';
import type { MetricsResult, MetricDetail, MetricCategory } from '@/types';
import * as analyzeApi from '@/api/analyze';

interface MetricsState {
  taskId: number | null;
  loading: boolean;
  error: string | null;
  data: MetricsResult | null;
  selectedCategory: MetricCategory | null;
  metricDetail: MetricDetail | null;
  detailModalOpen: boolean;
  initialized: boolean;

  fetchMetrics: (taskId: number) => Promise<void>;
  setSelectedCategory: (category: MetricCategory | null) => void;
  openMetricDetail: (metricId: number) => Promise<void>;
  closeMetricDetail: () => void;
}

export const useMetricsStore = create<MetricsState>((set, get) => ({
  taskId: null,
  loading: false,
  error: null,
  data: null,
  selectedCategory: null,
  metricDetail: null,
  detailModalOpen: false,
  initialized: false,

  fetchMetrics: async (taskId: number) => {
    set({ loading: true, error: null });
    try {
      const result = await analyzeApi.getMetricsResult(taskId);
      set({
        taskId,
        data: result,
        loading: false,
        initialized: true,
      });
    } catch (error: any) {
      console.error('获取指标数据失败:', error);
      set({
        error: error.message || '获取指标数据失败',
        loading: false,
      });
    }
  },

  setSelectedCategory: (category) => {
    set({ selectedCategory: category });
  },

  openMetricDetail: async (metricId: number) => {
    const { data, taskId } = get();
    if (!data || !taskId) return;

    const metric = data.metrics.find((m) => m.metric_id === metricId);
    if (!metric) return;

    set({ detailModalOpen: true, loading: true, error: null });
    try {
      const detail = await analyzeApi.getMetricDetail(taskId, metric.metric_code);
      set({
        metricDetail: {
          ...detail,
          metric_id: metric.metric_id,
          metric_name: metric.metric_name,
          metric_category: metric.metric_category,
        },
        loading: false,
      });
    } catch (error: any) {
      console.error('获取指标详情失败:', error);
      set({
        error: error.message || '获取指标详情失败',
        loading: false,
        metricDetail: {
          metric_id: metric.metric_id,
          metric_code: metric.metric_code,
          metric_name: metric.metric_name,
          metric_category: metric.metric_category,
          metric_value: metric.metric_value,
          metric_unit: metric.metric_unit,
          display_value: metric.display_value,
          formula: '',
          description: '',
          trend_data: [],
        },
      });
    }
  },

  closeMetricDetail: () => {
    set({ detailModalOpen: false, metricDetail: null });
  },
}));
