import type { TaskStatus } from './api';

// 报告类型
export type ReportType = 'brief' | 'standard' | 'detailed';

// 报告列表项
export interface ReportItem {
  report_id: number;
  report_title: string;
  report_type: ReportType;
  report_type_name: string;
  version: number;
  report_status: TaskStatus;
  llm_polished: boolean;
  chapter_count: number;
  metric_count: number;
  conflict_count: number;
  total_chapters: number;
  total_citations: number;
  summary: string;
  file_size: number;
  generated_at: string;
  preview_url: string;
  download_url: string;
  /** 关键识别信息 */
  company_name?: string;
  report_period?: string;
  task_id?: number;
  source_filename?: string;
}

// 报告内容段落片段
export interface ContentSegment {
  text: string;
  citation_id?: number;
  citation_no?: string;
}

// 报告内容段落
export interface ReportParagraph {
  content: string;
  citation_ids?: number[];
}

// 报告小节
export interface ReportSection {
  section_no: string;
  section_title: string;
  paragraphs: ReportParagraph[];
}

// 章节主题配色
export type ReportChapterTheme = 'profitability' | 'solvency' | 'operation' | 'growth';

// 报告章节
export interface ReportChapter {
  chapter_no: string;
  chapter_title: string;
  sections: ReportSection[];
  theme?: ReportChapterTheme;
}

// 溯源引用
export interface Citation {
  citation_id: number;
  citation_no: string;
  source_description: string;
}

// 报告详情
export interface ReportDetail {
  report_id: number;
  report_title: string;
  title: string;
  company_name: string;
  report_type_name: string;
  report_period: string;
  report_status?: 'generated' | 'generating' | 'draft' | 'failed';
  generation_status?: string;
  status?: string;
  chapter_count: number;
  metric_count: number;
  conflict_count: number;
  generated_at: string;
  chapters: ReportChapter[];
  citations: Citation[];
}

// 溯源详情 - 来源链路
export interface SourceChainNode {
  level: number;
  source_type: string;
  description: string;
  source_id: number;
  calculation_formula?: string;
  source_value?: number;
  statement_name?: string;
  sheet_name?: string;
  cell_address?: string;
  line_no?: string;
  subject_name?: string;
  source_file?: string;
}

// 溯源引用详情
export interface CitationDetail {
  citation_id: number;
  citation_no: string;
  target_type?: string;
  target_id?: number | null;
  chapter_no: string;
  chapter_title?: string;
  context_text: string;
  target_value: number;
  target_display: string;
  source_chain: SourceChainNode[];
  verification_status: 'verified' | 'unverified';
  can_jump_to_source: boolean;
  jump_info: {
    file_id?: number | null;
    statement_id?: number;
    sheet_name: string;
    cell: string;
  } | null;
  confidence_score: number;
  source_types: {
    parsed_value?: {
      count: number;
      items: Array<{
        statement_name: string;
        item_name: string;
        raw_value: string;
        cell_address?: string;
        sheet_name?: string;
        row_number?: number | null;
        col_number?: number | null;
      }>;
    };
    calculated_value?: {
      count: number;
      items: Array<{
        formula: string;
        calc_process?: string;
        result: number;
        metric_name?: string;
        metric_code?: string;
      }>;
    };
    llm_extracted?: {
      count: number;
      items: Array<{
        source_text: string;
        extracted_value: string;
        confidence: number;
      }>;
    };
    formula_based?: {
      count: number;
      items: Array<{
        formula_name: string;
        formula_expression: string;
        calc_process: string;
      }>;
    };
  };
}
