import { create } from 'zustand';
import type {
  RiskReportOverview,
  RiskReportDetail,
  RiskCategoryCode,
  RiskReportItem,
} from '@/types';
import * as riskApi from '@/api/risk';

interface RiskReportState {
  riskReportList: RiskReportItem[];
  listLoading: boolean;
  listTotal: number;
  listSearchKeyword: string;
  listStatusFilter: string;
  listError: string | null;

  overview: RiskReportOverview | null;
  overviewLoading: boolean;
  overviewError: string | null;

  detail: RiskReportDetail | null;
  detailLoading: boolean;
  detailError: string | null;
  initialized: boolean;

  activeCategory: RiskCategoryCode | null;
  activeSubCategory: string | null;
  activeItemId: number | null;
  currentReportId: number | null;

  fetchRiskReportList: (params?: { keyword?: string; status?: string }) => Promise<void>;
  setListSearchKeyword: (keyword: string) => void;
  setListStatusFilter: (status: string) => void;
  fetchOverview: (reportId?: number) => Promise<void>;
  fetchDetail: (reportId?: number) => Promise<void>;
  setCurrentReportId: (id: number) => void;
  setActiveCategory: (code: RiskCategoryCode) => void;
  setActiveSubCategory: (code: string) => void;
  setActiveItemId: (id: number) => void;
  refreshReport: () => Promise<void>;
  deleteRiskReport: (reportId: number) => Promise<boolean>;
}

export const useRiskReportStore = create<RiskReportState>((set, get) => ({
  riskReportList: [],
  listLoading: false,
  listTotal: 0,
  listSearchKeyword: '',
  listStatusFilter: 'all',
  listError: null,

  overview: null,
  overviewLoading: false,
  overviewError: null,

  detail: null,
  detailLoading: false,
  detailError: null,
  initialized: false,

  activeCategory: null,
  activeSubCategory: null,
  activeItemId: null,
  currentReportId: null,

  fetchRiskReportList: async (params) => {
    set({ listLoading: true, listError: null });
    try {
      const result = await riskApi.getRiskReports({ page: 1, page_size: 50 });
      let filtered = result.items;

      if (params?.keyword) {
        const kw = params.keyword.toLowerCase();
        filtered = filtered.filter(
          (r) =>
            r.report_title.toLowerCase().includes(kw) ||
            r.enterprise_name.toLowerCase().includes(kw)
        );
      }

      if (params?.status && params.status !== 'all') {
        filtered = filtered.filter((r) => r.report_status === params.status);
      }

      set({
        riskReportList: filtered,
        listTotal: filtered.length,
        listLoading: false,
        initialized: true,
      });
    } catch (error: any) {
      console.error('获取风险报告列表失败:', error);
      set({
        listError: error.message || '获取风险报告列表失败',
        listLoading: false,
      });
    }
  },

  setListSearchKeyword: (keyword) => {
    set({ listSearchKeyword: keyword });
  },

  setListStatusFilter: (status) => {
    set({ listStatusFilter: status });
  },

  fetchOverview: async (reportId) => {
    const id = reportId ?? get().currentReportId;
    if (!id) return;
    set({ overviewLoading: true, overviewError: null });
    try {
      const overview = await riskApi.getRiskReportOverview(id);
      set({ overview, overviewLoading: false });
    } catch (error: any) {
      console.error('获取风险概览失败:', error);
      set({
        overviewError: error.message || '获取风险概览失败',
        overviewLoading: false,
      });
    }
  },

  fetchDetail: async (reportId) => {
    const id = reportId ?? get().currentReportId;
    if (!id) return;
    set({ detailLoading: true, detailError: null, currentReportId: id });
    try {
      const detail = await riskApi.getRiskReportDetail(id);
      const firstCategory = detail.categories[0];
      const firstSubCategory = firstCategory?.sub_categories?.[0];
      const firstItem = firstSubCategory?.items?.[0];
      set({
        detail,
        detailLoading: false,
        activeCategory: firstCategory?.category_code || null,
        activeSubCategory: firstSubCategory?.sub_code || null,
        activeItemId: firstItem?.item_id || null,
      });
    } catch (error: any) {
      console.error('获取风险详情失败:', error);
      set({
        detailError: error.message || '获取风险详情失败',
        detailLoading: false,
      });
    }
  },

  setCurrentReportId: (id) => set({ currentReportId: id }),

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
    const { currentReportId } = get();
    if (!currentReportId) return;
    await Promise.all([get().fetchOverview(currentReportId), get().fetchDetail(currentReportId)]);
  },

  deleteRiskReport: async (reportId: number) => {
    try {
      await riskApi.deleteRiskReport(reportId);
      // 从列表中移除已删除的报告
      const { riskReportList } = get();
      set({
        riskReportList: riskReportList.filter((r) => r.report_id !== reportId),
      });
      return true;
    } catch (error: any) {
      console.error('删除风险报告失败:', error);
      return false;
    }
  },
}));
