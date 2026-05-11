<script setup lang="ts">
import AppSidebar from './AppSidebar.vue'
</script>

<template>
  <el-container style="height: 100%">
    <el-aside :width="'220px'">
      <AppSidebar />
    </el-aside>
    <el-main style="padding: 20px; height: 100%; overflow-y: auto">
      <slot />
    </el-main>
  </el-container>
</template>
