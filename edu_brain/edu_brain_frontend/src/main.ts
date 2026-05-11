import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'

import App from './App.vue'
import router from './router'
import './assets/styles/global.scss'

// 开发模式：绕过认证
if (import.meta.env.VITE_DEV_BYPASS_AUTH === 'true') {
  const { DEV_ACCESS_TOKEN, DEV_REFRESH_TOKEN } = await import('@/dev-bypass')
  if (!localStorage.getItem('access_token')) {
    localStorage.setItem('access_token', DEV_ACCESS_TOKEN)
    localStorage.setItem('refresh_token', DEV_REFRESH_TOKEN)
  }
}

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })

app.mount('#app')
