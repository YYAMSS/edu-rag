<script setup lang="ts">
import { ref, computed } from 'vue'
import type { TaskStatusResponse } from '@/types/ingest'
import FileStatusIcon from './FileStatusIcon.vue'

const props = defineProps<{ task: TaskStatusResponse | null }>()
const emit = defineEmits<{ retry: [fileId: number] }>()

const dialogVisible = ref(false)
const dialogError = ref('')

const percentage = computed(() => {
  if (!props.task) return 0
  if (props.task.total_files === 0) return 0
  return Math.round((props.task.success_files / props.task.total_files) * 100)
})

function showError(msg?: string) {
  dialogError.value = msg || '未知错误'
  dialogVisible.value = true
}
</script>

<template>
  <div v-if="task" class="task-progress">
    <div class="progress-header">
      <span class="task-name">{{ task.task_name }}</span>
      <el-tag :type="task.status === 'success' ? 'success' : task.status === 'failed' ? 'danger' : 'warning'" size="small">
        {{ task.status }}
      </el-tag>
    </div>
    <el-progress :percentage="percentage" :status="task.status === 'failed' ? 'exception' : undefined" />
    <div class="task-stats">
      <span>总文件: {{ task.total_files }}</span>
      <span>成功: {{ task.success_files }}</span>
      <span>失败: {{ task.failed_files }}</span>
      <span v-if="task.retry_files">重试: {{ task.retry_files }}</span>
    </div>

    <el-table v-if="task.file_details?.length" :data="task.file_details" size="small" class="file-table">
      <el-table-column prop="file_name" label="文件名" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <FileStatusIcon :stage="row.stage" />
        </template>
      </el-table-column>
      <el-table-column prop="stage" label="阶段" width="120" />
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button
            v-if="row.stage === 'failed'"
            text
            type="primary"
            size="small"
            @click="showError(row.error_message)"
          >
            查看详情
          </el-button>
          <el-button
            v-if="row.stage === 'failed'"
            text
            type="warning"
            size="small"
            @click="emit('retry', row.file_id)"
          >
            重试
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="错误详情" width="400px">
      <p>{{ dialogError }}</p>
    </el-dialog>
  </div>
</template>

<style scoped>
.task-progress { margin-top: 16px; }
.progress-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.task-name { font-weight: 600; }
.task-stats { display: flex; gap: 16px; margin: 8px 0; font-size: 13px; color: #606266; }
.file-table { margin-top: 12px; }
</style>
