<script setup lang="ts">
import { ref, reactive, computed, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUpload } from '@/composables/useUpload'
import { useTaskPolling } from '@/composables/useTaskPolling'
import { usePagination } from '@/composables/usePagination'
import { useIngestStore } from '@/stores/ingest'
import * as tasksApi from '@/api/tasks'
import FileUploader from '@/components/ingest/FileUploader.vue'
import MetadataForm from '@/components/ingest/MetadataForm.vue'
import { UploadFilled, Refresh, Loading, CircleClose } from '@element-plus/icons-vue'
import type { ContentType } from '@/types/ingest'
import type { TaskStatusResponse } from '@/types/ingest'

interface DocProgress {
  documentId: number
  file_name: string
  currentStep: string
  progress: number
  steps: StepState[]
  done: boolean
  error?: string
}

interface StepState {
  key: string
  label: string
  status: 'wait' | 'active' | 'done' | 'error'
}

const STEP_ICONS: Record<string, string> = {
  uploaded: '📤', converting: '🔄', converted: '📄', chunking: '✂️',
  chunked: '📋', extracting_entities: '🧠', extracted_entities: '🔍',
  storing_neo4j: '🕸️', embedding: '🧬', embedded: '✅',
  storing_milvus: '💾', success: '🎉',
}

const FIXED_STEPS = [
  "uploaded", "converting", "converted", "chunking", "chunked",
  "extracting_entities", "extracted_entities", "storing_neo4j",
  "embedding", "embedded", "storing_milvus", "success",
]

const contentType = ref<ContentType>('course_intro')
const metadata = ref<Record<string, unknown>>({})
const historyTasks = ref<TaskStatusResponse[]>([])
const historyPagination = usePagination(10)
const statusFilter = ref('')

const { files, uploading, upload } = useUpload()
const { startPolling } = useTaskPolling()
const ingestStore = useIngestStore()

const activeTaskId = ref<number | null>(null)
const docProgresses = reactive<Record<number, DocProgress>>({})
const sseControllers: Record<number, AbortController> = {}

function connectDocProgress(taskId: number, docId: number, fileName: string) {
  const controller = new AbortController()
  sseControllers[docId] = controller

  const dp: DocProgress = { documentId: docId, file_name: fileName, currentStep: '', progress: 0, steps: [], done: false }
  docProgresses[docId] = dp

  fetch(`/api/v1/tasks/${taskId}/documents/${docId}/progress`, {
    headers: { Authorization: `Bearer ${localStorage.getItem('access_token')}` },
    signal: controller.signal,
  }).then(async (response) => {
    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        try {
          const data = JSON.parse(line.slice(6))
          if (line.includes('"steps"')) {
            dp.steps = data.steps.map((s: { key: string; label: string }) => ({ key: s.key, label: s.label, status: 'wait' as const }))
          } else {
            dp.currentStep = data.status
            if (data.progress !== undefined) dp.progress = data.progress
            const stepIdx = FIXED_STEPS.indexOf(data.status)
            dp.steps.forEach((s, i) => {
              if (data.status === 'failed') {
                s.status = i <= stepIdx ? 'done' : 'wait'
                if (s.key === data.status) s.status = 'error'
              } else if (i < stepIdx) { s.status = 'done' }
              else if (i === stepIdx) { s.status = data.done ? 'done' : 'active' }
              else { s.status = 'wait' }
            })
            if (data.error) dp.error = data.error
            if (data.done) { dp.done = true; break }
          }
        } catch { /* skip */ }
      }
    }
  }).catch(() => {})
}

function disconnectAll() {
  for (const [id, ctrl] of Object.entries(sseControllers)) { ctrl.abort(); delete sseControllers[Number(id)]; delete docProgresses[Number(id)] }
  activeTaskId.value = null
}

onUnmounted(() => disconnectAll())

const firstProgress = computed(() => {
  const keys = Object.keys(docProgresses)
  return keys.length > 0 ? docProgresses[Number(keys[0])] : null
})

async function handleUpload() {
  disconnectAll()
  const result = await upload({
    task_name: (metadata.value.task_name as string) || '未命名任务',
    content_type: contentType.value,
    course_id: metadata.value.course_id as number | undefined,
    project_id: metadata.value.project_id as number | undefined,
    chapter_name: metadata.value.chapter_name as string | undefined,
    question_bank_name: metadata.value.question_bank_name as string | undefined,
  })
  if (result) {
    activeTaskId.value = result.task_id
    ingestStore.setActiveTask(result.task_id)
    startPolling(result.task_id)
    if (result.uploaded_files) {
      for (const f of result.uploaded_files) connectDocProgress(result.task_id, f.id, f.file_name)
    }
    ElMessage.success(result.message || '上传成功，正在处理...')
  }
}

