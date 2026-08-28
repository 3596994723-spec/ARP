import { create } from 'zustand';
import * as knowledgeApi from '@/api/knowledge';
import type {
  KnowledgeItem,
  KnowledgeStats,
  KnowledgeListParams,
  KnowledgeCreateData,
  KnowledgeUpdateData,
  SearchTestResult,
} from '@/api/knowledge';

interface KnowledgeState {
  items: KnowledgeItem[];
  total: number;
  stats: KnowledgeStats | null;
  loading: boolean;
  error: string | null;
  successMessage: string | null;

  fetchStats: () => Promise<KnowledgeStats | null>;
  fetchItems: (params?: KnowledgeListParams) => Promise<void>;
  getItem: (id: string | number) => Promise<KnowledgeItem | null>;
  addItem: (item: KnowledgeCreateData) => Promise<boolean>;
  updateItem: (id: string | number, updates: KnowledgeUpdateData) => Promise<boolean>;
  deleteItem: (id: string | number) => Promise<boolean>;
  testSearch: (query: string, top_k?: number) => Promise<SearchTestResult | null>;
  rebuildIndex: () => Promise<boolean>;
  reloadKnowledgeBase: () => Promise<boolean>;
  clearError: () => void;
  clearSuccess: () => void;
}

export const useKnowledgeStore = create<KnowledgeState>((set) => ({
  items: [],
  total: 0,
  stats: null,
  loading: false,
  error: null,
  successMessage: null,

  fetchStats: async () => {
    set({ loading: true, error: null });
    try {
      const stats = await knowledgeApi.getKnowledgeStats();
      set({ stats, loading: false });
      return stats;
    } catch (err: any) {
      set({ error: err.message || '获取统计信息失败', loading: false });
      return null;
    }
  },

  fetchItems: async (params?) => {
    set({ loading: true, error: null });
    try {
      const result = await knowledgeApi.getKnowledgeList(params);
      set({
        items: result.items || [],
        total: result.total || 0,
        loading: false,
      });
    } catch (err: any) {
      set({ error: err.message || '获取知识列表失败', loading: false });
    }
  },

  getItem: async (id) => {
    set({ loading: true, error: null });
    try {
      const item = await knowledgeApi.getKnowledgeItem(id);
      set({ loading: false });
      return item;
    } catch (err: any) {
      set({ error: err.message || '获取知识详情失败', loading: false });
      return null;
    }
  },

  addItem: async (item) => {
    set({ loading: true, error: null, successMessage: null });
    try {
      const result = await knowledgeApi.addKnowledgeItem(item);
      if (result?.success) {
        set({ loading: false, successMessage: '知识条目添加成功' });
        return true;
      }
      set({ error: '添加失败', loading: false });
      return false;
    } catch (err: any) {
      set({ error: err.message || '添加知识失败', loading: false });
      return false;
    }
  },

  updateItem: async (id, updates) => {
    set({ loading: true, error: null, successMessage: null });
    try {
      const result = await knowledgeApi.updateKnowledgeItem(id, updates);
      if (result?.success) {
        set({ loading: false, successMessage: '知识条目更新成功' });
        return true;
      }
      set({ error: '更新失败', loading: false });
      return false;
    } catch (err: any) {
      set({ error: err.message || '更新知识失败', loading: false });
      return false;
    }
  },

  deleteItem: async (id) => {
    set({ loading: true, error: null, successMessage: null });
    try {
      const result = await knowledgeApi.deleteKnowledgeItem(id);
      if (result?.success) {
        set({ loading: false, successMessage: '知识条目删除成功' });
        return true;
      }
      set({ error: '删除失败', loading: false });
      return false;
    } catch (err: any) {
      set({ error: err.message || '删除知识失败', loading: false });
      return false;
    }
  },

  testSearch: async (query, top_k = 5) => {
    set({ loading: true, error: null });
    try {
      const result = await knowledgeApi.testKnowledgeSearch(query, top_k);
      set({ loading: false });
      return result;
    } catch (err: any) {
      set({ error: err.message || '检索测试失败', loading: false });
      return null;
    }
  },

  rebuildIndex: async () => {
    set({ loading: true, error: null, successMessage: null });
    try {
      const result = await knowledgeApi.rebuildKnowledgeIndex(true);
      if (result?.success) {
        set({
          loading: false,
          successMessage: `索引重建成功，共 ${result.total_items} 条知识`,
        });
        return true;
      }
      set({ error: '索引重建失败', loading: false });
      return false;
    } catch (err: any) {
      set({ error: err.message || '重建索引失败', loading: false });
      return false;
    }
  },

  reloadKnowledgeBase: async () => {
    set({ loading: true, error: null, successMessage: null });
    try {
      const result = await knowledgeApi.reloadKnowledge();
      if (result?.success) {
        set({
          loading: false,
          successMessage: `知识库重载成功，共 ${result.total_items} 条知识`,
        });
        return true;
      }
      set({ error: '重载失败', loading: false });
      return false;
    } catch (err: any) {
      set({ error: err.message || '重载知识库失败', loading: false });
      return false;
    }
  },

  clearError: () => set({ error: null }),
  clearSuccess: () => set({ successMessage: null }),
}));
