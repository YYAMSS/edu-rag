// ===================== 引用来源 =====================
export interface Citation {
  file_name: string
  course_name: string
}

// ===================== 检索模式 =====================
export type RetrievalMode =
  | 'course_search'
  | 'doc_search'
  | 'question_search'
  | 'knowledge_qa'

// ===================== 对话消息 =====================
export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  citations?: Citation[]
  sourceType?: string
  isStreaming?: boolean
}

// ===================== 查询筛选 =====================
export interface ChatFilters {
  course_id?: number
  project_id?: number
  chapter_name?: string
  question_bank_name?: string
  content_type?: string[]
}

// ===================== 对话请求 =====================
export interface ChatRequest {
  query: string
  mode: RetrievalMode
  session_id?: string
  filters?: ChatFilters
  stream: boolean
}

// ===================== SSE 事件回调 =====================
export interface SSECallbacks {
  onStart?: (data: SSEStartData) => void
  onRetrieval?: (data: SSERetrievalData) => void
  onDelta?: (content: string) => void
  onDone?: (data: SSEDoneData) => void
  onError?: (msg: string) => void
}

// ===================== SSE 事件数据 =====================
export interface SSEStartData {
  session_id: string
  status: string
}

export interface SSERetrievalData {
  sources: Array<{ file_name: string; course_name: string }>
  source_type: string
}

export interface SSEDeltaData {
  content: string
  finish_reason: string | null
}

export interface SSEDoneData {
  content: string
  finish_reason: string
  citations: Citation[]
}

export interface SSEErrorData {
  message: string
}
