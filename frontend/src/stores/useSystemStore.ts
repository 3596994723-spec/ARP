import { create } from 'zustand';
import { getConfig, type SystemConfig } from '@/api/system';

interface SystemState {
  config: SystemConfig | null;
  loading: boolean;
  error: string | null;
  loaded: boolean;

  fetchConfig: () => Promise<void>;
}

export const useSystemStore = create<SystemState>((set) => ({
  config: null,
  loading: false,
  error: null,
  loaded: false,

  fetchConfig: async () => {
    set({ loading: true, error: null });
    try {
      const data = await getConfig();
      set({ config: data, loaded: true });
    } catch (err: any) {
      set({ error: err?.message || '加载系统配置失败' });
    } finally {
      set({ loading: false });
    }
  },
}));
