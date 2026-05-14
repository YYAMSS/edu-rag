// ===================== 文件处理阶段 =====================
export type FileStage =
  | 'pending'
  | 'saving'
  | 'parsing'
  | 'segmenting'
  | 'semantic_splitting'
  | 'embedding'
  | 'storing'
  | 'success'
  | 'failed'
  | 'retrying'

// ===================== 任务整体状态 =====================
export type TaskStatus =
  | 'pending'
  | 'processing'
  | 'partial_success'
  | 'success'
  | 'failed'

// ===================== 单个文件进度 =====================
export interface FileProgress {
  document_id: number
  file_name: string
  status: string
  stage: string
  progress: number
  error?: string
}

// ===================== 任务状态响应 =====================
export interface TaskStatusResponse {
  task_id: number
  task_name: string
  status: TaskStatus
  total_files: number
  success_files: number
  failed_files: number
  retry_files: number
  file_details: FileProgress[]
  created_at: string
  started_at: string | null
  completed_at: string | null
}

// ===================== 内容类型 =====================
export type ContentType = 'course_intro' | 'doc_fragment' | 'project_material' | 'question'

export const CONTENT_TYPE_LABELS: Record<ContentType, string> = {
  course_intro: '课程介绍',
  doc_fragment: '文档片段',
  project_material: '项目资料',
  question: '题目',
}

// ===================== 上传响应 =====================
export interface UploadedFileInfo {
  id: number
  file_name: string
  file_type: string
  parse_status: string
}

export interface UploadResponse {
  task_id: number
  uploaded_files: UploadedFileInfo[]
  message: string
}

// ===================== 上传表单数据 =====================
export interface UploadFormData {
  files: File[]
  task_name: string
  content_type: string
  course_id?: number
  project_id?: number
  chapter_name?: string
  question_bank_name?: string
}

// ===================== 批量上传 =====================
export interface BatchFileItem {
  file_url: string
  file_name: string
  file_type: string
}

export interface BatchUploadRequest {
  task_name: string
  files: BatchFileItem[]
  metadata: {
    content_type: string
    course_id?: number
    chapter_name?: string
  }
}