function handleReset() {
  disconnectAll()
  files.length = 0
  ingestStore.clearTask()
}

async function loadHistory() {
  try {
    const res = await tasksApi.getTasks({ page: historyPagination.currentPage.value, page_size: historyPagination.pageSize.value, ...(statusFilter.value ? { status: statusFilter.value } : {}) })
    historyTasks.value = res.items
    historyPagination.total.value = res.total
  } catch { /* */ }
}

const detailDialog = ref(false)
const detailTask = ref<TaskStatusResponse | null>(null)
function showDetail(task: TaskStatusResponse) { detailTask.value = task; detailDialog.value = true }
</script>

<template>
  <div class="ingest-view">
    <h2 class="page-title">资料导入</h2>

    <div class="ingest-grid">
      <!-- 左栏：文件上传 / 处理进度 -->
      <section class="ingest-card">
        <h4 class="card-title">{{ activeTaskId ? '处理进度' : '文件上传' }}</h4>

        <!-- 未上传：显示文件上传组件 -->
        <FileUploader
          v-if="!activeTaskId"
          :files="files"
          @update:files="(f: File[]) => { files.length = 0; files.push(...f) }"
          @upload="handleUpload"
        />

        <!-- 已上传：显示步骤时间线 -->
        <div v-if="firstProgress && firstProgress.steps.length" class="progress-inline">
          <div class="step-timeline">
            <div
              v-for="step in firstProgress.steps"
              :key="step.key"
              class="step-row"
              :class="{ 'step--active': step.status === 'active', 'step--done': step.status === 'done', 'step--error': step.status === 'error' }"
            >
              <div class="step-indicator">
                <span v-if="step.status === 'done'" class="step-check">✓</span>
                <span v-else-if="step.status === 'error'" class="step-cross">✗</span>
                <span v-else-if="step.status === 'active'" class="step-spin"><el-icon :size="14"><Loading /></el-icon></span>
                <span v-else class="step-dot"></span>
              </div>
              <div class="step-content">
                <span class="step-icon">{{ STEP_ICONS[step.key] || '📌' }}</span>
                <span class="step-label">{{ step.label }}</span>
              </div>
            </div>
          </div>
          <div v-if="firstProgress.error" class="doc-error">
            <el-icon :size="14"><CircleClose /></el-icon>{{ firstProgress.error }}
          </div>
        </div>
      </section>

      <!-- 右栏：元数据 -->
      <section class="ingest-card">
        <h4 class="card-title">元数据配置</h4>
        <MetadataForm
          :content-type="contentType"
          @update-metadata="(m) => metadata = m"
        />
      </section>
    </div>

    <!-- 上传按钮 / 重新上传 -->
    <div class="upload-action">
      <el-button
        v-if="!activeTaskId"
        type="primary" size="large" :icon="UploadFilled"
        :loading="uploading" :disabled="!files.length"
        class="upload-btn" @click="handleUpload"
      >开始上传</el-button>
      <el-button
        v-else size="large" text @click="handleReset"
      >重新上传</el-button>
    </div>

    <!-- 历史任务 -->
    <section class="ingest-card history-section">
      <div class="history-header">
        <h4 class="card-title">历史任务</h4>
        <div class="history-controls">
          <el-select v-model="statusFilter" clearable placeholder="状态" size="small" class="status-filter" @change="loadHistory">
            <el-option label="处理中" value="processing" />
            <el-option label="成功" value="success" />
            <el-option label="失败" value="failed" />
            <el-option label="部分成功" value="partial_success" />
          </el-select>
          <el-button :icon="Refresh" size="small" @click="loadHistory">刷新</el-button>
        </div>
      </div>
      <el-table :data="historyTasks" class="history-table" @row-click="showDetail">
        <el-table-column prop="task_id" label="ID" width="60" />
        <el-table-column prop="task_name" label="任务名称" min-width="160" />
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : row.status === 'failed' ? 'danger' : 'warning'" size="small" effect="plain" round>{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
      </el-table>
      <el-pagination v-if="historyTasks.length" v-bind="historyPagination.paginationProps.value" class="history-pagination" @current-change="loadHistory" />
    </section>

    <el-dialog v-model="detailDialog" title="任务详情" width="520px">
      <div v-if="detailTask" class="detail-content">
        <div class="detail-row"><span class="detail-label">ID</span><span>{{ detailTask.task_id }}</span></div>
        <div class="detail-row"><span class="detail-label">名称</span><span>{{ detailTask.task_name }}</span></div>
        <div class="detail-row"><span class="detail-label">状态</span><el-tag :type="detailTask.status === 'success' ? 'success' : 'danger'" size="small">{{ detailTask.status }}</el-tag></div>
        <div class="detail-row"><span class="detail-label">成功/失败</span><span>{{ detailTask.success_files }} / {{ detailTask.failed_files }}</span></div>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.ingest-view { padding: 4px 0; max-width: 1000px; }
