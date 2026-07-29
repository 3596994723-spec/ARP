import { create } from 'zustand';
import type { ReportItem, ReportDetail, CitationDetail, ReportChapterTheme } from '@/types';
import * as reportApi from '@/api/report';

// 章节主题关键词映射
const themeKeywordMap: { theme: ReportChapterTheme; keywords: string[] }[] = [
  { theme: 'profitability', keywords: ['盈利', '利润', '经营', '收益', '毛利', '净利', 'ROE', '回报'] },
  { theme: 'solvency', keywords: ['偿债', '负债', '资本', '债务', '资产负债', '流动比率', '速动比率'] },
  { theme: 'operation', keywords: ['营运', '运营', '周转', '效率', '存货', '应收', '资产周转'] },
  { theme: 'growth', keywords: ['成长', '增长', '发展', '趋势', '同比', '环比', '增长率'] },
];

// 根据章节标题匹配主题
function matchChapterTheme(title: string, index: number): ReportChapterTheme {
  const themes: ReportChapterTheme[] = ['profitability', 'solvency', 'operation', 'growth'];
  for (const { theme, keywords } of themeKeywordMap) {
    if (keywords.some((kw) => title.includes(kw))) {
      return theme;
    }
  }
  // 未匹配到则按序号循环
  return themes[index % 4];
}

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
  activeSection: string | null;
  expandedChapters: Set<string>;

  citationDetail: CitationDetail | null;
  citationDrawerOpen: boolean;
  citationLoading: boolean;
  initialized: boolean;

  fetchReportList: (params?: { page?: number; keyword?: string; status?: string }) => Promise<void>;
  fetchReportDetail: (reportId: number) => Promise<void>;
  updateReportTitle: (reportId: number, title: string) => Promise<boolean>;
  setActiveChapter: (chapterNo: string) => void;
  setActiveSection: (sectionNo: string) => void;
  toggleChapterExpand: (chapterNo: string) => void;
  openCitationDetail: (citationId: number) => Promise<void>;
  closeCitationDrawer: () => void;
  setSearchKeyword: (keyword: string) => void;
  setStatusFilter: (status: string) => void;
  deleteReport: (reportId: number) => Promise<boolean>;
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
  activeSection: null,
  expandedChapters: new Set<string>(),

  citationDetail: null,
  citationDrawerOpen: false,
  citationLoading: false,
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
    set({ detailLoading: true, detailError: null, activeChapter: null });
    try {
      const report = await reportApi.getReportDetail(reportId);
      
      console.debug(`[ReportStore] fetchReportDetail raw data for report ${reportId}:`, {
        hasChapters: !!report.chapters,
        chaptersLength: report.chapters?.length || 0,
        chapterCount: report.chapter_count,
        reportStatus: report.report_status || report.generation_status || report.status,
        keys: Object.keys(report),
      });
      
      // 确保 chapters 数据格式正确，兼容多种后端返回格式
      let chapters: any[] = report.chapters || [];
      
      // 兼容：chapters 可能嵌套在其他字段中
      if (!chapters.length && (report as any).content?.chapters) {
        chapters = (report as any).content.chapters;
        console.debug('[ReportStore] Using chapters from content.chapters');
      }
      if (!chapters.length && (report as any).report_content?.chapters) {
        chapters = (report as any).report_content.chapters;
        console.debug('[ReportStore] Using chapters from report_content.chapters');
      }
      if (!chapters.length && Array.isArray((report as any).content)) {
        chapters = (report as any).content;
        console.debug('[ReportStore] Using chapters from content (array)');
      }
      if (!chapters.length && (report as any).data?.chapters) {
        chapters = (report as any).data.chapters;
        console.debug('[ReportStore] Using chapters from data.chapters');
      }
      if (!chapters.length && (report as any).result?.chapters) {
        chapters = (report as any).result.chapters;
        console.debug('[ReportStore] Using chapters from result.chapters');
      }
      
      if (chapters.length === 0) {
        console.warn(`[ReportStore] No chapters found for report ${reportId}, report data keys:`, Object.keys(report));
      } else {
        console.debug(`[ReportStore] Found ${chapters.length} chapters for report ${reportId}`);
      }
      
      // 规范化章节数据：确保 chapter_no 是字符串，sections 存在
      chapters = chapters.map((chapter: any, index: number) => ({
        ...chapter,
        chapter_no: String(chapter.chapter_no ?? chapter.chapterNo ?? chapter.number ?? index + 1),
        chapter_title: chapter.chapter_title ?? chapter.title ?? `第${index + 1}章`,
        sections: chapter.sections || chapter.sub_sections || [],
      }));
      
      // 规范化 sections 数据：处理 content 字符串和 paragraphs 数组两种格式
      chapters = chapters.map((chapter: any) => ({
        ...chapter,
        sections: (chapter.sections || []).map((section: any, sIdx: number) => {
          let paragraphs: any[] = [];

          // 优先使用 paragraphs 数组
          if (Array.isArray(section.paragraphs)) {
            paragraphs = section.paragraphs;
          }
          // 兼容 content 字符串格式
          else if (typeof section.content === 'string' && section.content.trim()) {
            paragraphs = section.content.split('\n')
              .filter((line: string) => line.trim())
              .map((line: string) => ({ content: line.trim() }));
          }
          // 兼容 content 数组格式
          else if (Array.isArray(section.content)) {
            paragraphs = section.content.map((item: any) =>
              typeof item === 'string' ? { content: item } : item
            );
          }
          // 如果 section 本身是一个字符串，也尝试处理
          else if (typeof section === 'string' && section.trim()) {
            paragraphs = [{ content: section.trim() }];
          }

          return {
            ...section,
            section_title: section.section_title || section.title || '',
            paragraphs,
          };
        }),
      }));
      
      // 为每个章节匹配主题配色
      chapters = chapters.map((chapter: any, index: number) => ({
        ...chapter,
        theme: matchChapterTheme(chapter.chapter_title || '', index),
      }));

      const normalizedReport = {
        ...report,
        chapters,
        chapter_count: report.chapter_count ?? chapters.length,
      };
      
      // 默认展开第一章
      const defaultExpanded = new Set<string>();
      if (chapters.length > 0) {
        defaultExpanded.add(chapters[0].chapter_no);
      }
      
      set({
        currentReport: normalizedReport,
        detailLoading: false,
        activeChapter: chapters[0]?.chapter_no || null,
        activeSection: chapters[0]?.sections?.[0]?.section_no || null,
        expandedChapters: defaultExpanded,
      });
    } catch (error: any) {
      console.error('获取报告详情失败:', error);
      set({
        detailError: error.message || '获取报告详情失败',
        detailLoading: false,
      });
    }
  },

  updateReportTitle: async (reportId: number, title: string) => {
    try {
      await reportApi.updateReportTitle(reportId, title);
      // 更新列表中的报告标题
      const { reportList } = get();
      set({
        reportList: reportList.map((r) =>
          (r.report_id ?? (r as any).id) === reportId
            ? { ...r, report_title: title }
            : r
        ),
      });
      // 更新当前打开的详情报告标题
      const { currentReport } = get();
      if (currentReport && currentReport.report_id === reportId) {
        set({
          currentReport: { ...currentReport, report_title: title },
        });
      }
      return true;
    } catch (error: any) {
      console.error('更新报告名称失败:', error);
      return false;
    }
  },

  setActiveChapter: (chapterNo) => {
    set({ activeChapter: chapterNo });
  },

  setActiveSection: (sectionNo) => {
    set({ activeSection: sectionNo });
  },

  toggleChapterExpand: (chapterNo) => {
    const { expandedChapters } = get();
    const newExpanded = new Set(expandedChapters);
    if (newExpanded.has(chapterNo)) {
      newExpanded.delete(chapterNo);
    } else {
      newExpanded.add(chapterNo);
    }
    set({ expandedChapters: newExpanded });
  },

  openCitationDetail: async (citationId: number) => {
    set({ citationLoading: true, citationDrawerOpen: true });
    try {
      const detail = await reportApi.getCitationDetail(citationId);
      set({
        citationDetail: detail,
        citationLoading: false,
      });
    } catch (error: any) {
      console.error('获取引用详情失败:', error);
      // 失败时尝试从当前报告的引用列表中获取基础数据作为兜底
      const { currentReport } = get();
      if (currentReport?.citations) {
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
            citationLoading: false,
          });
          return;
        }
      }
      set({ citationLoading: false });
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

  deleteReport: async (reportId: number) => {
    try {
      await reportApi.deleteReport(reportId);
      // 从列表中移除已删除的报告
      const { reportList } = get();
      set({
        reportList: reportList.filter((r) => (r.report_id ?? (r as any).id) !== reportId),
      });
      return true;
    } catch (error: any) {
      console.error('删除报告失败:', error);
      return false;
    }
  },
}));
