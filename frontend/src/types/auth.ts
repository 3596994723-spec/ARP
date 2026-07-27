// 用户角色
export type UserRole = 'admin' | 'user';

// 用户信息
export interface User {
  id: number;
  username: string;
  nickname?: string;
  email: string;
  company?: string;
  avatar_url?: string | null;
  role: UserRole;
  is_active: boolean;
  onboarding_completed: boolean;
  onboarding_step?: number;
  last_login_at?: string | null;
  created_at: string;
}

// 登录请求
export interface LoginRequest {
  email?: string;
  username?: string;
  password: string;
}

// 注册请求
export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
  company?: string;
  captcha_id: string;
  captcha_code: string;
  agreed_terms: boolean;
}

// 认证响应（登录/注册成功返回）
export interface AuthResponse {
  user: User;
  access_token: string;
  token_type: string;
}

// 更新个人资料请求
export interface UpdateProfileRequest {
  username?: string;
  nickname?: string;
  company?: string;
  avatar_url?: string;
}

// 修改密码请求
export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
}
