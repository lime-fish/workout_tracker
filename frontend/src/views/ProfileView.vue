<template>
  <div class="profile-page">
    <PageHeading title="Профиль" description="Ваши тренировки складываются в достижения. Продолжайте в своём темпе." />
    <div class="profile-card">
      <!-- Состояние авторизованного пользователя -->
      <template v-if="authUser">
        <div class="profile-top">
          <div class="user-info">
            <div class="avatar-circle" aria-hidden="true">{{ authUser.username.slice(0, 1).toUpperCase() }}</div>

            <div class="user-details">
               <h2 class="user-name">{{ authUser.username }}</h2>
              <p class="user-status">
                {{ authUser.email }} • Регистрация: {{ formatDateTime(authUser.created_at) }} • {{ completedWorkouts }} завершённые тренировки
              </p>
            </div>
          </div>

          <button
            type="button"
            class="logout-btn"
            @click="logout"
          >
            Выйти из аккаунта
          </button>
        </div>

        <section class="achievements-section">
          <h2 class="section-title">Мои достижения</h2>
          <p v-if="isLoading" role="status">Загружаем достижения…</p>

          <div class="achievements-grid">
            <article
              v-for="item in achievements"
              :key="item.id"
              class="achievement-card"
            >
              <div class="badge-wrapper" aria-hidden="true">
                <div class="badge-oval">
                  <span class="badge-star">★</span>
                </div>
              </div>

              <h3 class="achievement-title">{{ item.title }}</h3>
              <p class="achievement-desc">{{ item.description }}</p>
              <p class="achievement-date">Получено: {{ formatDateTime(item.earned_at) }}</p>
            </article>

            <p v-if="achievements.length === 0 && !isLoading" class="empty-state">
              Пока нет достижений. Завершите первую тренировку.
            </p>
          </div>
        </section>
      </template>

      <!-- Состояние после выхода из аккаунта -->
      <template v-else>
        <div class="logged-out-box">
          <h2>Вы вышли из аккаунта</h2>
          <p>Сессия завершена.</p>
          <button
            type="button"
            class="relogin-btn"
            @click="router.push('/login')"
          >
            Войти снова
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import PageHeading from '@/components/PageHeading.vue';
import { useRouter } from 'vue-router';
import { useAuth } from '@/stores/auth';
import { useToast } from '@/stores/toast';
import { formatDateTime } from '@/utils/date';
import { getAchievements } from '@/api/achievements';
import { getWorkouts } from '@/api/workouts';

const router = useRouter();
const { user: authUser, logout: authLogout } = useAuth();
const { showError } = useToast();

const achievements = ref([]);
const completedWorkouts = ref(0);
const isLoading = ref(false);

const logout = () => {
  authLogout();
  router.push('/login');
};

async function loadProfile() {
  isLoading.value = true;
  try {
    const [achievementsData, workoutsData] = await Promise.all([
      getAchievements(),
      getWorkouts({ status: 'done' }),
    ]);
    achievements.value = achievementsData || [];
    completedWorkouts.value = Array.isArray(workoutsData) ? workoutsData.length : 0;
  } catch (e) {
    showError(e.message);
  } finally {
    isLoading.value = false;
  }
}

onMounted(loadProfile);
</script>

<style scoped>
@layer legacy {
.profile-page {
  width: 100%;
  max-width: 1040px;
  margin: 20px auto;
  padding: 0 16px;
  color: #0f172a;
}

.profile-card {
  border: 1px solid #475569;
  background-color: #ffffff;
  color: #0f172a;
  padding: 28px 28px 32px;
}

/* Верхняя часть профиля */
.profile-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 32px;
}

.user-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 24px;
}

.avatar-circle {
  width: 104px;
  height: 104px;
  border-radius: 50%;
  border: 1px solid #334155;
  background-color: #f1f5f9;
  flex-shrink: 0;
}

.user-name {
  margin: 0 0 6px;
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.user-status {
  margin: 0;
  font-size: 0.95rem;
  color: #475569;
}

.logout-btn {
  padding: 12px 24px;
  border: 1px solid #b91c1c;
  border-radius: 6px;
  background-color: #fee2e2;
  color: #991b1b;
  font-weight: 700;
  font-size: 0.95rem;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.logout-btn:hover {
  background-color: #fecaca;
}

/* Достижения */
.section-title {
  margin: 0 0 18px;
  font-size: 1.15rem;
  font-weight: 700;
  color: #0f172a;
}

.achievements-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

@media (max-width: 820px) {
  .achievements-grid {
    grid-template-columns: 1fr;
  }
}

.achievement-card {
  border: 1px solid #475569;
  background-color: #ffffff;
  padding: 24px 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.badge-wrapper {
  margin-bottom: 20px;
  min-height: 68px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.badge-oval {
  width: 108px;
  height: 62px;
  border-radius: 50%;
  background-color: #ecc938;
  border: 1px solid #334155;
  display: flex;
  align-items: center;
  justify-content: center;
}

.badge-star {
  color: #784b12;
  font-size: 1.25rem;
  line-height: 1;
}

.achievement-title {
  margin: 0 0 6px;
  font-size: 1rem;
  font-weight: 700;
  color: #0f172a;
}

.achievement-desc {
  margin: 0;
  font-size: 0.85rem;
  color: #64748b;
}

.achievement-date {
  margin: 10px 0 0;
  font-size: 0.8rem;
  color: #475569;
}

/* Пустое состояние */
.empty-state {
  text-align: center;
  color: #64748b;
  padding: 24px 0;
  margin: 0;
  grid-column: 1 / -1;
}

/* Экран после выхода */
.logged-out-box {
  text-align: center;
  padding: 36px 16px;
}

.logged-out-box h2 {
  margin: 0 0 8px;
  color: #0f172a;
}

.logged-out-box p {
  margin: 0 0 20px;
  color: #475569;
}

.relogin-btn {
  padding: 10px 20px;
  border: 1px solid #2563eb;
  border-radius: 6px;
  background-color: #dbeafe;
  color: #1e3a8a;
  font-weight: 700;
  cursor: pointer;
}
}
</style>
