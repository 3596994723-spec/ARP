import { create } from 'zustand';
import type {
  RiskReportOverview,
  RiskReportDetail,
  RiskCategoryCode,
} from '@/types';
import {
  mockRiskReportOverview,
  mockRiskReportDetail,
} from '@/mock/data/riskReportData';

interface RiskReportState {
  // 概览数据
  overview: RiskReportOverview | null;
  overviewLoading: boolean;

  // 详情数据
  detail: RiskReportDetail | null;
  detailLoading: boolean;

  // 当前选中项
  activeCategory: RiskCategoryCode | null;
  activeSubCategory: string | null;
  activeItemId: number | null;

  // Actions
  fetchOverview: (reportId?: number) => Promise<void>;
  fetchDetail: (reportId?: number) => Promise<void>;
  setActiveCategory: (code: RiskCategoryCode) => void;
  setActiveSubCategory: (code: string) => void;
  setActiveItemId: (id: number) => void;
  refreshReport: () => Promise<void>;
}

export const useRiskReportStore = create<RiskReportState>((set, get) => ({
  overview: mockRiskReportOverview,
  overviewLoading: false,

  detail: mockRiskReportDetail,
  detailLoading: false,

  activeCategory: 'indicator',
  activeSubCategory: 'profitability',
  activeItemId: 1,

  fetchOverview: async (reportId) => {
    set({ overviewLoading: true });
    await new Promise((resolve) => setTimeout(resolve, 400));
    set({ overview: mockRiskReportOverview, overviewLoading: false });
  },

  fetchDetail: async (reportId) => {
    set({ detailLoading: true });
    await new Promise((resolve) => setTimeout(resolve, 500));
    set({ detail: mockRiskReportDetail, detailLoading: false });
  },

  setActiveCategory: (code) => {
    const { detail } = get();
    if (!detail) return;

    const category = detail.categories.find((c) => c.category_code === code);
    const firstSub = category?.sub_categories?.[0];
    const firstItem = firstSub?.items?.[0];

    set({
      activeCategory: code,
      activeSubCategory: firstSub?.sub_code || null,
      activeItemId: firstItem?.item_id || null,
    });
  },

  setActiveSubCategory: (code) => {
    const { detail, activeCategory } = get();
    if (!detail || !activeCategory) return;

    const category = detail.categories.find(
      (c) => c.category_code === activeCategory
    );
    const subCategory = category?.sub_categories.find((s) => s.sub_code === code);
    const firstItem = subCategory?.items?.[0];

    set({
      activeSubCategory: code,
      activeItemId: firstItem?.item_id || null,
    });
  },

  setActiveItemId: (id) => {
    set({ activeItemId: id });
  },

  refreshReport: async () => {
    await Promise.all([get().fetchOverview(), get().fetchDetail()]);
  },
}));
