import apiClient from './index'
import type { HistoryListResponse, PaginationParams, SessionDetailResponse } from '@/types/api'

/** GET /api/v1/history — 会话列表（分页） */
export function getSessions(params: PaginationParams): Promise<HistoryListResponse> {
  return apiClient.get('/history', { params }).then((res) => res.data)
}

/** GET /api/v1/history/{session_id} — 会话详情 */
export function getSessionDetail(sessionId: string): Promise<SessionDetailResponse> {
  return apiClient.get(`/history/${sessionId}`).then((res) => res.data)
}

/** DELETE /api/v1/history/{session_id} → 204 No Content */
export function deleteSession(sessionId: string): Promise<void> {
  return apiClient.delete(`/history/${sessionId}`)
}
