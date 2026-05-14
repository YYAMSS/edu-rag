<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import { User, Message, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const authStore = useAuthStore()

const form = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
})
const loading = ref(false)

async function handleRegister() {
  if (!form.username || form.username.length < 3) {
    ElMessage.warning('用户名至少 3 个字符')
    return
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
    ElMessage.warning('请输入有效的邮箱地址')
    return
  }
  if (form.password.length < 6) {
    ElMessage.warning('密码至少 6 位')
    return
  }
  if (form.password !== form.confirmPassword) {
    ElMessage.warning('两次密码不一致')
    return
  }
  loading.value = true
  try {
    await authStore.register(form.username, form.email, form.password)
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch {
    ElMessage.error('注册失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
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
        <h1>创建账号</h1>
        <p class="brand-sub">加入 EduRAG，开启智能学习</p>
      </div>

      <el-form class="auth-form" @submit.prevent="handleRegister">
        <el-form-item>
          <el-input
            v-model="form.username"
            placeholder="用户名 (3-20 字符)"
            :prefix-icon="User"
            size="large"
            class="auth-input"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.email"
            placeholder="邮箱"
            :prefix-icon="Message"
            size="large"
            class="auth-input"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码 (至少 6 位)"
            :prefix-icon="Lock"
            size="large"
            show-password
            class="auth-input"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.confirmPassword"
            type="password"
            placeholder="确认密码"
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
            @click="handleRegister"
          >
            注 册
          </el-button>
        </el-form-item>
      </el-form>

      <p class="auth-footer">
        已有账号？<router-link to="/login">去登录</router-link>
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
  width: 440px;
  padding: 40px 42px 34px;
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
  margin-bottom: 26px;
}

.brand-mark {
  width: 48px;
  height: 48px;
  margin: 0 auto 12px;
  border-radius: 15px;
  background: linear-gradient(135deg, #6366f1 0%, #818cf8 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6px 20px rgba(99, 102, 241, 0.3);
}

.brand-letter {
  font-family: 'Nunito', sans-serif;
  font-size: 22px;
  font-weight: 800;
  color: #ffffff;
}

.card-header h1 {
  font-family: 'Nunito', sans-serif;
  font-size: 24px;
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
  margin-bottom: 14px;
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
