import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface User {
  id: number;
  username: string;
  email: string;
  company: string;
  avatar?: string;
  role: 'admin' | 'user' | 'viewer';
  created_at: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<boolean>;
  register: (data: RegisterData) => Promise<boolean>;
  logout: () => void;
}

export interface RegisterData {
  username: string;
  email: string;
  company: string;
  password: string;
  confirmPassword: string;
}

const mockUsers: User[] = [
  {
    id: 1,
    username: 'admin',
    email: 'admin@example.com',
    company: 'XX科技有限公司',
    role: 'admin',
    created_at: '2024-01-01T00:00:00Z',
  },
];

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (email: string, password: string) => {
        // 模拟 API 调用
        await new Promise((resolve) => setTimeout(resolve, 800));

        // 简单的模拟登录验证
        if (email && password.length >= 6) {
          const user: User = {
            id: Date.now(),
            username: email.split('@')[0],
            email,
            company: 'XX科技有限公司',
            role: 'user',
            created_at: new Date().toISOString(),
          };

          set({
            user,
            token: 'mock-token-' + Date.now(),
            isAuthenticated: true,
          });
          return true;
        }
        return false;
      },

      register: async (data: RegisterData) => {
        // 模拟 API 调用
        await new Promise((resolve) => setTimeout(resolve, 1000));

        if (data.password !== data.confirmPassword) {
          return false;
        }

        if (data.password.length < 6) {
          return false;
        }

        const user: User = {
          id: Date.now(),
          username: data.username,
          email: data.email,
          company: data.company,
          role: 'user',
          created_at: new Date().toISOString(),
        };

        set({
          user,
          token: 'mock-token-' + Date.now(),
          isAuthenticated: true,
        });
        return true;
      },

      logout: () => {
        set({
          user: null,
          token: null,
          isAuthenticated: false,
        });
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
