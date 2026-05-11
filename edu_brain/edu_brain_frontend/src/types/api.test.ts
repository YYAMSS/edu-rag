import { describe, it, expect } from 'vitest'
import type {
  PaginationParams,
  PaginatedResponse,
  ApiErrorResponse,
  HistorySession,
  SessionDetailResponse,
} from './api'

describe('PaginationParams', () => {
  it('should have page and page_size as number', () => {
    const p: PaginationParams = { page: 1, page_size: 10 }
    expect(p.page).toBe(1)
    expect(p.page_size).toBe(10)
  })
})

describe('PaginatedResponse', () => {
  it('should infer generic type correctly', () => {
    const res: PaginatedResponse<string> = { total: 2, items: ['a', 'b'] }
    expect(res.total).toBe(2)
    expect(res.items).toHaveLength(2)
    expect(typeof res.items[0]).toBe('string')
  })

  it('should work with complex item type', () => {
    const res: PaginatedResponse<{ id: number }> = { total: 1, items: [{ id: 1 }] }
    expect(res.items[0].id).toBe(1)
  })
})

describe('ApiErrorResponse', () => {
  it('should have detail and optional status_code', () => {
    const err: ApiErrorResponse = { detail: 'Not Found', status_code: 404 }
    expect(err.detail).toBe('Not Found')
    expect(err.status_code).toBe(404)
  })

  it('status_code should be optional', () => {
    const err: ApiErrorResponse = { detail: 'Error' }
    expect(err.status_code).toBeUndefined()
  })
})

describe('HistorySession', () => {
  it('should have correct field types', () => {
    const s: HistorySession = {
      session_id: 'uuid',
      first_message: 'Hello?',
      last_message_time: '2026-05-09T10:00:00Z',
      message_count: 5,
    }
    expect(s.session_id).toBe('uuid')
    expect(typeof s.first_message).toBe('string')
    expect(typeof s.message_count).toBe('number')
  })
})

describe('SessionDetailResponse', () => {
  it('should have session_id, messages, created_at', () => {
    const s: SessionDetailResponse = {
      session_id: 'uuid',
      messages: [
        { role: 'user', content: 'q', timestamp: '2026-01-01' },
        { role: 'assistant', content: 'a', timestamp: '2026-01-01' },
      ],
      created_at: '2026-01-01',
    }
    expect(s.messages).toHaveLength(2)
    expect(s.messages[0].role).toBe('user')
    expect(s.messages[1].role).toBe('assistant')
  })
})
