<script setup lang="ts">
import { ref, computed, watch, onUnmounted } from 'vue'
import type { TaskStatusResponse } from '@/types/ingest'
import { CircleClose, RefreshRight, Loading } from '@element-plus/icons-vue'

const props = defineProps<{ task: TaskStatusResponse | null; docProgresses: Record<number, DocProgress> }>()
const emit = defineEmits<{ retry: [fileId: number] }>()

export interface DocProgress {
  documentId: number
  file_name: string
  currentStep: string
  progress: number
  steps: StepState[]
  done: boolean
  error?: string
}

export interface StepState {
  key: string
  label: string
  status: 'wait' | 'active' | 'done' | 'error'
}

const dialogVisible = ref(false)
const dialogError = ref('')

const percentage = computed(() => {
  // 优先用 SSE 推送的 progress
  const progresses = Object.values(props.docProgresses)
  if (progresses.length > 0 && progresses[0].steps.length > 0) {
    const activeStep = progresses[0].steps.findLast(s => s.status === 'done' || s.status === 'active')
    if (activeStep) {
      const doneCount = progresses[0].steps.filter(s => s.status === 'done').length
      const total = progresses[0].steps.length
      return Math.round((doneCount / total) * 100)
    }
  }
  // fallback: 用任务统计
  if (!props.task || props.task.total_files === 0) return 0
  return Math.round(((props.task.success_files + props.task.failed_files) / props.task.total_files) * 100)
})

const statusType = computed(() => {
  if (!props.task) return 'info'
  if (props.task.status === 'success') return 'success'
  if (props.task.status === 'failed') return 'danger'
  if (props.task.status === 'partial_success') return 'warning'
  return 'warning'
})

function showError(msg?: string) {
  dialogError.value = msg || '未知错误'
  dialogVisible.value = true
}

const stepIcons: Record<string, string> = {
  uploaded: '📤',
  converting: '🔄',
  converted: '📄',
  chunking: '✂️',
  chunked: '📋',
  extracting_entities: '🧠',
  extracted_entities: '🔍',
  storing_neo4j: '🕸️',
  embedding: '🧬',
  embedded: '✅',
  storing_milvus: '💾',
  success: '🎉',
}
</script>

