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

const contentType = ref<ContentType>('course_intro')
const metadata = ref<Record<string, unknown>>({})
const historyTasks = ref<TaskStatusResponse[]>([])
const historyPagination = usePagination(10)
const statusFilter = ref('')

const { files, uploading, uploadProgress, upload } = useUpload()
const { startPolling } = useTaskPolling()
const ingestStore = useIngestStore()

const activeTaskId = ref<number | null>(null)
const docProgresses = reactive<Record<number, DocProgress>>({})
const sseControllers: Record<number, AbortController> = {}
const stepTimers: Record<number, ReturnType<typeof setTimeout>[]> = {}

// Animate step transitions so every step is visible even when backend completes fast
function applyStepTransition(dp: DocProgress, toStatus: string, isDone: boolean) {
  const stepKeys = dp.steps.map(s => s.key)
  const targetIdx = stepKeys.indexOf(toStatus)
  if (targetIdx < 0) return

  // Cancel any pending timers for this document
  const timers = stepTimers[dp.documentId]
  if (timers) { timers.forEach(clearTimeout); stepTimers[dp.documentId] = [] }
  const newTimers: ReturnType<typeof setTimeout>[] = []
  stepTimers[dp.documentId] = newTimers

  let i = 0
  function next() {
    if (i > targetIdx) return
    // Skip steps already marked done
    if (dp.steps[i] && dp.steps[i].status === 'done') { i++; next(); return }
    // Mark current step as active
    if (dp.steps[i]) dp.steps[i].status = 'active'
    const t = setTimeout(() => {
      if (dp.steps[i]) {
        // Last step: only mark done if isDone, otherwise stay active
        if (i === targetIdx && !isDone) {
          // stay active — still being processed
        } else {
          dp.steps[i].status = 'done'
        }
      }
      i++
      next()
    }, 180)
    newTimers.push(t)
  }
  next()
}

function connectDocProgress(taskId: number, docId: number, fileName: string) {
  const controller = new AbortController()
  sseControllers[docId] = controller

  const dp: DocProgress = { documentId: docId, file_name: fileName, currentStep: '', progress: 0, steps: [], done: false }
  docProgresses[docId] = dp

  fetch(`/api/v1/tasks/${taskId}/documents/${docId}/progress`, {
    headers: { Authorization: `Bearer ${localStorage.getItem('access_token')}` },
    signal: controller.signal,
  }).then(async (response) => {
    if (!response.ok) {
      console.error(`[SSE] HTTP ${response.status} for doc ${docId}`)
      return
    }
    const reader = response.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let eventType = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      // SSE protocol: events separated by double newline
      // Keep partial event in buffer
      let boundary = buffer.lastIndexOf('\n\n')
      if (boundary === -1) continue

      const raw = buffer.slice(0, boundary)
      buffer = buffer.slice(boundary + 2)

      const events = raw.split('\n\n')
      for (const eventBlock of events) {
        if (!eventBlock.trim()) continue
        let dataPayload = ''
        for (const line of eventBlock.split('\n')) {
          if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            dataPayload += line.slice(6)
          }
        }
        if (!dataPayload) continue
        try {
          const payload = JSON.parse(dataPayload)
          if (eventType === 'init' && payload.steps) {
            dp.steps = payload.steps.map((s: { key: string; label: string }) => ({
              key: s.key,
              label: s.label,
              status: 'wait' as const,
            }))
          } else {
            dp.currentStep = payload.status
            if (payload.progress !== undefined) dp.progress = payload.progress
            if (payload.error) dp.error = payload.error

            if (payload.status === 'failed') {
              const stepKeys = dp.steps.map(s => s.key)
              const stepIdx = stepKeys.indexOf(payload.status)
              dp.steps.forEach((s, i) => {
                s.status = i <= stepIdx ? 'done' : 'wait'
                if (s.key === payload.status) s.status = 'error'
              })
            } else {
              applyStepTransition(dp, payload.status, !!payload.done)
            }

            if (payload.done) {
              dp.done = true
            }
          }
        } catch (e) {
          console.error('[SSE] Parse error:', e, 'payload:', dataPayload)
        }
      }
    }

    // Stream ended — process any remaining buffered data
    if (buffer.trim()) {
      let dataPayload = ''
      for (const line of buffer.split('\n')) {
        if (line.startsWith('event: ')) {
          eventType = line.slice(7).trim()
        } else if (line.startsWith('data: ')) {
          dataPayload += line.slice(6)
        }
      }
      if (dataPayload) {
        try {
          const payload = JSON.parse(dataPayload)
          if (eventType === 'init' && payload.steps) {
            dp.steps = payload.steps.map((s: { key: string; label: string }) => ({
              key: s.key, label: s.label, status: 'wait' as const,
            }))
          } else {
            dp.currentStep = payload.status
            if (payload.progress !== undefined) dp.progress = payload.progress
            if (payload.error) dp.error = payload.error

            if (payload.status === 'failed') {
              const stepKeys = dp.steps.map(s => s.key)
              const stepIdx = stepKeys.indexOf(payload.status)
              dp.steps.forEach((s, i) => {
                s.status = i <= stepIdx ? 'done' : 'wait'
                if (s.key === payload.status) s.status = 'error'
              })
            } else {
              applyStepTransition(dp, payload.status, !!payload.done)
            }

            if (payload.done) { dp.done = true }
          }
        } catch (e) {
          console.error('[SSE] Final parse error:', e)
        }
      }
    }
  }).catch((e) => { console.error('[SSE] Connection error:', e) })
}

