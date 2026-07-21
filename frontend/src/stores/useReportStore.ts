import { create } from 'zustand';
import type { ReportItem, ReportDetail, CitationDetail } from '@/types';
import * as reportApi from '@/api/report';

interface ReportState {
  reportList: ReportItem[];
  listLoading: boolean;
  total: number;
  page: number;
  pageSize: number;
  searchKeyword: string;
  statusFilter: string;
  listError: string | null;

  currentReport: ReportDetail | null;
  detailLoading: boolean;
  detailError: string | null;
  activeChapter: string | null;

  citationDetail: CitationDetail | null;
  citationDrawerOpen: boolean;
  initialized: boolean;

  fetchReportList: (params?: { page?: number; keyword?: string; status?: string }) => Promise<void>;
  fetchReportDetail: (reportId: number) => Promise<void>;
  setActiveChapter: (chapterNo: string) => void;
  openCitationDetail: (citationId: number) => void;
  closeCitationDrawer: () => void;
  setSearchKeyword: (keyword: string) => void;
  setStatusFilter: (status: string) => void;
}

export const useReportStore = create<ReportState>((set, get) => ({
  reportList: [],
  listLoading: false,
  total: 0,
  page: 1,
  pageSize: 10,
  searchKeyword: '',
  statusFilter: 'all',
  listError: null,

  currentReport: null,
  detailLoading: false,
  detailError: null,
  activeChapter: null,

  citationDetail: null,
  citationDrawerOpen: false,
  initialized: false,

  fetchReportList: async (params) => {
    set({ listLoading: true, listError: null });
    try {
      const result = await reportApi.getReportList({
        page: params?.page || 1,
        page_size: get().pageSize,
        keyword: params?.keyword || get().searchKeyword,
        status: params?.status || get().statusFilter,
      });
      set({
        reportList: result.items,
        total: result.total,
        page: result.page,
        listLoading: false,
        initialized: true,
      });
    } catch (error: any) {
      console.error('获取报告列表失败:', error);
      set({
        listError: error.message || '获取报告列表失败',
        listLoading: false,
      });
    }
  },

  fetchReportDetail: async (reportId: number) => {
    set({ detailLoading: true, detailError: null });
    try {
      const report = await reportApi.getReportDetail(reportId);
      set({
        currentReport: report,
        detailLoading: false,
        activeChapter: report.chapters?.[0]?.chapter_no || null,
      });
    } catch (error: any) {
      console.error('获取报告详情失败:', error);
      set({
        detailError: error.message || '获取报告详情失败',
        detailLoading: false,
      });
    }
  },

  setActiveChapter: (chapterNo) => {
    set({ activeChapter: chapterNo });
  },

  openCitationDetail: (citationId: number) => {
    const { currentReport } = get();
    if (!currentReport) return;
    const citation = currentReport.citations.find((c) => c.citation_id === citationId);
    if (citation) {
      set({
        citationDetail: {
          citation_id: citation.citation_id,
          citation_no: citation.citation_no,
          chapter_no: '',
          chapter_title: '',
          context_text: citation.source_description,
          target_value: 0,
          target_display: citation.source_description,
          source_chain: [],
          verification_status: 'unverified',
          can_jump_to_source: false,
          jump_info: null,
          confidence_score: 0,
          source_types: {},
        },
        citationDrawerOpen: true,
      });
    }
  },

  closeCitationDrawer: () => {
    set({ citationDrawerOpen: false, citationDetail: null });
  },

  setSearchKeyword: (keyword) => {
    set({ searchKeyword: keyword });
  },

  setStatusFilter: (status) => {
    set({ statusFilter: status });
  },
}));