<template>
  <div v-if="task" class="task-progress">
    <!-- 总进度卡片 -->
    <div class="progress-card">
      <div class="progress-header">
        <div class="task-info">
          <span class="task-name">{{ task.task_name }}</span>
          <el-tag :type="statusType" size="small" effect="plain" round>
            {{ task.status }}
          </el-tag>
        </div>
        <span class="task-pct">{{ percentage }}%</span>
      </div>
      <el-progress
        :percentage="percentage"
        :status="task.status === 'failed' ? 'exception' : undefined"
        :stroke-width="8"
        class="progress-bar"
      />
    </div>

    <!-- 每个文档的步骤时间线 -->
    <div
      v-for="(progress, docId) in docProgresses"
      :key="docId"
      class="doc-timeline-card"
    >
      <div class="doc-name">{{ progress.file_name }}</div>
      <div class="step-timeline">
        <div
          v-for="step in progress.steps"
          :key="step.key"
          class="step-row"
          :class="{ 'step--active': step.status === 'active', 'step--done': step.status === 'done', 'step--error': step.status === 'error' }"
        >
          <div class="step-indicator">
            <span v-if="step.status === 'done'" class="step-check">✓</span>
            <span v-else-if="step.status === 'error'" class="step-cross">✗</span>
            <span v-else-if="step.status === 'active'" class="step-spin">
              <el-icon :size="14"><Loading /></el-icon>
            </span>
            <span v-else class="step-dot"></span>
          </div>
          <div class="step-content">
            <span class="step-icon">{{ stepIcons[step.key] || '📌' }}</span>
            <span class="step-label">{{ step.label }}</span>
          </div>
        </div>
      </div>
      <div v-if="progress.error" class="doc-error">
        <el-icon :size="14"><CircleClose /></el-icon>
        {{ progress.error }}
      </div>
    </div>

    <!-- 文件表格 -->
    <div v-if="task.file_details?.length" class="file-table-card">
      <el-table :data="task.file_details" size="small" class="detail-table">
        <el-table-column prop="file_name" label="文件名" min-width="160" />
        <el-table-column label="状态" width="70" align="center">
          <template #default="{ row }">
            <span v-if="row.status === 'success'">✅</span>
            <span v-else-if="row.status === 'failed'">❌</span>
            <span v-else-if="row.status === 'skipped'">⏭️</span>
            <span v-else>🔄</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'failed'"
              text size="small" class="detail-btn"
              @click="showError(row.error || row.reason)"
            >详情</el-button>
            <el-button
              v-if="row.status === 'failed'"
              :icon="RefreshRight" text size="small" type="warning"
              @click="emit('retry', row.document_id || row.id)"
            >重试</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" title="错误详情" width="440px">
      <div class="error-content">
        <el-icon :size="20" color="#ef4444"><CircleClose /></el-icon>
        <p>{{ dialogError }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.task-progress { margin-top: 16px; }

.progress-card {
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  padding: 20px;
  margin-bottom: 12px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}

.task-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.task-name {
  font-weight: 700;
  font-size: 15px;
  color: #1e1b4b;
}

.task-pct {
  font-size: 24px;
  font-weight: 800;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.progress-bar :deep(.el-progress-bar__outer) {
  border-radius: 12px;
  background: #ede9fe;
}

/* ===== 文档步骤时间线 ===== */
.doc-timeline-card {
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  padding: 20px;
  margin-bottom: 12px;
}

.doc-name {
  font-weight: 700;
  font-size: 14px;
  color: #1e1b4b;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f5f3ff;
}

.step-timeline {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.step-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 0;
  opacity: 0.4;
  transition: all 0.3s ease;
}

.step-row.step--active {
  opacity: 1;
}

.step-row.step--done {
  opacity: 0.75;
}

.step-row.step--error {
  opacity: 1;
}

.step-indicator {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px solid #cbd5e1;
  background: #f8fafc;
  flex-shrink: 0;
}

.step-row.step--done .step-indicator {
  border-color: #10b981;
  background: #d1fae5;
}

.step-row.step--active .step-indicator {
  border-color: #6366f1;
  background: #eef2ff;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
}

.step-row.step--error .step-indicator {
  border-color: #ef4444;
  background: #fee2e2;
}

.step-check { color: #10b981; font-size: 13px; font-weight: 700; }
.step-cross { color: #ef4444; font-size: 13px; font-weight: 700; }
.step-dot { width: 8px; height: 8px; border-radius: 50%; background: #cbd5e1; }
.step-spin { color: #6366f1; display: flex; animation: spin 1s linear infinite; }

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.step-content {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-icon { font-size: 16px; }
.step-label { font-size: 13px; color: #475569; font-weight: 500; }

.step-row.step--active .step-label { color: #1e1b4b; font-weight: 600; }

.doc-error {
  margin-top: 12px;
  padding: 8px 12px;
  background: #fef2f2;
  border-radius: 8px;
  color: #ef4444;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 6px;
}

/* ===== 文件表格 ===== */
.file-table-card {
  margin-top: 12px;
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  overflow: hidden;
}

.detail-table :deep(.el-table__header th) {
  background: #f5f3ff;
  font-size: 12px;
  font-weight: 600;
  color: #64748b;
  border-color: #ede9fe;
}

.detail-table :deep(.el-table__body td) {
  font-size: 13px;
  border-color: #f5f3ff;
}

.detail-btn { font-size: 12px; }

.error-content {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  color: #64748b;
  font-size: 14px;
  line-height: 1.6;
}
</style>
