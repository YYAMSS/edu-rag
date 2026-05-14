<script setup lang="ts">
import type { RetrievalMode } from '@/types/chat'
import { ChatDotRound, Collection, Document, EditPen } from '@element-plus/icons-vue'

defineProps<{ modelValue: RetrievalMode }>()
const emit = defineEmits<{ 'update:modelValue': [value: RetrievalMode] }>()

const tabs = [
  { label: '知识问答', value: 'knowledge_qa' as const, icon: ChatDotRound },
  { label: '课程检索', value: 'course_search' as const, icon: Collection },
  { label: '文档检索', value: 'doc_search' as const, icon: Document },
  { label: '题库检索', value: 'question_search' as const, icon: EditPen },
]

function onChange(val: string) {
  emit('update:modelValue', val as RetrievalMode)
}
</script>

<template>
  <div class="mode-switch">
    <button
      v-for="tab in tabs"
      :key="tab.value"
      class="mode-tab"
      :class="{ active: modelValue === tab.value }"
      @click="onChange(tab.value)"
    >
      <el-icon :size="16"><component :is="tab.icon" /></el-icon>
      <span>{{ tab.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.mode-switch {
  display: flex;
  gap: 4px;
  padding: 5px;
  background: #ede9fe;
  border-radius: 14px;
  width: fit-content;
  margin-bottom: 20px;
}

.mode-tab {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 9px 18px;
  border: none;
  border-radius: 10px;
  background: transparent;
  color: #64748b;
  font-size: 13px;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: all 180ms ease;
  white-space: nowrap;
}

.mode-tab:hover {
  color: #6366f1;
  background: rgba(255, 255, 255, 0.5);
}

.mode-tab.active {
  background: #ffffff;
  color: #6366f1;
  font-weight: 700;
  box-shadow: 0 2px 6px rgba(99, 102, 241, 0.1);
}
</style>
