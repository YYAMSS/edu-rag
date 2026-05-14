import { useChatStore } from '@/stores/chat'
import { useSSE } from './useSSE'
import type { ChatRequest, ChatMessage } from '@/types/chat'

let msgIdCounter = 0
function nextId(): string {
  return `msg-${Date.now()}-${++msgIdCounter}`
}

export function useChat() {
  const chatStore = useChatStore()
  const { connect, stop: sseStop, isStreaming, error } = useSSE()

  async function sendMessage(query: string) {
    if (!query.trim() || isStreaming.value) return

    // 添加用户消息
    const userMsg: ChatMessage = {
      id: nextId(),
      role: 'user',
      content: query,
      timestamp: new Date().toISOString(),
    }
    chatStore.addMessage(userMsg)

    // 创建空的助手消息占位
    const assistantMsg: ChatMessage = {
      id: nextId(),
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isStreaming: true,
    }
    chatStore.addMessage(assistantMsg)
    chatStore.setStreaming(true)

    const requestBody: ChatRequest = {
      query,
      mode: chatStore.mode,
      session_id: chatStore.currentSessionId ?? undefined,
      stream: true,
    }

    await connect('/api/v1/query/chat', {
      onStart(data) {
        if (data.session_id) {
          chatStore.setSession(data.session_id)
        }
      },
      onRetrieval(data) {
        if (data.sources) {
          assistantMsg.sourceType = data.source_type
        }
      },
      onDelta(content) {
        chatStore.appendToLastMessage(content)
      },
      onDone(data) {
        const last = chatStore.messages[chatStore.messages.length - 1]
        if (last && last.role === 'assistant') {
          last.isStreaming = false
          if (data.citations) {
            last.citations = data.citations
          }
        }
        chatStore.setStreaming(false)
      },
      onError(msg) {
        // 移除未完成的助手消息
        const msgs = chatStore.messages
        if (msgs.length > 0 && msgs[msgs.length - 1].role === 'assistant' && msgs[msgs.length - 1].isStreaming) {
          msgs.pop()
        }
        chatStore.setStreaming(false)
        console.error('Chat error:', msg)
      },
    }, requestBody)
  }

  function stopStreaming() {
    sseStop()
    chatStore.setStreaming(false)
    const last = chatStore.messages[chatStore.messages.length - 1]
    if (last && last.role === 'assistant') {
      last.isStreaming = false
    }
  }

  return {
    sendMessage,
    stopStreaming,
    isStreaming,
    error,
  }
}
