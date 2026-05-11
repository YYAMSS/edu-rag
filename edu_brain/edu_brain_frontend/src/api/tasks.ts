import apiClient from './index'
import type { TaskStatusResponse } from '@/types/ingest'
import type { PaginatedResponse, PaginationParams } from '@/types/api'

/** GET /api/v1/tasks/{task_id} */
export function getTaskStatus(taskId: number): Promise<TaskStatusResponse> {
  return apiClient.get(`/tasks/${taskId}`).then((res) => res.data)
}

/** GET /api/v1/tasks — 历史任务列表（分页） */
export function getTasks(
  params: PaginationParams & { status?: string },
): Promise<PaginatedResponse<TaskStatusResponse>> {
  return apiClient.get('/tasks', { params }).then((res) => res.data)
}
