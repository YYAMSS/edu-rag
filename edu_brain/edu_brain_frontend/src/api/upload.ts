import apiClient from './index'
import type { BatchUploadRequest, UploadResponse } from '@/types/ingest'

/** POST /api/v1/upload — multipart/form-data */
export function uploadFiles(data: FormData): Promise<UploadResponse> {
  return apiClient
    .post('/upload/', data, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    .then((res) => res.data)
}

/** POST /api/v1/upload/batch — application/json */
export function batchUpload(data: BatchUploadRequest): Promise<{ task_id: number }> {
  return apiClient.post('/upload/batch', data).then((res) => res.data)
}
