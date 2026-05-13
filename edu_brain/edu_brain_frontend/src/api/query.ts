import apiClient from './index'
import type { CourseSearchRequest, DocSearchRequest, QuestionSearchRequest } from '@/types/api'

export interface SearchResults<T> {
  total: number
  items: T[]
}

export interface DocSearchResults<T> {
  results: T[]
}

/** POST /api/v1/search/courses — body: {query, top_k, threshold?} */
export function searchCourses(data: CourseSearchRequest): Promise<SearchResults<unknown>> {
  return apiClient.post('/search/courses', data).then((res) => res.data)
}

/** POST /api/v1/search/documents — body: {query, top_k, threshold?, course_id?, content_type?} */
export function searchDocuments(data: DocSearchRequest): Promise<DocSearchResults<unknown>> {
  return apiClient.post('/search/documents', data).then((res) => res.data)
}

/** POST /api/v1/search/questions — body: {query, top_k, threshold?, course_id?, question_type?, difficulty?, question_bank_name?} */
export function searchQuestions(data: QuestionSearchRequest): Promise<SearchResults<unknown>> {
  return apiClient.post('/search/questions', data).then((res) => res.data)
}
