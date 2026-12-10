<template>
  <div class="directory-page">
    <PageHeading title="Справочник упражнений" description="Найдите нужное движение и сохраните любимые упражнения в избранное." />
    <div class="directory-card">

      <!-- Поиск и индикатор загрузки -->
      <div class="search-row">
        <input
          type="text"
          v-model="searchQuery"
          class="search-input"
          placeholder="Поиск: жим..."
          aria-label="Поиск упражнений"
        />

        <div class="mode-toggle">
          <button
            type="button"
            :class="['mode-btn', { active: !favoriteMode }]"
            :aria-pressed="!favoriteMode"
            @click="favoriteMode = false"
          >
            Все
          </button>
          <button
            type="button"
            :class="['mode-btn', { active: favoriteMode }]"
            :aria-pressed="favoriteMode"
            @click="favoriteMode = true"
          >
            Избранное
          </button>
        </div>

        <div v-if="isLoading" class="loading-indicator">
          <span class="spinner">⟳</span>
          <span>Загрузка...</span>
        </div>
      </div>

      <!-- Фильтр по группе мышц (одна группа) -->
      <div class="muscle-filter-bar">
        <span class="filter-label">Группа мышц:</span>

        <div class="muscle-chips">
          <button
            v-for="group in muscleGroups"
            :key="group.id"
            type="button"
            :class="['muscle-chip', { selected: selectedGroupId === group.id }]"
            :aria-pressed="selectedGroupId === group.id"
            @click="toggleGroup(group.id)"
          >
            <span class="chip-mark">
              {{ selectedGroupId === group.id ? '✓' : '+' }}
            </span>
            <span>{{ group.name }}</span>
          </button>

          <button
            v-if="selectedGroupId !== null || searchQuery.trim() !== ''"
            type="button"
            class="reset-btn"
            @click="resetFilters"
          >
            Сбросить
          </button>
        </div>
      </div>

      <!-- Список упражнений -->
      <p class="results-count" role="status">{{ isLoading ? 'Ищем упражнения…' : `Найдено упражнений: ${visibleExercises.length}` }}</p>
      <div v-if="error" class="empty-state">
        <p>{{ error }}</p>
        <button type="button" class="btn-secondary" @click="loadMuscleGroups(); loadExercises()">Повторить загрузку</button>
      </div>
      <div class="exercises-list">
        <div v-for="ex in visibleExercises" :key="ex.id" class="exercise-item">
          <div class="exercise-main">
            <h2 class="exercise-name">{{ ex.name }}</h2>
            <div class="target-muscles">
              <span class="target-label">Целевые группы мышц:</span>
              <span
                v-for="group in ex.muscle_groups"
                :key="group.id"
                :class="['muscle-tag', { primary: group.is_primary }]"
              >
                {{ group.name }}
              </span>
            </div>
            <p class="exercise-duration">≈ {{ ex.duration_min }} мин на подход</p>
          </div>

          <button
            type="button"
            :class="['fav-toggle-btn', { active: ex.is_favorite }]"
            :disabled="ex.pending"
            :aria-pressed="ex.is_favorite"
            :aria-label="`${ex.is_favorite ? 'Убрать из избранного' : 'В избранное'}: ${ex.name}`"
            @click="toggleFavorite(ex)"
          >
            <span v-if="ex.is_favorite">★ В избранном</span>
            <span v-else>☆ В избранное</span>
          </button>
        </div>

        <p v-if="visibleExercises.length === 0 && !isLoading && !error" class="empty-state">
          {{ favoriteMode ? 'Нет избранных упражнений по выбранным фильтрам.' : 'Упражнения не найдены. Попробуйте изменить поиск или сбросить фильтры.' }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import PageHeading from '@/components/PageHeading.vue'
import {
  getExercises,
  getMuscleGroups,
  addFavorite,
  removeFavorite,
} from '@/api/exercises'
import { useToast } from '@/stores/toast'

const exercises = ref([])
const muscleGroups = ref([])
const searchQuery = ref('')
const selectedGroupId = ref(null)
const favoriteMode = ref(false)
const isLoading = ref(false)
const error = ref('')
const { showError } = useToast()

let searchTimeout = null
// Номер последнего запроса: ответ более старого запроса не должен перезаписать свежий
let requestCounter = 0

// Упражнения с учётом поиска, группы мышц и режима «Избранное»
const visibleExercises = computed(() => {
  let list = exercises.value

  const q = searchQuery.value.trim().toLowerCase()
  if (q) {
    list = list.filter((ex) => ex.name.toLowerCase().includes(q))
  }

  if (selectedGroupId.value !== null) {
    list = list.filter((ex) => ex.muscle_groups.some((g) => g.id === selectedGroupId.value))
  }

  if (favoriteMode.value) {
    list = list.filter((ex) => ex.is_favorite === true)
  }

  return list
})

async function loadExercises() {
  const requestId = ++requestCounter
  isLoading.value = true
  error.value = ''
  try {
    const data = await getExercises({
      search: searchQuery.value.trim(),
      muscle_group_id: selectedGroupId.value,
    })
    if (requestId !== requestCounter) return
    exercises.value = data
  } catch (e) {
    if (requestId !== requestCounter) return
    error.value = e.message
    showError(e.message)
  } finally {
    if (requestId === requestCounter) isLoading.value = false
  }
}

async function loadMuscleGroups() {
  try {
    muscleGroups.value = await getMuscleGroups()
  } catch (e) {
    error.value = e.message
    showError(e.message)
  }
}

onMounted(() => {
  loadMuscleGroups()
  loadExercises()
})

onUnmounted(() => clearTimeout(searchTimeout))

// Поиск отправляем с задержкой 300 мс, чтобы не делать запрос на каждую букву
watch(searchQuery, () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(loadExercises, 300)
})

