<script setup lang="ts">
import { useRoute } from 'vue-router'
import AppLayout from '@/components/layout/AppLayout.vue'

const route = useRoute()
const isFullPage = () => route.path === '/login' || route.path === '/register'
</script>

<template>
  <AppLayout v-if="!isFullPage()">
    <router-view />
  </AppLayout>
  <router-view v-else />
</template>
