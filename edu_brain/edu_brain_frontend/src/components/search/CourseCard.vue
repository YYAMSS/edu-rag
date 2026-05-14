<script setup lang="ts">
import { Collection } from '@element-plus/icons-vue'

interface Course {
  name: string
  description?: string
  target_audience?: string
  chapter_count?: number
}
defineProps<{ course: Course }>()
</script>

<template>
  <div class="course-card">
    <div class="card-header">
      <el-icon :size="18" color="#6366f1"><Collection /></el-icon>
      <h4 class="course-name">{{ course.name }}</h4>
    </div>
    <p v-if="course.description" class="course-desc">
      {{ course.description.length > 200 ? course.description.slice(0, 200) + '...' : course.description }}
    </p>
    <div class="course-meta">
      <el-tag v-if="course.target_audience" size="small" type="info" effect="plain" round>
        {{ course.target_audience }}
      </el-tag>
      <span v-if="course.chapter_count !== undefined" class="chapter-count">
        {{ course.chapter_count }} 章节
      </span>
    </div>
  </div>
</template>

<style scoped>
.course-card {
  padding: 18px 20px;
  margin-bottom: 10px;
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  transition: all 180ms ease;
}

.course-card:hover {
  border-color: #a5b4fc;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.06);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.course-name {
  font-family: 'Nunito', sans-serif;
  font-size: 16px;
  font-weight: 700;
  color: #1e1b4b;
  margin: 0;
}

.course-desc {
  color: #64748b;
  font-size: 13px;
  line-height: 1.6;
  margin-bottom: 10px;
}

.course-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.chapter-count {
  font-size: 12px;
  color: #a5b4c3;
}
</style>
