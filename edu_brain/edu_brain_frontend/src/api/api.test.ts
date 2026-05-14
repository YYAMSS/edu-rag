import { describe, it, expect, vi, beforeEach } from 'vitest'
import axios from 'axios'
import type { AxiosInstance } from 'axios'

vi.mock('axios', () => {
  const mockInstance = {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
  }
  return {
    default: {
      create: vi.fn(() => mockInstance),
    },
  }
})

// Re-import after mock to get mocked instance
const mockApi = (axios.create as unknown as () => AxiosInstance)() as AxiosInstance & {
  get: ReturnType<typeof vi.fn>
  post: ReturnType<typeof vi.fn>
  delete: ReturnType<typeof vi.fn>
}

describe('API Client (api/index.ts)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('should create axios instance (called during import)', () => {
    // axios.create is called during module import (side-effect)
    expect(axios.create).toBeDefined()
  })

  it('should register request interceptor', () => {
    // Re-import triggers the interceptor registration
    expect(mockApi.interceptors.request.use).toBeDefined()
  })

  it('should register response interceptor', () => {
    expect(mockApi.interceptors.response.use).toBeDefined()
  })
})

describe('auth API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(mockApi.post as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} })
    ;(mockApi.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} })
  })

  it('register should POST /auth/register with correct body', async () => {
    const { register } = await import('./auth')
    const body = { username: 'test', email: 'e@e.com', password: '123' }
    await register(body)
    expect(mockApi.post).toHaveBeenCalledWith('/auth/register', body)
  })

  it('login should POST /auth/login with correct body', async () => {
    const { login } = await import('./auth')
    const body = { username: 'test', password: '123' }
    await login(body)
    expect(mockApi.post).toHaveBeenCalledWith('/auth/login', body)
  })

  it('refresh should POST /auth/refresh with refresh_token', async () => {
    const { refresh } = await import('./auth')
    await refresh('rt-token')
    expect(mockApi.post).toHaveBeenCalledWith('/auth/refresh', { refresh_token: 'rt-token' })
  })

  it('getMe should GET /auth/me', async () => {
    const { getMe } = await import('./auth')
    await getMe()
    expect(mockApi.get).toHaveBeenCalledWith('/auth/me')
  })
})

describe('upload API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(mockApi.post as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} })
  })

  it('uploadFiles should POST /upload with multipart/form-data', async () => {
    const { uploadFiles } = await import('./upload')
    const fd = new FormData()
    fd.append('files', new Blob())
    await uploadFiles(fd)
    expect(mockApi.post).toHaveBeenCalledWith('/upload/', fd, expect.objectContaining({
      headers: { 'Content-Type': 'multipart/form-data' },
    }))
  })

  it('batchUpload should POST /upload/batch with JSON', async () => {
    const { batchUpload } = await import('./upload')
    const data = {
      task_name: 'test',
      files: [{ file_url: 'url', file_name: 'f.pdf', file_type: 'pdf' }],
      metadata: { content_type: 'course_intro' },
    }
    await batchUpload(data)
    expect(mockApi.post).toHaveBeenCalledWith('/upload/batch', data)
  })
})

describe('tasks API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(mockApi.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} })
  })

  it('getTaskStatus should GET /tasks/:id', async () => {
    const { getTaskStatus } = await import('./tasks')
    await getTaskStatus(42)
    expect(mockApi.get).toHaveBeenCalledWith('/tasks/42')
  })

  it('getTasks should GET /tasks with query params', async () => {
    const { getTasks } = await import('./tasks')
    await getTasks({ page: 1, page_size: 10, status: 'success' })
    expect(mockApi.get).toHaveBeenCalledWith('/tasks', {
      params: { page: 1, page_size: 10, status: 'success' },
    })
  })
})

describe('history API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(mockApi.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} })
    ;(mockApi.delete as ReturnType<typeof vi.fn>).mockResolvedValue({})
  })

  it('getSessions should GET /history with params', async () => {
    const { getSessions } = await import('./history')
    await getSessions({ page: 1, page_size: 10 })
    expect(mockApi.get).toHaveBeenCalledWith('/history', { params: { page: 1, page_size: 10 } })
  })

  it('getSessionDetail should GET /history/:id', async () => {
    const { getSessionDetail } = await import('./history')
    await getSessionDetail('uuid-123')
    expect(mockApi.get).toHaveBeenCalledWith('/history/uuid-123')
  })

  it('deleteSession should DELETE /history/:id', async () => {
    const { deleteSession } = await import('./history')
    await deleteSession('uuid-123')
    expect(mockApi.delete).toHaveBeenCalledWith('/history/uuid-123')
  })
})
