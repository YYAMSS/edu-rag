<script setup lang="ts">
import type { Citation } from '@/types/chat'

defineProps<{ citations: Citation[] }>()
</script>

<template>
  <div v-if="citations.length" class="citation-card">
    <div class="citation-title">📚 来源卡片</div>
    <el-collapse v-if="citations.length > 3">
      <el-collapse-item :title="`${citations.length} 条引用来源`">
        <div v-for="(c, i) in citations" :key="i" class="citation-item">
          <span class="file-name">{{ c.file_name }}</span>
          <span class="course-name">{{ c.course_name }}</span>
        </div>
      </el-collapse-item>
    </el-collapse>
    <div v-else>
      <div v-for="(c, i) in citations" :key="i" class="citation-item">
        <span class="file-name">{{ c.file_name }}</span>
        <span class="course-name">{{ c.course_name }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.citation-card { margin-top: 8px; padding: 8px 12px; background: #f5f7fa; border-radius: 6px; font-size: 12px; }
.citation-title { font-weight: 600; margin-bottom: 6px; }
.citation-item { display: flex; gap: 8px; margin-bottom: 4px; }
.file-name { color: var(--el-color-primary); }
.course-name { color: var(--el-text-color-secondary); }
</style>
