// ===================== 用户信息 =====================
export interface UserInfo {
  id: number
  username: string
  email: string
  role: 'student' | 'assistant' | 'operator' | 'admin'
  is_active: boolean
}

// ===================== 注册 =====================
export interface RegisterRequest {
  username: string
  email: string
  password: string
}

export interface RegisterResponse {
  user_id: number
  username: string
  message: string
}

// ===================== 登录 =====================
export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
  user: {
    id: number
    username: string
    email: string
    role: string
  }
}

// ===================== Token 刷新 =====================
export interface RefreshRequest {
  refresh_token: string
}

export interface RefreshResponse {
  access_token: string
  token_type: 'bearer'
}
