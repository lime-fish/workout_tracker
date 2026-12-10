import { ref } from 'vue'
import * as authApi from '@/api/auth'
import { tokenStorage } from '@/api/client'

// Один общий объект пользователя на всё приложение
const user = ref(null)

export function useAuth() {
  async function loadUser() {
    user.value = await authApi.getMe()
  }

  async function login(email, password) {
    const result = await authApi.login({ email, password })
    tokenStorage.set(result.access_token)
    await loadUser()
  }

  // Регистрация сразу возвращает токен, отдельный вход не нужен
  async function register(email, username, password) {
    const result = await authApi.register({ email, username, password })
    tokenStorage.set(result.access_token)
    await loadUser()
  }

  function logout() {
    tokenStorage.clear()
    user.value = null
  }

  return { user, loadUser, login, register, logout }
}