<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessageBox } from 'element-plus'

const route = useRoute()
const authStore = useAuthStore()

const menus = [
  { title: '知识查询', path: '/', icon: 'Search' },
  { title: '资料导入', path: '/ingest', icon: 'Upload' },
  { title: '历史记录', path: '/history', icon: 'Clock' },
]

const activeMenu = computed(() => route.path)

function handleLogout() {
  ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
    .then(() => authStore.logout())
    .catch(() => {})
}
</script>

<template>
  <div class="app-sidebar">
    <div class="sidebar-header">
      <h3>📖 教育知识库</h3>
    </div>
    <el-menu :default-active="activeMenu" :router="true" class="sidebar-menu">
      <el-menu-item v-for="m in menus" :key="m.path" :index="m.path">
        <el-icon><component :is="m.icon" /></el-icon>
        <span>{{ m.title }}</span>
      </el-menu-item>
    </el-menu>
    <div class="sidebar-footer">
      <div class="user-info">
        <span class="username">{{ authStore.user?.username || '未登录' }}</span>
        <el-tag v-if="authStore.user?.role" size="small" type="info">
          {{ authStore.user.role }}
        </el-tag>
      </div>
      <el-button text type="danger" size="small" @click="handleLogout">退出登录</el-button>
    </div>
  </div>
</template>

<style scoped>
.app-sidebar {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #e4e7ed;
}
.sidebar-header {
  padding: 16px 20px;
  border-bottom: 1px solid #e4e7ed;
}
.sidebar-header h3 { margin: 0; font-size: 16px; }
.sidebar-menu { flex: 1; border-right: none; }
.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid #e4e7ed;
}
.user-info { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.username { font-size: 14px; font-weight: 500; }
</style>
