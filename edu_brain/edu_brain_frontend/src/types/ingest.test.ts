import { describe, it, expect } from 'vitest'
import type {
  FileStage,
  TaskStatus,
  FileProgress,
  TaskStatusResponse,
  ContentType,
} from './ingest'

describe('FileStage', () => {
  it('should cover 10 stages', () => {
    const stages: FileStage[] = [
      'pending', 'saving', 'parsing', 'segmenting',
      'semantic_splitting', 'embedding', 'storing',
      'success', 'failed', 'retrying',
    ]
    expect(stages).toHaveLength(10)
    expect(stages[0]).toBe('pending')
    expect(stages[9]).toBe('retrying')
  })
})

describe('TaskStatus', () => {
  it('should cover 5 statuses', () => {
    const statuses: TaskStatus[] = ['pending', 'processing', 'partial_success', 'success', 'failed']
    expect(statuses).toHaveLength(5)
    expect(statuses.includes('success')).toBe(true)
    expect(statuses.includes('failed')).toBe(true)
  })
})

describe('FileProgress', () => {
  it('should have required fields and optional error_message', () => {
    const fp: FileProgress = { file_id: 1, file_name: 'test.pdf', status: 'pending', stage: 'pending' }
    expect(fp.file_id).toBe(1)
    expect(fp.stage).toBe('pending')

    const fpErr: FileProgress = {
      file_id: 2, file_name: 'fail.pdf', status: 'failed',
      stage: 'failed', error_message: 'parse error',
    }
    expect(fpErr.error_message).toBe('parse error')
  })
})

describe('TaskStatusResponse', () => {
  it('should have full task structure', () => {
    const t: TaskStatusResponse = {
      task_id: 1,
      task_name: '导入任务1',
      status: 'processing',
      total_files: 10,
      success_files: 5,
      failed_files: 1,
      retry_files: 0,
      file_details: [],
      created_at: '2026-05-09T00:00:00Z',
      started_at: '2026-05-09T00:00:01Z',
      completed_at: null,
    }
    expect(t.task_id).toBe(1)
    expect(t.status).toBe('processing')
    expect(t.completed_at).toBeNull()
  })
})

describe('ContentType', () => {
  it('should accept 4 content types', () => {
    const types: ContentType[] = ['course_intro', 'doc_fragment', 'project_material', 'question']
    expect(types).toHaveLength(4)
    expect(types[0]).toBe('course_intro')
  })
})
