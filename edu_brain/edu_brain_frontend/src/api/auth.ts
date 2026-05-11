import apiClient from './index'
import type { RegisterRequest, RegisterResponse, LoginRequest, LoginResponse, RefreshResponse, UserInfo } from '@/types/user'

/** POST /api/v1/auth/register */
export function register(data: RegisterRequest): Promise<RegisterResponse> {
  return apiClient.post('/auth/register', data).then((res) => res.data)
}

/** POST /api/v1/auth/login */
export function login(data: LoginRequest): Promise<LoginResponse> {
  return apiClient.post('/auth/login', data).then((res) => res.data)
}

/** POST /api/v1/auth/refresh */
export function refresh(refreshToken: string): Promise<RefreshResponse> {
  return apiClient.post('/auth/refresh', { refresh_token: refreshToken }).then((res) => res.data)
}

/** GET /api/v1/auth/me */
export function getMe(): Promise<UserInfo> {
  return apiClient.get('/auth/me').then((res) => res.data)
}
