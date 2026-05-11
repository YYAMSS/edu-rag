import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { nextTick } from 'vue'

// ===================== useAuth tests =====================
describe('useAuth utils', () => {
  it('parseJwtPayload should decode a valid JWT', async () => {
    const { parseJwtPayload } = await import('./useAuth')
    // Create a simple JWT: header.payload.signature
    const header = btoa(JSON.stringify({ alg: 'HS256' }))
    const payload = btoa(JSON.stringify({ exp: 2000000000, sub: 'user' }))
    const token = `${header}.${payload}.sig`
    const result = parseJwtPayload(token)
    expect(result?.exp).toBe(2000000000)
  })

  it('parseJwtPayload should return null for invalid token', async () => {
    const { parseJwtPayload } = await import('./useAuth')
    expect(parseJwtPayload('invalid')).toBeNull()
    expect(parseJwtPayload('')).toBeNull()
  })

  it('isTokenExpired should return true for expired token', async () => {
    const { isTokenExpired } = await import('./useAuth')
    const header = btoa(JSON.stringify({ alg: 'HS256' }))
    const payload = btoa(JSON.stringify({ exp: 1000 })) // very old
    const token = `${header}.${payload}.sig`
    expect(isTokenExpired(token)).toBe(true)
  })

  it('isTokenExpired should return false for future token', async () => {
    const { isTokenExpired } = await import('./useAuth')
    const header = btoa(JSON.stringify({ alg: 'HS256' }))
    const futureExp = Math.floor(Date.now() / 1000) + 3600
    const payload = btoa(JSON.stringify({ exp: futureExp }))
    const token = `${header}.${payload}.sig`
    expect(isTokenExpired(token)).toBe(false)
  })
})

// ===================== usePagination tests =====================
describe('usePagination', () => {
  it('should have default page 1 and pageSize 10', async () => {
    const { usePagination } = await import('./usePagination')
    const pag = usePagination()
    expect(pag.currentPage.value).toBe(1)
    expect(pag.pageSize.value).toBe(10)
    expect(pag.total.value).toBe(0)
  })

  it('totalPages should compute correctly', async () => {
    const { usePagination } = await import('./usePagination')
    const pag = usePagination()
    pag.total.value = 25
    expect(pag.totalPages.value).toBe(3)
  })

  it('setPage should update currentPage', async () => {
    const { usePagination } = await import('./usePagination')
    const pag = usePagination()
    pag.setPage(3)
    expect(pag.currentPage.value).toBe(3)
  })

  it('setPageSize should reset to page 1', async () => {
    const { usePagination } = await import('./usePagination')
    const pag = usePagination()
    pag.setPage(5)
    pag.setPageSize(20)
    expect(pag.pageSize.value).toBe(20)
    expect(pag.currentPage.value).toBe(1)
  })

  it('reset should go back to page 1', async () => {
    const { usePagination } = await import('./usePagination')
    const pag = usePagination()
    pag.setPage(4)
    pag.reset()
    expect(pag.currentPage.value).toBe(1)
  })

  it('paginationProps should be Element Plus compatible', async () => {
    const { usePagination } = await import('./usePagination')
    const pag = usePagination(20)
    pag.total.value = 50
    const props = pag.paginationProps.value
    expect(props.currentPage).toBe(1)
    expect(props.pageSize).toBe(20)
    expect(props.total).toBe(50)
    expect(props.layout).toContain('total')
  })
})

// ===================== useUpload validation tests =====================
describe('useUpload validators', () => {
  it('validateFileFormat should accept pdf', async () => {
    const { validateFileFormat } = await import('./useUpload')
    expect(validateFileFormat(new File([], 'test.pdf', { type: 'application/pdf' }))).toBe(true)
  })

  it('validateFileFormat should accept docx', async () => {
    const { validateFileFormat } = await import('./useUpload')
    expect(validateFileFormat(new File([], 'test.docx'))).toBe(true)
  })

  it('validateFileFormat should accept md', async () => {
    const { validateFileFormat } = await import('./useUpload')
    expect(validateFileFormat(new File([], 'readme.md'))).toBe(true)
  })

  it('validateFileFormat should reject .exe', async () => {
    const { validateFileFormat } = await import('./useUpload')
    expect(validateFileFormat(new File([], 'virus.exe'))).toBe(false)
  })

  it('validateFileSize should reject files > 50MB', async () => {
    const { validateFileSize } = await import('./useUpload')
    const largeFile = new File([], 'big.pdf')
    Object.defineProperty(largeFile, 'size', { value: 51 * 1024 * 1024 })
    expect(validateFileSize(largeFile)).toBe(false)
  })

  it('validateFileCount should reject more than 20', async () => {
    const { validateFileCount } = await import('./useUpload')
    expect(validateFileCount(21)).toBe(false)
    expect(validateFileCount(20)).toBe(true)
  })

  it('addFiles should filter invalid files and return warnings', async () => {
    const { useUpload } = await import('./useUpload')
    const { addFiles, files } = useUpload()
    const goodFile = new File(['a'], 'test.pdf', { type: 'application/pdf' })
    const badFile = new File(['b'], 'virus.exe')

    const warnings = addFiles([goodFile, badFile])
    expect(files.value).toHaveLength(1)
    expect(files.value[0].name).toBe('test.pdf')
    expect(warnings).toHaveLength(1)
    expect(warnings[0]).toContain('不支持的文件格式')
  })

  it('removeFile should remove file at index', async () => {
    const { useUpload } = await import('./useUpload')
    const { addFiles, removeFile, files } = useUpload()
    addFiles([
      new File(['a'], 'a.pdf'),
      new File(['b'], 'b.pdf'),
    ])
    expect(files.value).toHaveLength(2)
    removeFile(0)
    expect(files.value).toHaveLength(1)
    expect(files.value[0].name).toBe('b.pdf')
  })
})

// ===================== useTaskPolling tests =====================
describe('useTaskPolling', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('startPolling should set isPolling to true', async () => {
    vi.mock('@/api/tasks', () => ({
      getTaskStatus: vi.fn().mockResolvedValue({
        task_id: 1, task_name: 't', status: 'processing',
        total_files: 10, success_files: 5, failed_files: 0, retry_files: 0,
        file_details: [], created_at: '', started_at: null, completed_at: null,
      }),
      getTasks: vi.fn(),
    }))

    const { useTaskPolling } = await import('./useTaskPolling')
    const { startPolling, isPolling } = useTaskPolling()
    startPolling(1)

    expect(isPolling.value).toBe(true)
  })

  it('stopPolling should set isPolling to false', async () => {
    const { useTaskPolling } = await import('./useTaskPolling')
    const { startPolling, stopPolling, isPolling } = useTaskPolling()
    startPolling(1)
    stopPolling()
    expect(isPolling.value).toBe(false)
  })
})
