/// <reference types="vitest/config" />
import { defineConfig, type Plugin } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

// Mock auth API 中间件 — 开发模式下绕过认证
function mockAuthPlugin(): Plugin {
  const mockTokenPayload = JSON.stringify({
    sub: '1',
    username: 'dev_admin',
    email: 'dev@localhost',
    role: 'admin',
    iat: Math.floor(Date.now() / 1000),
    exp: Math.floor(Date.now() / 1000) + 86400 * 365,
  })
  const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url')
  const body = Buffer.from(mockTokenPayload).toString('base64url')
  const sig = Buffer.from('dev-bypass-signature').toString('base64url')
  const mockToken = `${header}.${body}.${sig}`

  const loginResponse = JSON.stringify({
    access_token: mockToken,
    refresh_token: mockToken,
    token_type: 'bearer',
    user: { id: 1, username: 'dev_admin', email: 'dev@localhost', role: 'admin' },
  })
  const userResponse = JSON.stringify({
    id: 1, username: 'dev_admin', email: 'dev@localhost',
    role: 'admin', is_active: true,
  })
  const registerResponse = JSON.stringify({
    user_id: 1, username: 'dev_admin',
    message: '注册成功（开发模式）',
  })
  const refreshResponse = JSON.stringify({
    access_token: mockToken,
    token_type: 'bearer',
  })

  return {
    name: 'dev-mock-auth',
    configureServer(server) {
      server.middlewares.use('/api/v1/auth', (req, res, next) => {
        const url = new URL(req.url ?? '/', `http://${req.headers.host}`)
        res.setHeader('Content-Type', 'application/json')

        if (req.method === 'POST' && url.pathname === '/login') {
          res.statusCode = 200
          res.end(loginResponse)
        } else if (req.method === 'POST' && url.pathname === '/register') {
          res.statusCode = 201
          res.end(registerResponse)
        } else if (req.method === 'POST' && url.pathname === '/refresh') {
          res.statusCode = 200
          res.end(refreshResponse)
        } else if (req.method === 'GET' && url.pathname === '/me') {
          res.statusCode = 200
          res.end(userResponse)
        } else {
          next()
        }
      })
    },
  }
}

export default defineConfig({
  plugins: [vue(), mockAuthPlugin()],
  css: {
    preprocessorOptions: {
      scss: {
        additionalData: `@use "@/assets/styles/variables.scss" as *;\n`,
      },
    },
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    proxy: {
      '/api/v1/upload': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
      '/api/v1/tasks': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
      '/api/v1/query': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
      '/api/v1/search': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
      '/api/v1/history': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
      '/api/v1/files': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
  },
})
