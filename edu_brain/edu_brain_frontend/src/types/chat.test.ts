import { describe, it, expect } from 'vitest'
import type {
  ChatMessage,
  RetrievalMode,
  ChatRequest,
  Citation,
  SSECallbacks,
} from './chat'

describe('ChatMessage', () => {
  it('role should be user, assistant, or system', () => {
    const msgs: ChatMessage[] = [
      { id: '1', role: 'user', content: 'hello', timestamp: '2026-01-01' },
      { id: '2', role: 'assistant', content: 'hi', timestamp: '2026-01-01' },
      { id: '3', role: 'system', content: 'sys', timestamp: '2026-01-01' },
    ]
    expect(msgs).toHaveLength(3)
    expect(msgs[0].role).toBe('user')
    expect(msgs[1].role).toBe('assistant')
    expect(msgs[2].role).toBe('system')
  })

  it('should support optional citations and isStreaming', () => {
    const msg: ChatMessage = {
      id: '1',
      role: 'assistant',
      content: 'answer',
      timestamp: '2026-01-01',
      citations: [{ file_name: 'doc.md', course_name: 'Python' }],
      isStreaming: true,
    }
    expect(msg.citations).toHaveLength(1)
    expect(msg.isStreaming).toBe(true)
  })
})

describe('RetrievalMode', () => {
  it('should accept 4 valid modes', () => {
    const modes: RetrievalMode[] = ['course_search', 'doc_search', 'question_search', 'knowledge_qa']
    expect(modes).toHaveLength(4)
    expect(modes[0]).toBe('course_search')
    expect(modes[3]).toBe('knowledge_qa')
  })
})

describe('ChatRequest', () => {
  it('stream should default to true concept', () => {
    const req: ChatRequest = {
      query: 'test',
      mode: 'knowledge_qa',
      stream: true,
    }
    expect(req.stream).toBe(true)
  })

  it('should support optional session_id and filters', () => {
    const req: ChatRequest = {
      query: 'test',
      mode: 'doc_search',
      session_id: 'uuid-123',
      filters: { course_id: 1, content_type: ['pdf'] },
      stream: false,
    }
    expect(req.session_id).toBe('uuid-123')
    expect(req.filters?.course_id).toBe(1)
  })
})

describe('Citation', () => {
  it('should have file_name and course_name', () => {
    const c: Citation = { file_name: 'intro.md', course_name: 'Python 基础' }
    expect(c.file_name).toBe('intro.md')
    expect(c.course_name).toBe('Python 基础')
  })
})

describe('SSECallbacks', () => {
  it('should accept all callback types', () => {
    const cbs: SSECallbacks = {
      onStart: (data) => { expect(data).toBeDefined() },
      onRetrieval: (data) => { expect(data).toBeDefined() },
      onDelta: (content) => { expect(content).toBeDefined() },
      onDone: (data) => { expect(data).toBeDefined() },
      onError: (msg) => { expect(msg).toBeDefined() },
    }
    // 验证回调存在
    expect(typeof cbs.onStart).toBe('function')
    expect(typeof cbs.onDelta).toBe('function')
    expect(typeof cbs.onError).toBe('function')
  })
})
