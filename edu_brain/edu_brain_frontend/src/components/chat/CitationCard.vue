<script setup lang="ts">
import type { Citation } from '@/types/chat'
import { Document, CollectionTag } from '@element-plus/icons-vue'

defineProps<{ citations: Citation[] }>()
</script>

<template>
  <div v-if="citations.length" class="citation-card">
    <div class="citation-header">
      <el-icon :size="14"><CollectionTag /></el-icon>
      <span>引用来源</span>
      <span class="citation-count">{{ citations.length }}</span>
    </div>

    <el-collapse v-if="citations.length > 3">
      <el-collapse-item :title="`共 ${citations.length} 条引用`">
        <div v-for="(c, i) in citations" :key="i" class="citation-item">
          <el-icon :size="13"><Document /></el-icon>
          <span class="citation-file">{{ c.file_name }}</span>
          <span class="citation-course">{{ c.course_name }}</span>
        </div>
      </el-collapse-item>
    </el-collapse>

    <div v-else class="citation-list">
      <div v-for="(c, i) in citations" :key="i" class="citation-item">
        <el-icon :size="13"><Document /></el-icon>
        <span class="citation-file">{{ c.file_name }}</span>
        <span class="citation-course">{{ c.course_name }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.citation-card {
  margin-top: 10px;
  padding: 10px 14px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 12px;
  font-size: 12px;
}

.citation-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #1e1b4b;
  margin-bottom: 6px;
}

.citation-count {
  background: #f59e0b;
  color: #ffffff;
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 10px;
  font-weight: 700;
  font-family: 'Nunito', sans-serif;
}

.citation-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.citation-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
}

.citation-file {
  color: #6366f1;
  font-weight: 500;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.citation-course {
  color: #64748b;
  font-size: 11px;
}

.citation-card :deep(.el-collapse-item__header) {
  font-size: 12px;
  height: 32px;
  line-height: 32px;
  border: none;
  background: transparent;
  color: #6366f1;
  font-weight: 500;
}

.citation-card :deep(.el-collapse-item__wrap) {
  border: none;
  background: transparent;
}

.citation-card :deep(.el-collapse-item__content) {
  padding-bottom: 0;
}
</style>
