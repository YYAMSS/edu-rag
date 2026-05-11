import { ref, onUnmounted } from 'vue'
import * as tasksApi from '@/api/tasks'
import { useIngestStore } from '@/stores/ingest'
import type { TaskStatusResponse } from '@/types/ingest'

export function useTaskPolling() {
  const isPolling = ref(false)
  const progress = ref<TaskStatusResponse | null>(null)
  let timer: ReturnType<typeof setInterval> | null = null

  function startPolling(taskId: number) {
    stopPolling()
    isPolling.value = true

    const poll = async () => {
      try {
        const data = await tasksApi.getTaskStatus(taskId)
        progress.value = data
        useIngestStore().updateProgress(data)

        if (data.status === 'success' || data.status === 'failed' || data.status === 'partial_success') {
          stopPolling()
        }
      } catch {
        // 网络错误时不停止，继续重试
      }
    }

    // 立即执行一次
    poll()
    // 2s 间隔轮询
    timer = setInterval(poll, 2_000)
  }

  function stopPolling() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    isPolling.value = false
  }

  onUnmounted(() => {
    stopPolling()
  })

  return {
    isPolling,
    progress,
    startPolling,
    stopPolling,
  }
}
