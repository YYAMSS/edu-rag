<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useUpload } from '@/composables/useUpload'
import { useTaskPolling } from '@/composables/useTaskPolling'
import { usePagination } from '@/composables/usePagination'
import { useIngestStore } from '@/stores/ingest'
import * as tasksApi from '@/api/tasks'
import FileUploader from '@/components/ingest/FileUploader.vue'
import MetadataForm from '@/components/ingest/MetadataForm.vue'
import TaskProgress from '@/components/ingest/TaskProgress.vue'
import type { ContentType } from '@/types/ingest'
import type { TaskStatusResponse } from '@/types/ingest'

const contentType = ref<ContentType>('课程介绍')
const metadata = ref<Record<string, unknown>>({})
const historyTasks = ref<TaskStatusResponse[]>([])
const historyPagination = usePagination(10)
const statusFilter = ref('')

const { files, addFiles, removeFile, uploading, upload } = useUpload()
const { isPolling, progress, startPolling, stopPolling } = useTaskPolling()
const ingestStore = useIngestStore()

async function handleUpload() {
  const taskId = await upload({
    task_name: (metadata.value.task_name as string) || '未命名任务',
    content_type: contentType.value,
    course_id: metadata.value.course_id as number | undefined,
    project_id: metadata.value.project_id as number | undefined,
    chapter_name: metadata.value.chapter_name as string | undefined,
    question_bank_name: metadata.value.question_bank_name as string | undefined,
  })
  if (taskId) {
    ingestStore.setActiveTask(taskId)
    startPolling(taskId)
    ElMessage.success('上传成功，正在处理...')
  }
}

async function loadHistory() {
  try {
    const res = await tasksApi.getTasks({
      page: historyPagination.currentPage.value,
      page_size: historyPagination.pageSize.value,
      ...(statusFilter.value ? { status: statusFilter.value } : {}),
    })
    historyTasks.value = res.items
    historyPagination.total.value = res.total
  } catch { /* handled */ }
}

const detailDialog = ref(false)
const detailTask = ref<TaskStatusResponse | null>(null)

function showDetail(task: TaskStatusResponse) {
  detailTask.value = task
  detailDialog.value = true
}
</script>

<template>
  <div class="ingest-view">
    <h3>资料导入</h3>

    <el-card style="margin-bottom: 16px">
      <template #header>文件上传</template>
      <FileUploader :files="files" @update:files="(f: File[]) => { files.length = 0; files.push(...f) }" @upload="handleUpload" />
    </el-card>

    <el-card style="margin-bottom: 16px">
      <template #header>元数据配置</template>
      <MetadataForm :content-type="contentType" @update-metadata="(m) => metadata = m" />
    </el-card>

    <div style="text-align: right; margin-bottom: 16px">
      <el-button type="primary" :loading="uploading" :disabled="!files.length" @click="handleUpload">
        开始上传
      </el-button>
    </div>

    <TaskProgress v-if="ingestStore.taskProgress" :task="ingestStore.taskProgress" />

    <el-card style="margin-top: 24px">
      <template #header>历史任务</template>
      <div class="history-filters">
        <el-select v-model="statusFilter" clearable placeholder="按状态筛选" @change="loadHistory">
          <el-option label="处理中" value="processing" />
          <el-option label="成功" value="success" />
          <el-option label="失败" value="failed" />
          <el-option label="部分成功" value="partial_success" />
        </el-select>
        <el-button @click="loadHistory">刷新</el-button>
      </div>
      <el-table :data="historyTasks" @row-click="showDetail" style="cursor: pointer">
        <el-table-column prop="task_id" label="ID" width="60" />
        <el-table-column prop="task_name" label="任务名称" />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : row.status === 'failed' ? 'danger' : 'warning'" size="small">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
      </el-table>
      <el-pagination v-if="historyTasks.length" v-bind="historyPagination.paginationProps.value" @current-change="loadHistory" />
    </el-card>

    <el-dialog v-model="detailDialog" title="任务详情" width="600px">
      <div v-if="detailTask">
        <p>任务 ID: {{ detailTask.task_id }}</p>
        <p>总文件: {{ detailTask.total_files }} | 成功: {{ detailTask.success_files }} | 失败: {{ detailTask.failed_files }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.ingest-view { padding: 8px 0; }
h3 { margin-bottom: 16px; }
.history-filters { display: flex; gap: 8px; margin-bottom: 12px; }
</style>
