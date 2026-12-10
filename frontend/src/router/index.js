import { createRouter, createWebHistory } from 'vue-router'
import { tokenStorage } from '@/api/client'
import { useAuth } from '@/stores/auth'

import LoginView from '@/views/LoginView.vue'
import RegisterView from '@/views/RegisterView.vue'
import DiaryView from '@/views/DiaryView.vue'
import ProgramsView from '@/views/ProgramsView.vue'
import AnalyticsView from '@/views/AnalyticsView.vue'
import DirectoryView from '@/views/DirectoryView.vue'
import ProfileView from '@/views/ProfileView.vue'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: '/', redirect: '/diary' },
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/register', component: RegisterView, meta: { public: true } },
    { path: '/diary', component: DiaryView },
    { path: '/programs', component: ProgramsView },
    { path: '/analytics', component: AnalyticsView },
    { path: '/directory', component: DirectoryView },
    { path: '/profile', component: ProfileView },
    { path: '/:pathMatch(.*)*', redirect: '/diary' },
  ],
})

// Проверка перед каждым переходом
router.beforeEach(async (to) => {
  const auth = useAuth()

  // Уже вошедшему пользователю страницы входа не нужны
  if (to.meta.public) {
    return tokenStorage.get() ? '/diary' : true
  }

  // Без токена нельзя на защищённые страницы
  if (!tokenStorage.get()) return '/login'

  // Токен есть, а профиль ещё не загружен (например, после F5)
  if (!auth.user.value) {
    try {
      await auth.loadUser()
    } catch (error) {
      // 401: токен недействителен (обёртка уже удалила его)
      if (error.status === 401) return '/login'
      // иначе сервер недоступен: пускаем, страницы сами покажут ошибку
    }
  }
})

export default router
