<script setup lang="ts">
import { computed } from 'vue'
import type { ChatMessage as ChatMessageType } from '@/types/chat'
import { renderMarkdown } from '@/utils/markdown'
import { formatDate } from '@/utils/format'
import CitationCard from './CitationCard.vue'

const props = defineProps<{ message: ChatMessageType }>()

const renderedContent = computed(() => {
  if (props.message.role === 'assistant') {
    return renderMarkdown(props.message.content || '')
  }
  return props.message.content
})

const bubbleClass = computed(() => ({
  'msg-bubble': true,
  'msg-user': props.message.role === 'user',
  'msg-assistant': props.message.role === 'assistant',
  'msg-system': props.message.role === 'system',
  'msg-streaming': props.message.isStreaming,
}))
</script>

<template>
  <div :class="bubbleClass">
    <div class="msg-content" v-html="renderedContent" />
    <div class="msg-footer">
      <span class="msg-time">{{ formatDate(message.timestamp) }}</span>
      <span v-if="message.sourceType" class="msg-source">🏷️ {{ message.sourceType }}</span>
    </div>
    <CitationCard v-if="message.citations?.length" :citations="message.citations" />
  </div>
</template>

<style scoped>
.msg-bubble {
  max-width: 80%;
  margin-bottom: 16px;
  padding: 10px 16px;
  border-radius: 12px;
  word-break: break-word;
}
.msg-user {
  margin-left: auto;
  background: #409eff;
  color: #fff;
}
.msg-assistant {
  margin-right: auto;
  background: #f4f5f7;
  color: #303133;
}
.msg-system {
  margin: 0 auto;
  background: transparent;
  color: #909399;
  text-align: center;
  font-size: 12px;
}
.msg-streaming::after {
  content: '▍';
  animation: blink 1s step-end infinite;
}
.msg-footer {
  display: flex; gap: 8px; margin-top: 6px; font-size: 11px; opacity: 0.7;
}
.msg-user .msg-footer { color: rgba(255,255,255,0.8); }
.msg-assistant .msg-footer { color: #909399; }
@keyframes blink { 50% { opacity: 0; } }
</style>
