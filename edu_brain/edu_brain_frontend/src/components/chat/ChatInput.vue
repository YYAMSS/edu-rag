<script setup lang="ts">
import { ref } from 'vue'
import { Promotion, CircleClose } from '@element-plus/icons-vue'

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
    <div class="input-wrapper">
      <el-input
        v-model="input"
        type="textarea"
        :rows="2"
        :disabled="disabled"
        placeholder="输入问题... Enter 发送 / Shift+Enter 换行"
        class="input-field"
        @keydown="handleKeydown"
      />
      <div class="input-actions">
        <span class="input-hint">Enter 发送 · Shift+Enter 换行</span>
        <el-button
          v-if="!isStreaming"
          type="primary"
          :icon="Promotion"
          :disabled="!input.trim() || disabled"
          class="send-btn"
          @click="handleSend"
        >
          发送
        </el-button>
        <el-button
          v-else
          type="danger"
          :icon="CircleClose"
          class="stop-btn"
          @click="emit('stop')"
        >
          停止
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-input {
  padding: 16px 0 4px;
}

.input-wrapper {
  background: #ffffff;
  border: 1.5px solid #e0e7ff;
  border-radius: 16px;
  padding: 12px 14px 10px;
  transition: border-color 200ms ease, box-shadow 200ms ease;
}

.input-wrapper:focus-within {
  border-color: #818cf8;
  box-shadow: 0 0 0 4px rgba(99, 102, 241, 0.06);
}

.input-field :deep(.el-textarea__inner) {
  border: none;
  box-shadow: none;
  resize: none;
  padding: 0;
  font-size: 14px;
  line-height: 1.6;
  background: transparent;
}

.input-field :deep(.el-textarea__inner:focus) {
  box-shadow: none;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid #f5f3ff;
}

.input-hint {
  font-size: 11px;
  color: #a5b4c3;
}

.send-btn {
  border-radius: 10px;
  font-weight: 600;
  font-family: 'Nunito', sans-serif;
  padding: 6px 20px;
  transition: all 180ms ease;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  border: none;
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.25);
}

.send-btn:not(.is-disabled):hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.35);
}

.stop-btn {
  border-radius: 10px;
  font-weight: 600;
  padding: 6px 20px;
}
</style>
