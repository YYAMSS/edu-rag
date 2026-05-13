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
  query: string
  top_k: number
  threshold?: number
}

export interface DocSearchRequest {
  query: string
  top_k: number
  threshold?: number
  course_id?: number
  content_type?: string
}

export interface QuestionSearchRequest {
  query: string
  top_k: number
  threshold?: number
  course_id?: number
  question_type?: string
  difficulty?: string
  question_bank_name?: string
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
