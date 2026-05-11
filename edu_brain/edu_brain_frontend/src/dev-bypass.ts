import type { LoginResponse, RefreshResponse, UserInfo } from '@/types/user'

const DEV_TOKEN_PAYLOAD = {
  sub: '1',
  username: 'dev_admin',
  email: 'dev@localhost',
  role: 'admin',
  iat: Math.floor(Date.now() / 1000),
  exp: Math.floor(Date.now() / 1000) + 86400 * 365,
}

const DEV_REFRESH_TOKEN_PAYLOAD = {
  ...DEV_TOKEN_PAYLOAD,
  type: 'refresh',
}

function encodeJwt(payload: Record<string, unknown>): string {
  const header = btoa(JSON.stringify({ alg: 'HS256', typ: 'JWT' }))
  const body = btoa(JSON.stringify(payload))
  const sig = btoa('dev-bypass-signature')
  return `${header}.${body}.${sig}`
}

export const DEV_ACCESS_TOKEN = encodeJwt(DEV_TOKEN_PAYLOAD)
export const DEV_REFRESH_TOKEN = encodeJwt(DEV_REFRESH_TOKEN_PAYLOAD)

export const DEV_USER: UserInfo = {
  id: 1,
  username: 'dev_admin',
  email: 'dev@localhost',
  role: 'admin',
  is_active: true,
}

export const MOCK_LOGIN_RESPONSE: LoginResponse = {
  access_token: DEV_ACCESS_TOKEN,
  refresh_token: DEV_REFRESH_TOKEN,
  token_type: 'bearer',
  user: { id: 1, username: 'dev_admin', email: 'dev@localhost', role: 'admin' },
}

export const MOCK_REFRESH_RESPONSE: RefreshResponse = {
  access_token: DEV_ACCESS_TOKEN,
  token_type: 'bearer',
}

export const MOCK_REGISTER_RESPONSE = {
  user_id: 1,
  username: 'dev_admin',
  message: '注册成功（开发模式）',
}
