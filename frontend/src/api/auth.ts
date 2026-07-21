import { get, post, put } from './index';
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
