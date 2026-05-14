<script setup lang="ts">
import { computed } from 'vue'
import type { ChatMessage as ChatMessageType } from '@/types/chat'
import { renderMarkdown } from '@/utils/markdown'
import { formatDate } from '@/utils/format'
import CitationCard from './CitationCard.vue'
import { UserFilled, Cpu } from '@element-plus/icons-vue'

const props = defineProps<{ message: ChatMessageType }>()

const renderedContent = computed(() => {
  if (props.message.role === 'assistant') {
    return renderMarkdown(props.message.content || '')
  }
  return props.message.content
})

const rowClass = computed(() => ({
  'msg-row': true,
  'msg-row--user': props.message.role === 'user',
  'msg-row--assistant': props.message.role === 'assistant',
  'msg-row--system': props.message.role === 'system',
}))
</script>

<template>
  <div :class="rowClass">
    <template v-if="message.role === 'system'">
      <p class="sys-text">{{ message.content }}</p>
    </template>

    <template v-else>
      <div class="msg-avatar">
        <el-icon v-if="message.role === 'user'" :size="15"><UserFilled /></el-icon>
        <el-icon v-else :size="15"><Cpu /></el-icon>
      </div>
      <div class="msg-body">
        <div class="msg-bubble" :class="{ 'msg-streaming': message.isStreaming }">
          <div class="msg-content rendered-markdown" v-html="renderedContent" />
        </div>
        <div class="msg-meta">
          <span class="msg-time">{{ formatDate(message.timestamp) }}</span>
          <span v-if="message.sourceType" class="msg-source">
            {{ message.sourceType }}
          </span>
        </div>
        <CitationCard v-if="message.citations?.length" :citations="message.citations" />
      </div>
    </template>
  </div>
</template>

<style scoped>
.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 22px;
  align-items: flex-start;
}

.msg-row--user {
  flex-direction: row-reverse;
}

.msg-row--system {
  justify-content: center;
  margin-bottom: 14px;
}

/* --- Avatar --- */
.msg-avatar {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}

.msg-row--user .msg-avatar {
  background: linear-gradient(135deg, #6366f1, #818cf8);
  color: #ffffff;
}

.msg-row--assistant .msg-avatar {
  background: #ede9fe;
  color: #6366f1;
}

/* --- Bubble --- */
.msg-body {
  max-width: 72%;
  min-width: 0;
}

.msg-bubble {
  padding: 12px 16px;
  border-radius: 16px;
  line-height: 1.7;
  font-size: 14px;
}

.msg-row--user .msg-bubble {
  background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
  color: #ffffff;
  border-bottom-right-radius: 6px;
  box-shadow: 0 2px 10px rgba(99, 102, 241, 0.25);
}

.msg-row--assistant .msg-bubble {
  background: #ffffff;
  color: #1e1b4b;
  border: 1px solid #ede9fe;
  border-bottom-left-radius: 6px;
  box-shadow: 0 1px 3px rgba(99, 102, 241, 0.04);
}

.msg-row--user .msg-bubble :deep(code) {
  background: rgba(255, 255, 255, 0.18);
  color: #ffffff;
  padding: 2px 6px;
  border-radius: 5px;
}

.msg-row--user .msg-bubble :deep(blockquote) {
  border-left-color: rgba(255, 255, 255, 0.3);
  color: rgba(255, 255, 255, 0.85);
  background: rgba(255, 255, 255, 0.08);
}

.msg-streaming::after {
  content: '';
  display: inline-block;
  width: 2px;
  height: 1em;
  margin-left: 2px;
  background: #6366f1;
  vertical-align: text-bottom;
  animation: cursor-blink 0.8s step-end infinite;
  border-radius: 1px;
}

@keyframes cursor-blink {
  50% { opacity: 0; }
}

/* --- Meta --- */
.msg-meta {
  display: flex;
  gap: 10px;
  margin-top: 6px;
  padding: 0 4px;
}

.msg-row--user .msg-meta {
  justify-content: flex-end;
}

.msg-time {
  font-size: 11px;
  color: #a5b4c3;
}

.msg-source {
  font-size: 11px;
  color: #f59e0b;
  font-weight: 600;
}

/* --- System --- */
.sys-text {
  font-size: 12px;
  color: #64748b;
  background: #ede9fe;
  padding: 6px 16px;
  border-radius: 20px;
  max-width: 80%;
  text-align: center;
}
</style>