.page-title { font-family: 'Nunito', sans-serif; font-size: 22px; font-weight: 800; background: linear-gradient(135deg, #6366f1, #4f46e5); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; margin-bottom: 20px; }
.ingest-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
@media (max-width: 768px) { .ingest-grid { grid-template-columns: 1fr; } }
.ingest-card { background: #ffffff; border: 1px solid #e0e7ff; border-radius: 16px; padding: 20px; }
.card-title { font-family: 'Nunito', sans-serif; font-size: 15px; font-weight: 700; color: #1e1b4b; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid #f5f3ff; }
.upload-action { display: flex; justify-content: flex-end; margin-bottom: 24px; }
.upload-btn { border-radius: 12px; font-weight: 700; font-family: 'Nunito', sans-serif; padding: 10px 28px; background: linear-gradient(135deg, #6366f1, #4f46e5); border: none; box-shadow: 0 4px 14px rgba(99, 102, 241, 0.3); }
.upload-btn:not(.is-disabled):not(.is-loading):hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(99, 102, 241, 0.4); }

/* 步骤时间线 */
.progress-inline { margin-top: 8px; }
.step-timeline { display: flex; flex-direction: column; gap: 2px; }
.step-row { display: flex; align-items: center; gap: 12px; padding: 5px 0; opacity: 0.35; transition: all 0.3s ease; }
.step-row.step--active { opacity: 1; }
.step-row.step--done { opacity: 0.7; }
.step-row.step--error { opacity: 1; }
.step-indicator { width: 22px; height: 22px; border-radius: 50%; display: flex; align-items: center; justify-content: center; border: 2px solid #cbd5e1; background: #f8fafc; flex-shrink: 0; }
.step-row.step--done .step-indicator { border-color: #10b981; background: #d1fae5; }
.step-row.step--active .step-indicator { border-color: #6366f1; background: #eef2ff; box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15); }
.step-row.step--error .step-indicator { border-color: #ef4444; background: #fee2e2; }
.step-check { color: #10b981; font-size: 12px; font-weight: 700; }
.step-cross { color: #ef4444; font-size: 12px; font-weight: 700; }
.step-dot { width: 7px; height: 7px; border-radius: 50%; background: #cbd5e1; }
.step-spin { color: #6366f1; display: flex; animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.step-content { display: flex; align-items: center; gap: 8px; }
.step-icon { font-size: 15px; }
.step-label { font-size: 13px; color: #475569; font-weight: 500; }
.step-row.step--active .step-label { color: #1e1b4b; font-weight: 600; }
.doc-error { margin-top: 10px; padding: 8px 12px; background: #fef2f2; border-radius: 8px; color: #ef4444; font-size: 13px; display: flex; align-items: center; gap: 6px; }

.history-section { margin-top: 24px; }
.history-header { display: flex; justify-content: space-between; align-items: center; }
.history-header .card-title { margin-bottom: 0; padding-bottom: 0; border-bottom: none; }
.history-controls { display: flex; gap: 8px; align-items: center; }
.status-filter { width: 130px; }
.history-table { margin-top: 4px; }
.history-table :deep(.el-table__header th) { background: #f5f3ff; font-size: 12px; font-weight: 600; color: #64748b; border-color: #ede9fe; }
.history-table :deep(.el-table__row) { cursor: pointer; }
.history-table :deep(.el-table__row:hover) { background: #faf9ff; }
.history-pagination { margin-top: 16px; justify-content: center; }
.detail-content { display: flex; flex-direction: column; gap: 10px; }
.detail-row { display: flex; justify-content: space-between; align-items: center; padding: 6px 0; }
.detail-label { font-weight: 600; color: #64748b; font-size: 13px; }
</style>
