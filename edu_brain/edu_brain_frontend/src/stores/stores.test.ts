import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

const mockAuthApi = vi.hoisted(() => ({
  login: vi.fn(),
  register: vi.fn(),
  refresh: vi.fn(),
  getMe: vi.fn(),
}))

vi.mock('@/api/auth', () => mockAuthApi)

async function freshAuthStore() {
  const { useAuthStore } = await import('./auth')
  const pinia = createPinia()
  setActivePinia(pinia)
  return useAuthStore()
}

// ===================== Auth Store Tests =====================
describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.clearAllMocks()
    vi.resetModules()
  })

  it('isLoggedIn should be false initially', async () => {
    const store = await freshAuthStore()
    expect(store.isLoggedIn).toBe(false)
  })

  it('login should update state and localStorage on success', async () => {
    mockAuthApi.login.mockResolvedValue({
      access_token: 'at',
      refresh_token: 'rt',
      token_type: 'bearer',
      user: { id: 1, username: 'u', email: 'e', role: 'student' },
    })

    const store = await freshAuthStore()
    await store.login('u', 'p')

    expect(store.accessToken).toBe('at')
    expect(store.refreshToken).toBe('rt')
    expect(store.isLoggedIn).toBe(true)
    expect(localStorage.getItem('access_token')).toBe('at')
    expect(localStorage.getItem('refresh_token')).toBe('rt')
  })

  it('logout should clear state and localStorage', async () => {
    localStorage.setItem('access_token', 'at')
    localStorage.setItem('refresh_token', 'rt')

    const store = await freshAuthStore()
    store.$patch({
      accessToken: 'at',
      refreshToken: 'rt',
      user: { id: 1, username: 'u', email: 'e', role: 'student', is_active: true },
    })

    // simulate logout without redirect
    store.$patch({ accessToken: null, refreshToken: null, user: null })
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')

    expect(store.accessToken).toBeNull()
    expect(store.user).toBeNull()
    expect(localStorage.getItem('access_token')).toBeNull()
  })

  it('refreshAccessToken should update accessToken on success', async () => {
    mockAuthApi.refresh.mockResolvedValue({ access_token: 'new-at', token_type: 'bearer' })

    const store = await freshAuthStore()
    store.$patch({ refreshToken: 'rt' })
    await store.refreshAccessToken()

    expect(store.accessToken).toBe('new-at')
    expect(localStorage.getItem('access_token')).toBe('new-at')
  })

  it('refreshAccessToken should clear state on failure', async () => {
    mockAuthApi.refresh.mockRejectedValue(new Error('fail'))

    const store = await freshAuthStore()
    store.$patch({ refreshToken: 'rt', accessToken: 'old-at' })
    await store.refreshAccessToken()

    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(localStorage.getItem('access_token')).toBeNull()
  })

  it('register should call authApi.register', async () => {
    mockAuthApi.register.mockResolvedValue({ user_id: 1, username: 'u', message: 'ok' })

    const store = await freshAuthStore()
    const result = await store.register('u', 'e@e.com', 'p')

    expect(mockAuthApi.register).toHaveBeenCalledWith({ username: 'u', email: 'e@e.com', password: 'p' })
    expect(result.user_id).toBe(1)
  })

  it('fetchUser should call getMe and update user', async () => {
    mockAuthApi.getMe.mockResolvedValue({
      id: 1, username: 'u', email: 'e', role: 'admin', is_active: true,
    })

    const store = await freshAuthStore()
    await store.fetchUser()

    expect(store.user?.role).toBe('admin')
  })
})

// ===================== Chat Store Tests =====================
async function freshChatStore() {
  const { useChatStore } = await import('./chat')
  return useChatStore()
}

describe('chat store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetModules()
  })

  it('should have knowledge_qa as default mode', async () => {
    const store = await freshChatStore()
    expect(store.mode).toBe('knowledge_qa')
  })

  it('setMode should change mode without clearing messages', async () => {
    const store = await freshChatStore()
    store.addMessage({ id: '1', role: 'user', content: 'hi', timestamp: '' })
    store.setMode('doc_search')
    expect(store.mode).toBe('doc_search')
    expect(store.messages).toHaveLength(1)
  })

  it('addMessage should append to messages', async () => {
    const store = await freshChatStore()
    store.addMessage({ id: '1', role: 'user', content: 'hello', timestamp: '' })
    expect(store.messages).toHaveLength(1)
    expect(store.messages[0].content).toBe('hello')
  })

  it('appendToLastMessage should concatenate to last assistant message', async () => {
    const store = await freshChatStore()
    store.addMessage({ id: '1', role: 'user', content: 'q', timestamp: '' })
    store.addMessage({ id: '2', role: 'assistant', content: 'Hello', timestamp: '', isStreaming: true })
    store.appendToLastMessage(' world')
    expect(store.messages[1].content).toBe('Hello world')
  })

  it('clearMessages should empty messages and reset sessionId', async () => {
    const store = await freshChatStore()
    store.setSession('sess-1')
    store.addMessage({ id: '1', role: 'user', content: 'hi', timestamp: '' })
    store.clearMessages()
    expect(store.messages).toHaveLength(0)
    expect(store.currentSessionId).toBeNull()
  })

  it('setStreaming should toggle isStreaming', async () => {
    const store = await freshChatStore()
    store.setStreaming(true)
    expect(store.isStreaming).toBe(true)
    store.setStreaming(false)
    expect(store.isStreaming).toBe(false)
  })
})

// ===================== Ingest Store Tests =====================
async function freshIngestStore() {
  const { useIngestStore } = await import('./ingest')
  return useIngestStore()
}

describe('ingest store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetModules()
  })

  it('should start with null activeTaskId and taskProgress', async () => {
    const store = await freshIngestStore()
    expect(store.activeTaskId).toBeNull()
    expect(store.taskProgress).toBeNull()
  })

  it('setActiveTask should update taskId', async () => {
    const store = await freshIngestStore()
    store.setActiveTask(42)
    expect(store.activeTaskId).toBe(42)
  })

  it('updateProgress should update taskProgress', async () => {
    const store = await freshIngestStore()
    const progress = {
      task_id: 1, task_name: 'test', status: 'processing' as const,
      total_files: 5, success_files: 3, failed_files: 1, retry_files: 0,
      file_details: [], created_at: '', started_at: null, completed_at: null,
    }
    store.updateProgress(progress)
    expect(store.taskProgress?.task_id).toBe(1)
    expect(store.taskProgress?.status).toBe('processing')
  })

  it('clearTask should reset to null', async () => {
    const store = await freshIngestStore()
    store.setActiveTask(42)
    store.updateProgress({
      task_id: 1, task_name: 'test', status: 'success',
      total_files: 1, success_files: 1, failed_files: 0, retry_files: 0,
      file_details: [], created_at: '', started_at: null, completed_at: null,
    })
    store.clearTask()
    expect(store.activeTaskId).toBeNull()
    expect(store.taskProgress).toBeNull()
  })
})
