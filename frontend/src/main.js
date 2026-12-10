import './assets/main.css'

import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { setUnauthorizedHandler } from '@/api/client'
import { useAuth } from '@/stores/auth'

// Если сервер ответил 401 (сессия закончилась), сбрасываем профиль и идём на вход
setUnauthorizedHandler(() => {
  useAuth().user.value = null
  router.push('/login')
})

createApp(App).use(router).mount('#app')