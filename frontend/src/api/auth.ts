import { get, post, put, del } from './index';
import type { AuthResponse, LoginRequest, RegisterRequest, User, UpdateProfileRequest, ChangePasswordRequest } from '@/types';

export const login = (data: LoginRequest) => {
  return post<AuthResponse>('/auth/login', data);
};

export const register = (data: RegisterRequest) => {
  return post<AuthResponse>('/auth/register', data);
};

// 获取当前用户信息
export const getProfile = () => {
  return get<User>('/auth/me');
};

// 更新用户资料
export const updateProfile = (data: UpdateProfileRequest) => {
  return put<User>('/auth/profile', data);
};

// 修改密码
export const changePassword = (data: ChangePasswordRequest) => {
  return put<void>('/auth/password', data);
};

// 忘记密码 - 发送重置邮件
export const forgotPassword = (data: { email: string }) => {
  return post<{ reset_token?: string }>('/auth/forgot-password', data);
};

// 重置密码
export const resetPassword = (data: {
  token: string;
  new_password: string;
  captcha_id: string;
  captcha_code: string;
}) => {
  return post<void>('/auth/reset-password', data);
};

// 完成新手引导
export function completeOnboarding() {
  return post<{ user: User }>('/auth/onboarding/complete');
}

// 更新引导步骤
export function updateOnboardingStep(step: number) {
  return put<{ user: User }>(`/auth/onboarding/step?step=${step}`);
}

// 获取用户数据统计
export function getUserDataStats() {
  return get<{
    task_count: number;
    file_count: number;
    report_count: number;
    conversation_count: number;
    message_count: number;
  }>('/auth/data/stats');
}

// 清空用户数据（保留账号）
export function clearUserData() {
  return del<void>('/auth/data/clear');
}

// 注销账号
export function deleteAccount() {
  return del<void>('/auth/account');
}
