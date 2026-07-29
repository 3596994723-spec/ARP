import { get } from './index';

export interface SearchResult {
  type: string;
  type_label: string;
  title: string;
  description: string;
  link: string;
  match_field: string;
}

export interface SearchResponse {
  keyword: string;
  scope: string;
  total: number;
  results: SearchResult[];
}

export async function globalSearch(
  keyword: string,
  scope: string = 'all'
): Promise<SearchResponse> {
  return get<SearchResponse>('/search', {
    params: { keyword, scope },
  });
}