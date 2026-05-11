// ===================== 通用分页 =====================
export interface PaginationParams {
  page: number
  page_size: number
}

export interface PaginatedResponse<T> {
  total: number
  items: T[]
}

// ===================== 错误响应 =====================
export interface ApiErrorResponse {
  detail: string
  status_code?: number
}

// ===================== 搜索请求 =====================
export interface CourseSearchRequest {
  keyword: string
  page: number
  page_size: number
}

export interface DocSearchRequest {
  query: string
  filters?: {
    course_id?: number
  }
  top_k: number
}

export interface QuestionSearchRequest {
  keyword: string
  question_type?: string
  question_bank_name?: string
  page: number
  page_size: number
}

// ===================== 历史会话 =====================
export interface HistorySession {
  session_id: string
  first_message: string
  last_message_time: string
  message_count: number
}

export interface HistoryListResponse {
  total: number
  sessions: HistorySession[]
}

// ===================== 会话详情 =====================
export interface HistoryMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  source_type?: string
  citations?: Array<{ file_name: string; course_name: string }>
}

export interface SessionDetailResponse {
  session_id: string
  messages: HistoryMessage[]
  created_at: string
}
