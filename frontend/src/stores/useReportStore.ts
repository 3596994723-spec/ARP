import { create } from 'zustand';
import type { ReportItem, ReportDetail, CitationDetail } from '@/types';
import { mockReportList, mockReportDetail, mockCitationDetail } from '@/mock/data/reportData';

interface ReportState {
  // 列表
  reportList: ReportItem[];
  listLoading: boolean;
  total: number;
  page: number;
  pageSize: number;
  searchKeyword: string;
  statusFilter: string;
  
  // 详情
  currentReport: ReportDetail | null;
  detailLoading: boolean;
  activeChapter: string | null;
  
  // 溯源
  citationDetail: CitationDetail | null;
  citationDrawerOpen: boolean;
  
  // Actions
  fetchReportList: (params?: { page?: number; keyword?: string; status?: string }) => Promise<void>;
  fetchReportDetail: (reportId: number) => Promise<void>;
  setActiveChapter: (chapterNo: string) => void;
  openCitationDetail: (citationId: number) => void;
  closeCitationDrawer: () => void;
  setSearchKeyword: (keyword: string) => void;
  setStatusFilter: (status: string) => void;
}

export const useReportStore = create<ReportState>((set, get) => ({
  reportList: mockReportList,
  listLoading: false,
  total: mockReportList.length,
  page: 1,
  pageSize: 10,
  searchKeyword: '',
  statusFilter: 'all',
  
  currentReport: mockReportDetail,
  detailLoading: false,
  activeChapter: mockReportDetail.chapters?.[0]?.chapter_no || null,
  
  citationDetail: null,
  citationDrawerOpen: false,
  
  fetchReportList: async (params) => {
    set({ listLoading: true });
    await new Promise((resolve) => setTimeout(resolve, 300));
    
    let filtered = [...mockReportList];
    
    if (params?.keyword) {
      const kw = params.keyword.toLowerCase();
      filtered = filtered.filter(
        (r) =>
          r.report_title.toLowerCase().includes(kw) ||
          r.report_type_name.toLowerCase().includes(kw)
      );
    }
    
    if (params?.status && params.status !== 'all') {
      filtered = filtered.filter((r) => r.report_status === params.status);
    }
    
    set({
      reportList: filtered,
      total: filtered.length,
      page: params?.page || 1,
      listLoading: false,
    });
  },
  
  fetchReportDetail: async (reportId: number) => {
    set({ detailLoading: true });
    await new Promise((resolve) => setTimeout(resolve, 400));
    set({ currentReport: mockReportDetail, detailLoading: false });
  },
  
  setActiveChapter: (chapterNo) => {
    set({ activeChapter: chapterNo });
  },
  
  openCitationDetail: (citationId: number) => {
    const citation = mockReportDetail.citations.find((c) => c.citation_id === citationId);
    if (citation) {
      set({
        citationDetail: {
          ...mockCitationDetail,
          citation_id: citation.citation_id,
          citation_no: citation.citation_no,
          target_display: citation.source_description,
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
