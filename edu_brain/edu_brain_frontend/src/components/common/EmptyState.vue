<script setup lang="ts">
import { FolderOpened } from '@element-plus/icons-vue'

withDefaults(defineProps<{ description?: string; image?: string }>(), {
  description: '暂无数据',
})
</script>

<template>
  <div class="empty-state">
    <div class="empty-icon">
      <el-icon :size="44"><FolderOpened /></el-icon>
    </div>
    <p class="empty-desc">{{ description }}</p>
    <div v-if="$slots.default" class="empty-action">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  padding: 40px 20px;
}

.empty-icon {
  width: 80px;
  height: 80px;
  border-radius: 20px;
  background: linear-gradient(135deg, #ede9fe 0%, #f5f3ff 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #a5b4fc;
  margin-bottom: 18px;
}

.empty-desc {
  font-size: 14px;
  color: #64748b;
  margin-bottom: 12px;
}

.empty-action {
  margin-top: 4px;
}
</style>
