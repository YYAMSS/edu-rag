import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { TaskStatusResponse } from '@/types/ingest'

export const useIngestStore = defineStore('ingest', () => {
  // ===================== State =====================
  const activeTaskId = ref<number | null>(null)
  const taskProgress = ref<TaskStatusResponse | null>(null)

  // ===================== Actions =====================
  function setActiveTask(taskId: number) {
    activeTaskId.value = taskId
  }

  function updateProgress(data: TaskStatusResponse) {
    taskProgress.value = data
  }

  function clearTask() {
    activeTaskId.value = null
    taskProgress.value = null
  }

  return {
    activeTaskId,
    taskProgress,
    setActiveTask,
    updateProgress,
    clearTask,
  }
})
