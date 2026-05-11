import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { ChatMessage, RetrievalMode } from '@/types/chat'

export const useChatStore = defineStore('chat', () => {
  // ===================== State =====================
  const currentSessionId = ref<string | null>(null)
  const messages = ref<ChatMessage[]>([])
  const isStreaming = ref(false)
  const mode = ref<RetrievalMode>('knowledge_qa')

  // ===================== Actions =====================
  function setMode(m: RetrievalMode) {
    mode.value = m
  }

  function addMessage(msg: ChatMessage) {
    messages.value.push(msg)
  }

  function appendToLastMessage(chunk: string) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.role === 'assistant') {
      last.content += chunk
    }
  }

  function setStreaming(val: boolean) {
    isStreaming.value = val
  }

  function setSession(sessionId: string) {
    currentSessionId.value = sessionId
  }

  function clearMessages() {
    messages.value = []
    currentSessionId.value = null
  }

  return {
    currentSessionId,
    messages,
    isStreaming,
    mode,
    setMode,
    addMessage,
    appendToLastMessage,
    setStreaming,
    setSession,
    clearMessages,
  }
})
