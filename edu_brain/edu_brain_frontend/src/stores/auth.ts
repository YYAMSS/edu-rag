import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as authApi from '@/api/auth'
import type { UserInfo } from '@/types/user'

export const useAuthStore = defineStore('auth', () => {
  // ===================== State =====================
  const accessToken = ref<string | null>(null)
  const refreshToken = ref<string | null>(null)
  const user = ref<UserInfo | null>(null)

  // ===================== Getters =====================
  const isLoggedIn = computed(() => !!accessToken.value && !!user.value)

  // ===================== Actions =====================
  async function login(username: string, password: string) {
    const res = await authApi.login({ username, password })
    accessToken.value = res.access_token
    refreshToken.value = res.refresh_token
    localStorage.setItem('access_token', res.access_token)
    localStorage.setItem('refresh_token', res.refresh_token)
    user.value = {
      id: res.user.id,
      username: res.user.username,
      email: res.user.email,
      role: res.user.role as UserInfo['role'],
      is_active: true,
    }
  }

  async function reg(username: string, email: string, password: string) {
    return await authApi.register({ username, email, password })
  }

  async function refreshAccessToken() {
    try {
      if (!refreshToken.value) throw new Error('No refresh token')
      const res = await authApi.refresh(refreshToken.value)
      accessToken.value = res.access_token
      localStorage.setItem('access_token', res.access_token)
    } catch {
      await performLogout()
    }
  }

  async function fetchUser() {
    const u = await authApi.getMe()
    user.value = u
  }

  async function performLogout() {
    accessToken.value = null
    refreshToken.value = null
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  function logout() {
    performLogout()
    window.location.href = '/login'
  }

  function initAuth() {
    const at = localStorage.getItem('access_token')
    const rt = localStorage.getItem('refresh_token')
    if (at) {
      accessToken.value = at
      refreshToken.value = rt
      // 应用启动时恢复登录状态
      fetchUser().catch(() => {
        // token 无效，尝试刷新
        if (rt) {
          refreshAccessToken().then(() => fetchUser()).catch(() => performLogout())
        } else {
          performLogout()
        }
      })
    }
  }

  return {
    accessToken,
    refreshToken,
    user,
    isLoggedIn,
    login,
    register: reg,
    refreshAccessToken,
    fetchUser,
    logout,
    initAuth,
  }
})
