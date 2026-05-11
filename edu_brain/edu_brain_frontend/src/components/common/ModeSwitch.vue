<script setup lang="ts">
import type { RetrievalMode } from '@/types/chat'

defineProps<{ modelValue: RetrievalMode }>()
const emit = defineEmits<{ 'update:modelValue': [value: RetrievalMode] }>()

const tabs = [
  { label: '知识问答', value: 'knowledge_qa' as const },
  { label: '课程检索', value: 'course_search' as const },
  { label: '文档检索', value: 'doc_search' as const },
  { label: '题库检索', value: 'question_search' as const },
]

function onChange(val: string) {
  emit('update:modelValue', val as RetrievalMode)
}
</script>

<template>
  <el-tabs :model-value="modelValue" @update:model-value="onChange">
    <el-tab-pane
      v-for="tab in tabs"
      :key="tab.value"
      :label="tab.label"
      :name="tab.value"
    />
  </el-tabs>
</template>
