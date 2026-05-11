<script setup lang="ts">
withDefaults(defineProps<{ description?: string; image?: string }>(), {
  description: '暂无数据',
})
</script>

<template>
  <div class="empty-state">
    <el-empty :description="description" :image="image || undefined">
      <template v-if="$slots.default" #default>
        <slot />
      </template>
    </el-empty>
  </div>
</template>

<style scoped>
.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200px;
}
</style>
