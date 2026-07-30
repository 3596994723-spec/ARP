import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { User, UpdateProfileRequest } from '@/types';
import * as authApi from '@/api/auth';
import { setAuthToken } from '@/api/index';
import { useUploadStore } from '@/stores/useUploadStore';
import { useChatStore } from '@/stores/useChatStore';

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  loading: boolean;
  error: string | null;

  login: (params: { email?: string; username?: string; password: string }) => Promise<boolean>;
  register: (data: RegisterData) => Promise<{ success: boolean; error?: string }>;
  logout: () => void;
  clearError: () => void;
  updateProfile: (data: UpdateProfileRequest) => Promise<boolean>;
  changePassword: (oldPassword: string, newPassword: string) => Promise<boolean>;
  fetchProfile: () => Promise<boolean>;
  completeOnboarding: () => Promise<boolean>;
  updateOnboardingStep: (step: number) => Promise<boolean>;
  getUserDataStats: () => Promise<{ task_count: number; file_count: number; report_count: number; conversation_count: number; message_count: number } | null>;
  clearUserData: () => Promise<boolean>;
  deleteAccount: () => Promise<boolean>;
}

export interface RegisterData {
  username: string;
  email: string;
  company?: string;
  password: string;
  confirmPassword: string;
  captcha_id: string;
  captcha_code: string;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      loading: false,
      error: null,

      login: async (params: { email?: string; username?: string; password: string }) => {
        set({ loading: true, error: null });
        try {
          const result = await authApi.login(params);
          setAuthToken(result.access_token);
          set({
            user: result.user as unknown as User,
            token: result.access_token,
            isAuthenticated: true,
            loading: false,
          });
          return true;
        } catch (error: any) {
          console.error('登录失败:', error);
          set({
            error: error.message || '登录失败',
            loading: false,
          });
          return false;
        }
      },

      register: async (data: RegisterData) => {
        set({ loading: true, error: null });

        if (data.password !== data.confirmPassword) {
          set({ error: '两次输入的密码不一致', loading: false });
          return { success: false, error: '两次输入的密码不一致' };
        }

        if (data.password.length < 8) {
          set({ error: '密码长度至少8位', loading: false });
          return { success: false, error: '密码长度至少8位' };
        }

        if (!/[A-Za-z]/.test(data.password)) {
          set({ error: '密码必须包含字母', loading: false });
          return { success: false, error: '密码必须包含字母' };
        }

        if (!/[0-9]/.test(data.password)) {
          set({ error: '密码必须包含数字', loading: false });
          return { success: false, error: '密码必须包含数字' };
        }

        try {
          const result = await authApi.register({
            username: data.username,
            email: data.email,
            password: data.password,
            company: data.company,
            captcha_id: data.captcha_id,
            captcha_code: data.captcha_code,
            agreed_terms: true,
          });
          setAuthToken(result.access_token);
          set({
            user: result.user as unknown as User,
            token: result.access_token,
            isAuthenticated: true,
            loading: false,
          });
          return { success: true };
        } catch (error: any) {
          const errMsg = error.message || '注册失败';
          console.error('注册失败:', error);
          set({
            error: errMsg,
            loading: false,
          });
          return { success: false, error: errMsg };
        }
      },

      logout: () => {
        setAuthToken(null);
        // 重置上传状态
        useUploadStore.getState().reset();
        // 重置对话状态
        useChatStore.getState().reset();
        set({
          user: null,
          token: null,
          isAuthenticated: false,
          error: null,
        });
      },

      clearError: () => {
        set({ error: null });
      },

      updateProfile: async (data: UpdateProfileRequest) => {
        set({ loading: true, error: null });
        try {
          const updatedUser = await authApi.updateProfile(data);
          set({
            user: updatedUser as unknown as User,
            loading: false,
          });
          return true;
        } catch (error: any) {
          console.error('更新资料失败:', error);
          set({
            error: error.message || '更新失败',
            loading: false,
          });
          return false;
        }
      },

      changePassword: async (oldPassword: string, newPassword: string) => {
        set({ loading: true, error: null });
        try {
          await authApi.changePassword({
            old_password: oldPassword,
            new_password: newPassword,
          });
          set({ loading: false });
          return true;
        } catch (error: any) {
          console.error('修改密码失败:', error);
          set({
            error: error.message || '修改密码失败',
            loading: false,
          });
          return false;
        }
      },

      fetchProfile: async () => {
        try {
          const user = await authApi.getProfile();
          set({ user: user as unknown as User });
          return true;
        } catch (error: any) {
          console.error('获取用户信息失败:', error);
          return false;
        }
      },

      completeOnboarding: async () => {
        try {
          const result = await authApi.completeOnboarding();
          set((state) => ({
            user: state.user ? { ...state.user, onboarding_completed: true } : result.user,
          }));
          return true;
        } catch (error: any) {
          console.error('完成引导失败:', error);
          return false;
        }
      },

      updateOnboardingStep: async (step: number) => {
        try {
          const result = await authApi.updateOnboardingStep(step);
          set((state) => ({
            user: state.user ? { ...state.user, onboarding_step: step } : result.user,
          }));
          return true;
        } catch (error: any) {
          console.error('更新引导步骤失败:', error);
          return false;
        }
      },

      getUserDataStats: async () => {
        try {
          const stats = await authApi.getUserDataStats();
          return stats as any;
        } catch (error: any) {
          console.error('获取用户数据统计失败:', error);
          return null;
        }
      },

      clearUserData: async () => {
        set({ loading: true, error: null });
        try {
          await authApi.clearUserData();
          set({ loading: false });
          return true;
        } catch (error: any) {
          console.error('清空用户数据失败:', error);
          set({
            error: error.message || '清空失败',
            loading: false,
          });
          return false;
        }
      },

      deleteAccount: async () => {
        set({ loading: true, error: null });
        try {
          await authApi.deleteAccount();
          set({ loading: false });
          // 注销后退出登录
          setAuthToken(null);
          // 重置上传状态
          useUploadStore.getState().reset();
          set({
            user: null,
            token: null,
            isAuthenticated: false,
            error: null,
          });
          return true;
        } catch (error: any) {
          console.error('注销账号失败:', error);
          set({
            error: error.message || '注销失败',
            loading: false,
          });
          return false;
        }
      },
    }),
    {
      name: 'sbt-auth-storage',
      partialize: (state) => ({
        user: state.user,
        token: state.token,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
