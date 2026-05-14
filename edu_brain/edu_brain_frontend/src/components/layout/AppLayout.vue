<script setup lang="ts">
import AppSidebar from './AppSidebar.vue'
</script>

<template>
  <el-container class="app-layout">
    <el-aside :width="'230px'" class="app-aside">
      <AppSidebar />
    </el-aside>
    <el-main class="app-main">
      <slot />
    </el-main>
  </el-container>
</template>

<style scoped>
.app-layout {
  height: 100%;
}

.app-aside {
  height: 100%;
  overflow: hidden;
}

.app-main {
  height: 100%;
  padding: 24px 28px;
  overflow-y: auto;
  background: #f5f3ff;
}
</style>
