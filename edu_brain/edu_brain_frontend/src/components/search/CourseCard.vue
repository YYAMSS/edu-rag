<script setup lang="ts">
interface Course {
  name: string
  description?: string
  target_audience?: string
  chapter_count?: number
}
defineProps<{ course: Course }>()
</script>

<template>
  <el-card class="course-card" shadow="hover">
    <template #header>
      <span class="course-name">{{ course.name }}</span>
    </template>
    <p v-if="course.description" class="course-desc">
      {{ course.description.length > 200 ? course.description.slice(0, 200) + '...' : course.description }}
    </p>
    <div class="course-meta">
      <el-tag v-if="course.target_audience" size="small" type="info">
        {{ course.target_audience }}
      </el-tag>
      <span v-if="course.chapter_count !== undefined" class="chapter-count">
        {{ course.chapter_count }} 章节
      </span>
    </div>
  </el-card>
</template>

<style scoped>
.course-card { margin-bottom: 12px; }
.course-name { font-size: 16px; font-weight: 600; }
.course-desc { color: var(--el-text-color-secondary); margin-bottom: 8px; }
.course-meta { display: flex; align-items: center; gap: 8px; }
</style>