function disconnectAll() {
  for (const [id, ctrl] of Object.entries(sseControllers)) { ctrl.abort(); delete sseControllers[Number(id)]; delete docProgresses[Number(id)] }
  for (const [id, timers] of Object.entries(stepTimers)) { timers.forEach(clearTimeout); delete stepTimers[Number(id)] }
  activeTaskId.value = null
}

onUnmounted(() => disconnectAll())

const firstProgress = computed(() => {
  const keys = Object.keys(docProgresses)
  return keys.length > 0 ? docProgresses[Number(keys[0])] : null
})

const allProgresses = computed(() => Object.values(docProgresses))

const overallPercentage = computed(() => {
  const all = allProgresses.value
  if (all.length === 0) return 0
  let totalSteps = 0
  let doneSteps = 0
  for (const dp of all) {
    totalSteps += dp.steps.length
    doneSteps += dp.steps.filter(s => s.status === 'done').length
  }
  if (totalSteps === 0) return 0
  return Math.round((doneSteps / totalSteps) * 100)
})

const panelTitle = computed(() => {
  if (uploading.value) return '正在上传'
  if (activeTaskId.value) return '处理进度'
  if (files.length) return '文件上传'
  return '文件上传'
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
    // Clear selected files from the uploader after successful upload
    files.length = 0
    ElMessage.success(result.message || '上传成功，正在处理...')
  }
}

