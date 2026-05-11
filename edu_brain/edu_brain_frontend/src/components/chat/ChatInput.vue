<script setup lang="ts">
import { ref } from 'vue'

defineProps<{ isStreaming: boolean; disabled?: boolean }>()
const emit = defineEmits<{ send: [query: string]; stop: [] }>()

const input = ref('')

function handleSend() {
  const val = input.value.trim()
  if (!val) return
  emit('send', val)
  input.value = ''
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}
</script>

<template>
  <div class="chat-input">
    <el-input
      v-model="input"
      type="textarea"
      :rows="3"
      :disabled="disabled"
      placeholder="输入您的问题... (Enter 发送, Shift+Enter 换行)"
      @keydown="handleKeydown"
    />
    <div class="input-actions">
      <el-button
        v-if="!isStreaming"
        type="primary"
        :disabled="!input.trim() || disabled"
        @click="handleSend"
      >
        发送
      </el-button>
      <el-button
        v-else
        type="danger"
        @click="emit('stop')"
      >
        停止
      </el-button>
    </div>
  </div>
</template>

<style scoped>
.chat-input {
  padding: 12px 0;
}
.input-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}
</style>