// Смена группы мышц обновляет список сразу
watch(selectedGroupId, loadExercises)

const toggleGroup = (id) => {
  selectedGroupId.value = selectedGroupId.value === id ? null : id
}

const resetFilters = () => {
  searchQuery.value = ''
  selectedGroupId.value = null
}

// Меняем отметку сразу, а при ошибке сервера возвращаем обратно
const toggleFavorite = async (exercise) => {
  if (exercise.pending) return
  const wasFavorite = exercise.is_favorite
  exercise.is_favorite = !wasFavorite
  exercise.pending = true
  try {
    if (wasFavorite) {
      await removeFavorite(exercise.id)
    } else {
      await addFavorite(exercise.id)
    }
  } catch (e) {
    exercise.is_favorite = wasFavorite
    showError(e.message)
  } finally {
    exercise.pending = false
  }
}
</script>

<style scoped>
@layer legacy {
.directory-page {
  width: 100%;
  max-width: 1040px;
  margin: 20px auto;
  padding: 0 16px;
  color: #0f172a;
}

.directory-card {
  border: 1px solid #475569;
  background-color: #ffffff;
  color: #0f172a;
  padding: 20px 24px;
}

.page-title {
  margin: 0 0 16px;
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

/* Поиск и загрузка */
.search-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px;
  margin-bottom: 14px;
}

.search-input {
  flex: 1;
  min-width: 240px;
  max-width: 560px;
  padding: 8px 12px;
  border: 1px solid #475569;
  background-color: #ffffff;
  color: #0f172a;
  font-size: 0.95rem;
}

.search-input::placeholder {
  color: #64748b;
}

.loading-indicator {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #2563eb;
  font-style: italic;
  font-weight: 600;
  font-size: 0.9rem;
}

.spinner {
  display: inline-block;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* Фильтр по группам мышц */
.muscle-filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  padding: 10px 14px;
  border: 1px solid #64748b;
  background-color: #ffffff;
  margin-bottom: 18px;
}

.filter-label {
  font-weight: 700;
  font-size: 0.9rem;
  color: #0f172a;
}

.muscle-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.muscle-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid #64748b;
  border-radius: 3px;
  background-color: #ffffff;
  color: #0f172a;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.muscle-chip.selected {
  background-color: #dbeafe;
  border-color: #1d4ed8;
  color: #1e3a8a;
}

.reset-btn {
  padding: 4px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 3px;
  background-color: #f8fafc;
  color: #475569;
  font-size: 0.8rem;
  cursor: pointer;
}

/* Список карточек */
.exercises-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.exercise-item {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  padding: 14px 18px;
  border: 1px solid #475569;
  background-color: #ffffff;
}

.exercise-name {
  margin: 0 0 8px;
  font-size: 1.05rem;
  font-weight: 700;
  color: #0f172a;
}

.target-muscles {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.target-label {
  font-size: 0.85rem;
  color: #475569;
}

.muscle-tag {
  padding: 2px 10px;
  border: 1px solid #64748b;
  border-radius: 4px;
  background-color: #f1f5f9;
  color: #0f172a;
  font-size: 0.82rem;
  font-weight: 600;
}

.fav-toggle-btn {
  min-width: 170px;
  padding: 8px 14px;
  border: 1px solid #64748b;
  background-color: #ffffff;
  color: #334155;
  font-weight: 700;
  font-size: 0.85rem;
  cursor: pointer;
  transition: all 0.15s;
}

.fav-toggle-btn.active {
  background-color: #fef3c7;
  border-color: #b45309;
  color: #92400e;
}

.empty-state {
  text-align: center;
  color: #64748b;
  padding: 24px 0;
  margin: 0;
}

.muscle-tag.primary {
  font-weight: 700;
}

.exercise-duration {
  margin: 6px 0 0;
  font-size: 0.875rem;
  color: #64748b;
}

.fav-toggle-btn:disabled {
  opacity: 0.6;
  cursor: default;
}

/* Переключатель режимов Все / Избранное */
.mode-toggle {
  display: flex;
  gap: 6px;
}

.mode-btn {
  padding: 6px 12px;
  border: 1px solid #64748b;
  border-radius: 3px;
  background-color: #f8fafc;
  color: #0f172a;
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
}

.mode-btn.active {
  background-color: #dbeafe;
  border-color: #2563eb;
  color: #1e3a8a;
}

}
</style>