function handleContinue() {
  // Disconnect SSE but keep metadata for next upload
  for (const [id, ctrl] of Object.entries(sseControllers)) { ctrl.abort(); delete sseControllers[Number(id)]; delete docProgresses[Number(id)] }
  for (const [id, timers] of Object.entries(stepTimers)) { timers.forEach(clearTimeout); delete stepTimers[Number(id)] }
  activeTaskId.value = null
  ingestStore.clearTask()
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
      <!-- 左栏：文件上传 / 处理进度（统一卡片） -->
      <section class="ingest-card upload-panel">
        <h4 class="card-title">
          {{ panelTitle }}
          <span v-if="activeTaskId && !uploading" class="title-badge">{{ overallPercentage }}%</span>
        </h4>

        <!-- 未上传 / 上传中：显示文件上传组件 -->
        <FileUploader
          v-if="!activeTaskId || uploading"
          :files="files"
          :uploading="uploading"
          :upload-progress="uploadProgress"
          @update:files="(f: File[]) => { files.length = 0; files.push(...f) }"
        />

        <!-- 处理中：总进度条 + 每文档步骤时间线 -->
        <div v-if="activeTaskId && !uploading && allProgresses.length" class="pipeline-progress">
          <!-- 总进度条 -->
          <div class="overall-progress-bar">
            <div class="overall-header">
              <span class="overall-label">总处理进度</span>
              <span class="overall-pct">{{ overallPercentage }}%</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: overallPercentage + '%' }"></div>
            </div>
            <div class="overall-meta">
              <span>{{ allProgresses.filter(d => d.done && !d.error).length }} / {{ allProgresses.length }} 个文件完成</span>
            </div>
          </div>

          <!-- 每个文档的步骤时间线 -->
          <div
            v-for="dp in allProgresses"
            :key="dp.documentId"
            class="doc-timeline-card"
            :class="{ 'doc--done': dp.done && !dp.error, 'doc--error': dp.error }"
          >
            <div class="doc-name">
              <span class="doc-name-text">{{ dp.file_name }}</span>
              <span v-if="dp.done && !dp.error" class="doc-badge done">✓</span>
              <span v-else-if="dp.error" class="doc-badge error">✗</span>
              <span v-else class="doc-badge active"><el-icon :size="12"><Loading /></el-icon></span>
            </div>
            <div class="step-timeline">
              <div
                v-for="step in dp.steps"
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
            <div v-if="dp.error" class="doc-error">
              <el-icon :size="14"><CircleClose /></el-icon>{{ dp.error }}
            </div>
          </div>
        </div>

        <!-- 上传按钮（卡片内） -->
        <div v-if="!activeTaskId && !uploading && files.length" class="panel-action">
          <el-button
            type="primary" size="large" :icon="UploadFilled"
            class="upload-btn" @click="handleUpload"
          >开始上传</el-button>
        </div>

        <!-- 处理完成后按钮 -->
        <div v-if="activeTaskId && !uploading" class="panel-action panel-actions">
          <el-button
            type="primary" size="large" :icon="UploadFilled"
            class="upload-btn" @click="handleContinue"
          >继续上传</el-button>
          <el-button size="large" text @click="handleReset">重新上传</el-button>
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
.card-title { font-family: 'Nunito', sans-serif; font-size: 15px; font-weight: 700; color: #1e1b4b; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid #f5f3ff; display: flex; align-items: center; justify-content: space-between; }
.title-badge { font-size: 18px; font-weight: 800; background: linear-gradient(135deg, #6366f1, #4f46e5); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
.panel-action { display: flex; justify-content: center; margin-top: 16px; }
.panel-actions { gap: 12px; align-items: center; }
.upload-btn { border-radius: 12px; font-weight: 700; font-family: 'Nunito', sans-serif; padding: 10px 28px; background: linear-gradient(135deg, #6366f1, #4f46e5); border: none; box-shadow: 0 4px 14px rgba(99, 102, 241, 0.3); }
.upload-btn:not(.is-disabled):hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(99, 102, 241, 0.4); }

/* ===== Pipeline Progress ===== */
.pipeline-progress { margin-top: 0; }

/* Overall progress bar */
.overall-progress-bar { margin-bottom: 16px; padding: 16px; background: #faf9ff; border-radius: 12px; border: 1px solid #ede9fe; }
.overall-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.overall-label { font-size: 13px; font-weight: 600; color: #1e1b4b; }
.overall-pct { font-size: 22px; font-weight: 800; background: linear-gradient(135deg, #6366f1, #4f46e5); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
.bar-track { width: 100%; height: 10px; background: #e0e7ff; border-radius: 12px; overflow: hidden; }
.bar-fill { height: 100%; background: linear-gradient(90deg, #6366f1, #818cf8, #a78bfa); border-radius: 12px; transition: width 0.5s ease; }
.overall-meta { margin-top: 8px; font-size: 12px; color: #a5b4c3; }

/* Per-document card */
.doc-timeline-card { background: #ffffff; border: 1px solid #ede9fe; border-radius: 12px; padding: 16px; margin-bottom: 10px; transition: border-color 0.3s ease; }
.doc-timeline-card.doc--done { border-color: #d1fae5; }
.doc-timeline-card.doc--error { border-color: #fee2e2; }
.doc-name { display: flex; align-items: center; justify-content: space-between; font-weight: 700; font-size: 13px; color: #1e1b4b; margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1px solid #f5f3ff; }
.doc-name-text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; margin-right: 8px; }
.doc-badge { width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 11px; flex-shrink: 0; }
.doc-badge.done { background: #d1fae5; color: #10b981; }
.doc-badge.error { background: #fee2e2; color: #ef4444; }
.doc-badge.active { background: #eef2ff; color: #6366f1; }

/* Step timeline */
.step-timeline { display: flex; flex-direction: column; gap: 1px; }
.step-row { display: flex; align-items: center; gap: 10px; padding: 4px 0; opacity: 0.35; transition: all 0.3s ease; }
.step-row.step--active { opacity: 1; }
.step-row.step--done { opacity: 0.7; }
.step-row.step--error { opacity: 1; }
.step-indicator { width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; border: 2px solid #cbd5e1; background: #f8fafc; flex-shrink: 0; }
.step-row.step--done .step-indicator { border-color: #10b981; background: #d1fae5; }
.step-row.step--active .step-indicator { border-color: #6366f1; background: #eef2ff; box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15); }
.step-row.step--error .step-indicator { border-color: #ef4444; background: #fee2e2; }
.step-check { color: #10b981; font-size: 11px; font-weight: 700; }
.step-cross { color: #ef4444; font-size: 11px; font-weight: 700; }
.step-dot { width: 6px; height: 6px; border-radius: 50%; background: #cbd5e1; }
.step-spin { color: #6366f1; display: flex; animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.step-content { display: flex; align-items: center; gap: 6px; }
.step-icon { font-size: 14px; }
.step-label { font-size: 12px; color: #475569; font-weight: 500; }
.step-row.step--active .step-label { color: #1e1b4b; font-weight: 600; }
.doc-error { margin-top: 8px; padding: 6px 10px; background: #fef2f2; border-radius: 8px; color: #ef4444; font-size: 12px; display: flex; align-items: center; gap: 6px; }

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
