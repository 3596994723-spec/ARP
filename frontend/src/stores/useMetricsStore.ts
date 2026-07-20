import { create } from 'zustand';
import type { MetricsResult, MetricDetail, MetricCategory } from '@/types';
import { mockMetricsResult, mockMetricDetail } from '@/mock/data/metricsData';

interface MetricsState {
  taskId: number | null;
  loading: boolean;
  data: MetricsResult | null;
  selectedCategory: MetricCategory | null;
  metricDetail: MetricDetail | null;
  detailModalOpen: boolean;
  
  // Actions
  fetchMetrics: (taskId: number) => Promise<void>;
  setSelectedCategory: (category: MetricCategory | null) => void;
  openMetricDetail: (metricId: number) => void;
  closeMetricDetail: () => void;
}

export const useMetricsStore = create<MetricsState>((set) => ({
  taskId: 123,
  loading: false,
  data: mockMetricsResult,
  selectedCategory: null,
  metricDetail: null,
  detailModalOpen: false,
  
  fetchMetrics: async (taskId: number) => {
    set({ loading: true });
    // 模拟加载
    await new Promise((resolve) => setTimeout(resolve, 500));
    set({ taskId, data: mockMetricsResult, loading: false });
  },
  
  setSelectedCategory: (category) => {
    set({ selectedCategory: category });
  },
  
  openMetricDetail: (metricId: number) => {
    // 找到对应的指标
    const metric = mockMetricsResult.metrics.find((m) => m.metric_id === metricId);
    if (metric) {
      set({
        metricDetail: {
          ...mockMetricDetail,
          metric_id: metric.metric_id,
          metric_code: metric.metric_code,
          metric_name: metric.metric_name,
          metric_category: metric.metric_category,
          metric_value: metric.metric_value,
          metric_unit: metric.metric_unit,
          display_value: metric.display_value,
        },
        detailModalOpen: true,
      });
    }
  },
  
  closeMetricDetail: () => {
    set({ detailModalOpen: false, metricDetail: null });
  },
}));
