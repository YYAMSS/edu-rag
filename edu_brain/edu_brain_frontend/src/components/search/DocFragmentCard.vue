<script setup lang="ts">
interface DocFragment {
  file_name?: string
  course_name?: string
  chapter_name?: string
  content?: string
}
defineProps<{ fragment: DocFragment }>()
</script>

<template>
  <el-card class="fragment-card" shadow="hover">
    <div class="fragment-source">
      <span v-if="fragment.file_name" class="file-name">{{ fragment.file_name }}</span>
      <span v-if="fragment.course_name" class="course-name">{{ fragment.course_name }}</span>
      <span v-if="fragment.chapter_name" class="chapter-name">{{ fragment.chapter_name }}</span>
    </div>
    <p v-if="fragment.content" class="fragment-content">{{ fragment.content }}</p>
  </el-card>
</template>

<style scoped>
.fragment-card { margin-bottom: 12px; }
.fragment-source { display: flex; gap: 8px; margin-bottom: 8px; font-size: 12px; color: var(--el-text-color-secondary); }
.fragment-content { color: var(--el-text-color-primary); line-height: 1.6; }
</style>
