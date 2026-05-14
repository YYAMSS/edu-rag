<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)

async function handleLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await authStore.login(form.username, form.password)
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch {
    ElMessage.error('登录失败，请检查用户名和密码')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <!-- 装饰背景 -->
    <div class="bg-decor">
      <div class="blob blob-1" />
      <div class="blob blob-2" />
      <div class="blob blob-3" />
    </div>

    <div class="auth-card">
      <div class="card-header">
        <div class="brand-mark">
          <span class="brand-letter">E</span>
        </div>
        <h1>EduRAG</h1>
        <p class="brand-sub">教育知识库 · AI 智能学习助手</p>
      </div>

      <el-form class="auth-form" @submit.prevent="handleLogin">
        <el-form-item>
          <el-input
            v-model="form.username"
            placeholder="用户名"
            :prefix-icon="User"
            size="large"
            class="auth-input"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            :prefix-icon="Lock"
            size="large"
            show-password
            class="auth-input"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="auth-submit"
            @click="handleLogin"
          >
            登 录
          </el-button>
        </el-form-item>
      </el-form>

      <p class="auth-footer">
        没有账号？<router-link to="/register">去注册</router-link>
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
  background: linear-gradient(160deg, #f5f3ff 0%, #ede9fe 40%, #fef3c7 100%);
}

/* 装饰性彩色光斑 */
.bg-decor {
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
}

.blob {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.5;
}

.blob-1 {
  width: 400px;
  height: 400px;
  background: #c7d2fe;
  top: -15%;
  right: -10%;
}

.blob-2 {
  width: 300px;
  height: 300px;
  background: #fef3c7;
  bottom: -12%;
  left: -8%;
}

.blob-3 {
  width: 200px;
  height: 200px;
  background: #d1fae5;
  top: 40%;
  left: 50%;
}

.auth-card {
  position: relative;
  z-index: 1;
  width: 420px;
  padding: 44px 42px 38px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-radius: 24px;
  box-shadow:
    0 2px 6px rgba(99, 102, 241, 0.04),
    0 12px 40px rgba(99, 102, 241, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.6);
}

.card-header {
  text-align: center;
  margin-bottom: 30px;
}

.brand-mark {
  width: 52px;
  height: 52px;
  margin: 0 auto 14px;
  border-radius: 16px;
  background: linear-gradient(135deg, #6366f1 0%, #818cf8 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6px 20px rgba(99, 102, 241, 0.3);
}

.brand-letter {
  font-family: 'Nunito', sans-serif;
  font-size: 24px;
  font-weight: 800;
  color: #ffffff;
}

.card-header h1 {
  font-family: 'Nunito', sans-serif;
  font-size: 26px;
  font-weight: 800;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 6px;
  letter-spacing: -0.02em;
}

.brand-sub {
  font-size: 13px;
  color: #64748b;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 18px;
}

.auth-input :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 0 0 1.5px #e0e7ff;
  padding: 2px 16px;
  transition: all 200ms ease;
  background: #faf9ff;
}

.auth-input :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1.5px #a5b4fc;
  background: #ffffff;
}

.auth-input :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
  background: #ffffff;
}

.auth-submit {
  width: 100%;
  border-radius: 12px;
  height: 46px;
  font-size: 15px;
  font-weight: 700;
  font-family: 'Nunito', sans-serif;
  letter-spacing: 0.04em;
  background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
  border: none;
  transition: all 200ms ease;
  box-shadow: 0 4px 14px rgba(99, 102, 241, 0.3);
}

.auth-submit:not(.is-loading):hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(99, 102, 241, 0.4);
}

.auth-footer {
  text-align: center;
  font-size: 13px;
  color: #64748b;
}

.auth-footer a {
  color: #6366f1;
  font-weight: 600;
}
</style>
