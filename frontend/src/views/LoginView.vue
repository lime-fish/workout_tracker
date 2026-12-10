<template>
  <div class="auth-page">
    <form class="auth-card" @submit.prevent="submit">
      <span class="auth-brand"><span class="brand-mark" aria-hidden="true">↗</span> Трекер тренировок</span>
      <h1>С возвращением</h1>
      <p class="auth-description">Войдите, чтобы продолжить путь к своей цели.</p>

      <label>
        Почта
        <input v-model.trim="email" type="email" required autocomplete="email" />
      </label>

      <label>
        Пароль
        <input v-model="password" type="password" required autocomplete="current-password" />
      </label>

      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <button type="submit" class="submit-btn" :disabled="loading">
        {{ loading ? 'Входим...' : 'Войти' }}
      </button>

      <p class="switch">
        Нет аккаунта? <RouterLink to="/register">Зарегистрироваться</RouterLink>
      </p>
    </form>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '@/stores/auth'

const router = useRouter()
const auth = useAuth()

const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

const submit = async () => {
  if (loading.value) return
  error.value = ''
  loading.value = true
  try {
    await auth.login(email.value, password.value)
    router.push('/diary')
  } catch (e) {
    error.value = e.status === 401 ? 'Неверная почта или пароль' : e.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
@layer legacy {
.auth-page {
  display: flex;
  justify-content: center;
  padding: 48px 16px;
}
.auth-card {
  width: 100%;
  max-width: 380px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 24px;
  border: 2px solid #1e293b;
  border-radius: 8px;
  background: #fff;
}
h1 {
  margin: 0;
  font-size: 1.5rem;
}
label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-weight: 500;
}
input {
  padding: 10px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 1rem;
}
.submit-btn {
  padding: 10px 16px;
  border: 1px solid #2563eb;
  border-radius: 6px;
  background: #2563eb;
  color: #fff;
  font-weight: 600;
  cursor: pointer;
}
.submit-btn:disabled {
  opacity: 0.6;
  cursor: default;
}
.error {
  margin: 0;
  color: #b91c1c;
}
.switch {
  margin: 0;
  text-align: center;
}
}
</style>
