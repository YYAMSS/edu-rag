<script setup lang="ts">
import { Document } from '@element-plus/icons-vue'

interface DocFragment {
  file_name?: string
  course_name?: string
  chapter_name?: string
  content?: string
}
defineProps<{ fragment: DocFragment }>()
</script>

<template>
  <div class="fragment-card">
    <div class="fragment-header">
      <el-icon :size="16" color="#6366f1"><Document /></el-icon>
      <span v-if="fragment.file_name" class="file-name">{{ fragment.file_name }}</span>
      <span v-if="fragment.course_name" class="course-tag">{{ fragment.course_name }}</span>
      <span v-if="fragment.chapter_name" class="chapter-tag">{{ fragment.chapter_name }}</span>
    </div>
    <p v-if="fragment.content" class="fragment-content">{{ fragment.content }}</p>
  </div>
</template>

<style scoped>
.fragment-card {
  padding: 18px 20px;
  margin-bottom: 10px;
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  transition: all 180ms ease;
}

.fragment-card:hover {
  border-color: #a5b4fc;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.06);
}

.fragment-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}

.file-name {
  font-weight: 600;
  color: #1e1b4b;
  font-size: 14px;
  font-family: 'Nunito', sans-serif;
}

.course-tag {
  font-size: 11px;
  background: #ede9fe;
  color: #6366f1;
  padding: 2px 8px;
  border-radius: 6px;
  font-weight: 500;
}

.chapter-tag {
  font-size: 11px;
  background: #fef3c7;
  color: #d97706;
  padding: 2px 8px;
  border-radius: 6px;
  font-weight: 500;
}

.fragment-content {
  color: #1e1b4b;
  font-size: 14px;
  line-height: 1.7;
  white-space: pre-wrap;
}
</style>
