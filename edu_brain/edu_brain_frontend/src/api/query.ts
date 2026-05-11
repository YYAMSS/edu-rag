import apiClient from './index'
import type { CourseSearchRequest, DocSearchRequest, QuestionSearchRequest, PaginatedResponse } from '@/types/api'

/** POST /api/v1/search/courses */
export function searchCourses(data: CourseSearchRequest): Promise<PaginatedResponse<unknown>> {
  return apiClient.post('/search/courses', data).then((res) => res.data)
}

/** POST /api/v1/search/documents */
export function searchDocuments(data: DocSearchRequest): Promise<{ results: unknown[] }> {
  return apiClient.post('/search/documents', data).then((res) => res.data)
}

/** POST /api/v1/search/questions */
export function searchQuestions(data: QuestionSearchRequest): Promise<PaginatedResponse<unknown>> {
  return apiClient.post('/search/questions', data).then((res) => res.data)
}
