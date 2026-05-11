import { useAuthStore } from '@/stores/auth'

/**
 * 解析 JWT payload（不验证签名）
 */
export function parseJwtPayload(token: string): { exp: number } | null {
  try {
    const base64Url = token.split('.')[1]
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join(''),
    )
    return JSON.parse(jsonPayload)
  } catch {
    return null
  }
}

/**
 * 判断 JWT token 是否已过期
 */
export function isTokenExpired(token: string): boolean {
  const payload = parseJwtPayload(token)
  if (!payload || !payload.exp) return true
  // exp 是秒级时间戳，对比时加 10s 缓冲
  return payload.exp * 1000 < Date.now() - 10_000
}

/**
 * 获取有效 token：有效直接返回 / 过期自动刷新 / 无 token 返回 null
 */
export async function getValidToken(): Promise<string | null> {
  const authStore = useAuthStore()
  const token = authStore.accessToken

  if (token && !isTokenExpired(token)) {
    return token
  }

  if (token && isTokenExpired(token) && authStore.refreshToken) {
    try {
      await authStore.refreshAccessToken()
      return authStore.accessToken
    } catch {
      return null
    }
  }

  return null
}

export function useAuth() {
  const authStore = useAuthStore()

  return {
    isLoggedIn: authStore.isLoggedIn,
    user: authStore.user,
    getValidToken,
    isTokenExpired,
    parseJwtPayload,
  }
}
