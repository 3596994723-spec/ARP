import { get, post, put, del } from './index';

export interface KnowledgeItem {
  id: string | number;
  title: string;
  content: string;
  category: string;
  tags?: string[];
  source?: string;
  created_at?: string;
  updated_at?: string;
  similarity?: number;
  keyword_score?: number;
  vector_score?: number;
  hybrid_score?: number;
  score?: number;
}

export interface KnowledgeCategory {
  name: string;
  category?: string;
  count: number;
}

export interface KnowledgeStats {
  total_items: number;
  total_chunks?: number;
  document_chunks?: number;
  knowledge_items?: number;
  uploaded_items?: number;
  vector_dimension?: number;
  dimension?: number;
  index_built?: boolean;
  index_building?: boolean;
  index_status?: 'ready' | 'building' | 'not_built';
  categories: KnowledgeCategory[];
}

export interface KnowledgeListResult {
  items: KnowledgeItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface KnowledgeListParams {
  page?: number;
  page_size?: number;
  category?: string;
  keyword?: string;
}

export interface KnowledgeCreateData {
  title: string;
  content: string;
  category: string;
  tags?: string[];
  source?: string;
}

export interface KnowledgeUpdateData {
  title?: string;
  content?: string;
  category?: string;
  tags?: string[];
  source?: string;
}

export interface SearchResultItem {
  id: string | number;
  title: string;
  content: string;
  category: string;
  source?: string;
  score?: number;
  similarity?: number;
  keyword_score?: number;
  vector_score?: number;
  hybrid_score?: number;
}

export interface SearchTestResult {
  query: string;
  vector_only: SearchResultItem[];
  keyword_only: SearchResultItem[];
  hybrid_results?: SearchResultItem[];
  reranked_results?: SearchResultItem[];
  final_results?: SearchResultItem[];
  use_hybrid?: boolean;
  use_rerank?: boolean;
}

export const getKnowledgeStats = (): Promise<KnowledgeStats> => {
  return get<KnowledgeStats>('/knowledge/stats');
};

export const getKnowledgeCategories = (): Promise<KnowledgeCategory[]> => {
  return get<KnowledgeCategory[]>('/knowledge/categories');
};

export const getKnowledgeList = (params?: KnowledgeListParams): Promise<KnowledgeListResult> => {
  return get<KnowledgeListResult>('/knowledge', { params });
};

export const getKnowledgeItem = (itemId: string | number): Promise<KnowledgeItem> => {
  return get<KnowledgeItem>(`/knowledge/${itemId}`);
};

export const addKnowledgeItem = (data: KnowledgeCreateData): Promise<{ success: boolean; id: string | number }> => {
  return post<{ success: boolean; id: string | number }>('/knowledge', data);
};

export const updateKnowledgeItem = (itemId: string | number, data: KnowledgeUpdateData): Promise<{ success: boolean }> => {
  return put<{ success: boolean }>(`/knowledge/${itemId}`, data);
};

export const deleteKnowledgeItem = (itemId: string | number): Promise<{ success: boolean }> => {
  return del<{ success: boolean }>(`/knowledge/${itemId}`);
};

export const testKnowledgeSearch = (
  query: string,
  top_k?: number,
  use_hybrid?: boolean,
  use_rerank?: boolean
): Promise<SearchTestResult> => {
  return post<SearchTestResult>('/knowledge/search/test', {
    query,
    top_k,
    use_hybrid,
    use_rerank,
  });
};

export const rebuildKnowledgeIndex = (force?: boolean): Promise<{
  success: boolean;
  index_built: boolean;
  total_items: number;
}> => {
  return post<{ success: boolean; index_built: boolean; total_items: number }>(
    '/knowledge/index/rebuild',
    { force }
  );
};

export const reloadKnowledge = (): Promise<{ success: boolean; total_items: number }> => {
  return post<{ success: boolean; total_items: number }>('/knowledge/reload');
};
