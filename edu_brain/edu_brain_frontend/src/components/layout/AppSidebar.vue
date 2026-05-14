<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessageBox } from 'element-plus'
import { Search, Upload, Clock, SwitchButton } from '@element-plus/icons-vue'

const route = useRoute()
const authStore = useAuthStore()

const menus = [
  { title: '知识查询', path: '/', icon: Search },
  { title: '资料导入', path: '/ingest', icon: Upload },
  { title: '历史记录', path: '/history', icon: Clock },
]

const activeMenu = computed(() => route.path)

const roleLabel = computed(() => {
  const map: Record<string, string> = {
    admin: '管理员',
    teacher: '教师',
    student: '学生',
    assistant: '助教',
  }
  return authStore.user?.role ? map[authStore.user.role] || authStore.user.role : ''
})

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '退出确认', {
      type: 'warning',
      confirmButtonText: '退出',
      cancelButtonText: '取消',
    })
    authStore.logout()
  } catch { /* cancelled */ }
}
</script>

<template>
  <aside class="app-sidebar">
    <div class="sidebar-brand">
      <div class="brand-icon">
        <span class="brand-letter">E</span>
      </div>
      <div class="brand-text">
        <span class="brand-name">EduRAG</span>
        <span class="brand-desc">教育知识库</span>
      </div>
    </div>

    <nav class="sidebar-nav">
      <router-link
        v-for="m in menus"
        :key="m.path"
        :to="m.path"
        class="nav-item"
        :class="{ active: activeMenu === m.path }"
      >
        <el-icon :size="18"><component :is="m.icon" /></el-icon>
        <span class="nav-label">{{ m.title }}</span>
        <span v-if="activeMenu === m.path" class="nav-dot" />
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <div class="user-card">
        <div class="user-avatar">
          {{ authStore.user?.username?.charAt(0)?.toUpperCase() || '?' }}
        </div>
        <div class="user-meta">
          <span class="user-name">{{ authStore.user?.username || '未登录' }}</span>
          <span v-if="roleLabel" class="user-role">{{ roleLabel }}</span>
        </div>
      </div>
      <button class="logout-btn" @click="handleLogout">
        <el-icon :size="15"><SwitchButton /></el-icon>
        <span>退出登录</span>
      </button>
    </div>
  </aside>
</template>

<style scoped>
.app-sidebar {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #ffffff;
  border-right: 1px solid #ede9fe;
  user-select: none;
}

/* --- Brand --- */
.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 18px;
  border-bottom: 1px solid #f5f3ff;
}

.brand-icon {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: linear-gradient(135deg, #6366f1 0%, #818cf8 100%);
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(99, 102, 241, 0.25);
}

.brand-letter {
  font-family: 'Nunito', sans-serif;
  font-size: 18px;
  font-weight: 800;
  color: #ffffff;
}

.brand-text {
  display: flex;
  flex-direction: column;
}

.brand-name {
  font-family: 'Nunito', sans-serif;
  font-size: 17px;
  font-weight: 800;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.brand-desc {
  font-size: 11px;
  color: #64748b;
  line-height: 1.2;
}

/* --- Navigation --- */
.sidebar-nav {
  flex: 1;
  padding: 14px 10px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 14px;
  border-radius: 10px;
  color: #64748b;
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  transition: all 180ms ease;
}

.nav-item:hover {
  background: #f5f3ff;
  color: #6366f1;
}

.nav-item.active {
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(129, 140, 248, 0.06));
  color: #6366f1;
  font-weight: 600;
}

.nav-dot {
  position: absolute;
  right: 14px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #6366f1;
}

.nav-label {
  flex: 1;
}

/* --- Footer --- */
.sidebar-footer {
  padding: 14px;
  border-top: 1px solid #f5f3ff;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #f5f3ff;
  margin-bottom: 10px;
}

.user-avatar {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: linear-gradient(135deg, #6366f1, #818cf8);
  color: #ffffff;
  font-family: 'Nunito', sans-serif;
  font-size: 14px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-meta {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: #1e1b4b;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-role {
  font-size: 11px;
  color: #64748b;
}

.logout-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px;
  border: none;
  border-radius: 10px;
  background: transparent;
  color: #64748b;
  font-size: 13px;
  font-family: inherit;
  cursor: pointer;
  transition: all 180ms ease;
}

.logout-btn:hover {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.06);
}
</style>
