import { ref, readonly } from 'vue'
import type { SSECallbacks } from '@/types/chat'

export function useSSE() {
  const isStreaming = ref(false)
  const error = ref<string | null>(null)
  let abortController: AbortController | null = null
  let reconnectAttempts = 0
  const maxReconnects = 3
  let wasUserStopped = false

  async function connect(url: string, callbacks: SSECallbacks, body?: unknown) {
    wasUserStopped = false
    abortController = new AbortController()
    isStreaming.value = true
    error.value = null

    try {
      const token = localStorage.getItem('access_token')
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
          Accept: 'text/event-stream',
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: abortController.signal,
      })

      if (!response.ok) {
        throw new Error(`SSE connection failed: ${response.status}`)
      }

      const reader = response.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let currentEvent = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              switch (currentEvent) {
                case 'start':
                  callbacks.onStart?.(data)
                  break
                case 'retrieval':
                  callbacks.onRetrieval?.(data)
                  break
                case 'delta':
                  callbacks.onDelta?.(data.content || '')
                  break
                case 'done':
                  callbacks.onDone?.(data)
                  break
                case 'error':
                  callbacks.onError?.(data.message || 'Unknown error')
                  break
              }
            } catch {
              // JSON parse error for this line, skip
            }
          }
        }
      }
      reconnectAttempts = 0
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        // 用户主动停止
        reconnectAttempts = 0
      } else {
        error.value = (err as Error).message || 'SSE error'
        callbacks.onError?.(error.value!)

        // 自动重连
        if (!wasUserStopped && reconnectAttempts < maxReconnects) {
          reconnectAttempts++
          await new Promise((r) => setTimeout(r, 3000))
          if (!wasUserStopped) {
            return connect(url, callbacks)
          }
        }
      }
    } finally {
      isStreaming.value = false
    }
  }

  function stop() {
    wasUserStopped = true
    abortController?.abort()
  }

  return {
    connect,
    stop,
    isStreaming: readonly(isStreaming),
    error: readonly(error),
  }
}
