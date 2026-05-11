import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { isTokenExpired } from '@/composables/useAuth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    name: 'Query',
    component: () => import('@/views/QueryView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/ingest',
    name: 'Ingest',
    component: () => import('@/views/IngestView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('@/views/HistoryView.vue'),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// ===================== 全局前置导航守卫 =====================
router.beforeEach(async (to, _from, next) => {
  const accessToken = localStorage.getItem('access_token')
  const refreshToken = localStorage.getItem('refresh_token')
  const isAuthRoute = to.path === '/login' || to.path === '/register'

  // 已登录访问登录/注册页 → 重定向到首页
  if (isAuthRoute && accessToken && !isTokenExpired(accessToken)) {
    return next('/')
  }

  // 公开路由 → 放行
  if (to.meta.requiresAuth === false) {
    return next()
  }

  // 需要认证 + token 有效 → 放行
  if (accessToken && !isTokenExpired(accessToken)) {
    return next()
  }

  // 需要认证 + token 过期 + 有 refreshToken → 自动刷新
  if (accessToken && isTokenExpired(accessToken) && refreshToken) {
    try {
      const { default: axios } = await import('axios')
      const { data } = await axios.post('/api/v1/auth/refresh', { refresh_token: refreshToken })
      localStorage.setItem('access_token', data.access_token)
      return next()
    } catch {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
    }
  }

  // 需要认证 + 无 token → 重定向到登录
  return next(`/login?redirect=${encodeURIComponent(to.fullPath)}`)
})

export default router
