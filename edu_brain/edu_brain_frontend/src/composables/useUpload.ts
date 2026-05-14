import { ref } from 'vue'
import * as uploadApi from '@/api/upload'
import type { UploadFormData } from '@/types/ingest'

// 支持的文件扩展名
const ALLOWED_EXTENSIONS = [
  '.pdf', '.doc', '.docx', '.ppt', '.pptx',
  '.md', '.txt', '.html', '.htm',
  '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp',
  '.zip',
]

// 单文件最大 50MB
const MAX_FILE_SIZE = 50 * 1024 * 1024

// 单次最多 20 个文件
const MAX_FILE_COUNT = 20

export function validateFileFormat(file: File): boolean {
  const name = file.name.toLowerCase()
  return ALLOWED_EXTENSIONS.some((ext) => name.endsWith(ext))
}

export function validateFileSize(file: File): boolean {
  return file.size <= MAX_FILE_SIZE
}

export function validateFileCount(count: number): boolean {
  return count <= MAX_FILE_COUNT
}

export function useUpload() {
  const files = ref<File[]>([])
  const uploading = ref(false)
  const uploadProgress = ref(0)
  const error = ref<string | null>(null)

  function addFiles(newFiles: File[]) {
    const warnings: string[] = []

    for (const f of newFiles) {
      if (!validateFileFormat(f)) {
        warnings.push(`${f.name}: 不支持的文件格式`)
        continue
      }
      if (!validateFileSize(f)) {
        warnings.push(`${f.name}: 文件超过 50MB 限制`)
        continue
      }
      if (!validateFileCount(files.value.length + 1)) {
        warnings.push(`单次最多上传 ${MAX_FILE_COUNT} 个文件`)
        break
      }
      files.value.push(f)
    }

    return warnings
  }

  function removeFile(index: number) {
    files.value.splice(index, 1)
  }

  async function upload(metadata: Omit<UploadFormData, 'files'>): Promise<number | null> {
    if (files.value.length === 0) {
      error.value = '请先选择文件'
      return null
    }

    uploading.value = true
    error.value = null
    uploadProgress.value = 0

    try {
      const formData = new FormData()
      files.value.forEach((f) => formData.append('files', f))
      formData.append('task_name', metadata.task_name)
      formData.append('content_type', metadata.content_type)
      if (metadata.course_id !== undefined) formData.append('course_id', String(metadata.course_id))
      if (metadata.project_id !== undefined) formData.append('project_id', String(metadata.project_id))
      if (metadata.chapter_name) formData.append('chapter_name', metadata.chapter_name)
      if (metadata.question_bank_name) formData.append('question_bank_name', metadata.question_bank_name)

      const result = await uploadApi.uploadFiles(formData, (pct) => {
        uploadProgress.value = pct
      })
      return result
    } catch (err: unknown) {
      error.value = (err as Error).message || '上传失败'
      return null
    } finally {
      uploading.value = false
    }
  }

  return {
    files,
    uploading,
    uploadProgress,
    error,
    addFiles,
    removeFile,
    upload,
  }
}
