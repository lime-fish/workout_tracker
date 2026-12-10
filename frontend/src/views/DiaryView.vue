<template>
  <div class="diary-page">
    <PageHeading v-if="!focusMode" title="Дневник тренировок" description="Сосредоточьтесь на тренировке. Каждый подход — шаг вперёд." />
    <!-- Верхняя панель управления -->
    <div class="top-bar">
      <div v-if="!focusMode" class="template-selector">
        <label for="plan-select"><strong>Программа</strong></label>
        <select id="plan-select" v-model="selectedPlanId" :disabled="loading || !plans.length">
          <option v-if="!plans.length" :value="null">Нет шаблонов</option>
          <option v-for="plan in plans" :key="plan.id" :value="plan.id">
            {{ plan.name }}
          </option>
        </select>
        <button
          type="button"
          class="btn-primary"
          :disabled="loading || !selectedPlanId || starting"
          @click="startSelected"
        >
          {{ starting ? 'Создаём...' : 'Начать тренировку' }}
        </button>
      </div>

      <div v-if="!focusMode && unfinished.length" class="template-selector">
        <label for="unfinished-select"><strong>Незавершённые:</strong></label>
        <select
          id="unfinished-select"
          :value="workout?.id"
          @change="openWorkout(Number($event.target.value))"
        >
          <option v-if="!unfinished.some(item => item.id === workout?.id)" :value="workout?.id" disabled>Выберите тренировку</option>
          <option v-for="item in unfinished" :key="item.id" :value="item.id">
            {{ item.name }} • {{ formatDateTime(item.date) }} ({{ item.sets_done }}/{{ item.sets_total }})
          </option>
        </select>
      </div>

      <label v-if="currentExercise || focusMode" class="focus-toggle">
        <input type="checkbox" v-model="focusMode" />
        <span>Фокус-режим</span>
      </label>
    </div>

    <p v-if="loading" class="hint-text">Загрузка...</p>
    <div v-else-if="!workout" class="empty-state">
      <span class="empty-icon" aria-hidden="true">↗</span>
      <h2>{{ plans.length ? 'Готовы к тренировке?' : 'Начните с вашей программы' }}</h2>
      <p>{{ plans.length ? 'Выберите программу выше и начните отмечать подходы.' : 'Создайте шаблон, добавьте упражнения и возвращайтесь за первым результатом.' }}</p>
      <RouterLink class="button-link" to="/programs">{{ plans.length ? 'Настроить программы' : 'Создать программу →' }}</RouterLink>
    </div>
    <p v-else-if="!currentExercise" class="hint-text">В тренировке нет подходов.</p>

    <!-- Основная карточка упражнения -->
    <div class="workout-card" v-if="workout">
      <div v-if="workoutFinished" class="finished-banner">
        Тренировка {{ workout.status === 'done' ? 'завершена' : 'пропущена' }}.
        Выполнено подходов: {{ summary.done }} из {{ summary.total }}<span v-if="summary.done > 0">,
        общий объём: {{ Math.round(summary.volume) }} кг</span>.
        Чтобы начать новую, выберите шаблон сверху.
      </div>

      <!-- Таймер отдыха -->
      <div class="workout-progress">
        <div><strong>{{ workout.name }}</strong><span>{{ doneSetsCount }} / {{ workout.sets.length }} подходов выполнено</span></div>
        <progress :value="doneSetsCount" :max="workout.sets.length || 1" aria-label="Выполненные подходы" />
      </div>
      <nav class="exercise-tabs" aria-label="Упражнения тренировки">
        <button v-for="(exercise, index) in exerciseBlocks" :key="exercise.exercise_id"
          type="button" :class="{ active: currentExerciseIndex === index }"
          :aria-pressed="currentExerciseIndex === index" @click="currentExerciseIndex = index">
          <span>{{ index + 1 }}</span> {{ exercise.name }}
          <small>{{ exercise.sets.filter(set => set.status === 'done').length }}/{{ exercise.sets.length }}</small>
        </button>
      </nav>
      <RestTimer v-if="!workoutFinished" ref="restTimer" />

      <!-- Заголовок упражнения -->
      <div v-if="currentExercise" class="exercise-header">
        <p class="muscle-groups">
          {{ workout.name }} • {{ formatDateTime(workout.date) }} •
          упражнение {{ currentExerciseIndex + 1 }} из {{ exerciseBlocks.length }}
        </p>
        <h2>{{ currentExercise.name }}</h2>
        <p v-if="currentGroups" class="muscle-groups">Целевые группы: {{ currentGroups }}</p>
      </div>

      <!-- Список подходов -->
      <div v-if="currentExercise" class="sets-list">
        <div v-for="(set, index) in currentExercise.sets" :key="set.id" class="set-row" :class="{ 'set-complete': set.status === 'done' }">
          <div class="set-inputs">
            <strong>Подход {{ index + 1 }}</strong>
            <span class="divider">|</span>
            <label>
              Вес:
              <input
                type="number"
                v-model.number="set.weight"
                min="0"
                max="1000"
                step="1.25"
                :disabled="workoutFinished"
                @change="saveField(set, 'weight')"
              />
              кг
            </label>
            <span class="divider">|</span>
            <label>
              Повт:
              <input
                type="number"
                v-model.number="set.reps"
                min="1"
                max="1000"
                step="1"
                :disabled="workoutFinished"
                @change="saveField(set, 'reps')"
              />
            </label>
          </div>

          <div class="set-actions">
            <button
              type="button"
              :class="['status-btn done', { active: set.status === 'done' }]"
              :aria-pressed="set.status === 'done'"
              :disabled="set.pending || workoutFinished"
              @click="setStatus(set, 'done')"
            >
              <span v-if="set.status === 'done'">[✓] </span>Выполнено
            </button>

            <button
              type="button"
              :class="['status-btn skipped', { active: set.status === 'skipped' }]"
              :aria-pressed="set.status === 'skipped'"
              :disabled="set.pending || workoutFinished"
              @click="setStatus(set, 'skipped')"
            >
              <span v-if="set.status === 'skipped'">[×] </span>Пропущено
            </button>

            <button
              type="button"
              class="delete-btn"
              title="Удалить подход"
              :aria-label="`Удалить подход ${index + 1}`"
              :disabled="set.pending || workoutFinished"
              @click="removeSet(set)"
            >
              ×
            </button>
          </div>
        </div>
      </div>
      <div v-if="exerciseBlocks.length > 1" class="exercise-navigation">
        <button type="button" class="btn-secondary" :disabled="currentExerciseIndex === 0" @click="currentExerciseIndex--">← Назад</button>
        <span>{{ currentExerciseIndex + 1 }} из {{ exerciseBlocks.length }}</span>
        <button type="button" class="btn-secondary" :disabled="currentExerciseIndex === exerciseBlocks.length - 1" @click="currentExerciseIndex++">Далее →</button>
      </div>

      <p class="hint-text">
        Вес и повторения сохраняются автоматически при выходе из поля. После выполненного подхода запускается отдых.
      </p>

      <!-- Нижние кнопки управления -->
      <div class="bottom-actions">
        <button type="button" class="btn-secondary" :disabled="workoutFinished || !currentExercise" @click="addSet">
          + Добавить подход
        </button>
        <button
          type="button"
          class="btn-save"
          :disabled="busy || workoutFinished"
          @click="finishWorkout"
        >
          Завершить тренировку
        </button>
      </div>

      <details class="secondary-actions">
        <summary>Другие действия с тренировкой</summary>
        <div class="bottom-actions">
        <button
          type="button"
          class="btn-secondary"
          :disabled="busy || workoutFinished"
          @click="skipWorkout"
        >
          Пропустить тренировку
        </button>
        <button type="button" class="btn-danger" :disabled="busy" @click="cancelWorkout">
          {{ workoutFinished ? 'Удалить тренировку' : 'Отменить тренировку' }}
        </button>
        </div>
      </details>
    </div>

    <!-- История завершённых и пропущенных тренировок -->
    <section v-if="!focusMode" class="history-section">
      <div class="section-heading">
        <h2 class="section-title">История тренировок</h2>
        <label class="history-filter">Показать
          <select v-model="historyFilter">
            <option value="all">Все тренировки</option>
            <option value="done">Завершённые</option>
            <option value="skipped">Пропущенные</option>
          </select>
        </label>
      </div>

      <div v-if="historyLoading" class="loading-indicator">
        <span class="spinner">⟳</span>
        <span>Загрузка истории...</span>
      </div>

      <div v-else-if="filteredHistory.length === 0" class="empty-state">
        {{ history.length ? 'Нет тренировок с выбранным статусом.' : 'Здесь появятся ваши завершённые тренировки.' }}
      </div>

      <div v-else class="history-list">
        <div
          v-for="item in filteredHistory"
          :key="item.id"
          class="history-item"
        >
          <button type="button" class="history-info" @click="openWorkout(item.id)">
            <div class="history-name">{{ item.name }}</div>
            <div class="history-meta">
              <span>{{ formatDateTime(item.date) }}</span>
              <span class="status-badge" :class="`status-${item.status}`">
                {{ statusLabel[item.status] }}
              </span>
              <span class="history-sets">
                выполнено {{ item.sets_done }} из {{ item.sets_total }} подходов
              </span>
            </div>
          </button>
          <button
            type="button"
            class="btn-delete-history"
            :aria-label="`Удалить тренировку «${item.name}» от ${formatDateTime(item.date)}`"
            @click.stop="deleteHistoryWorkout(item.id)"
          >
            Удалить
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import PageHeading from '@/components/PageHeading.vue'
import RestTimer from '@/components/RestTimer.vue'
import { useRoute, useRouter } from 'vue-router'
import { getPlans } from '@/api/plans'
import { getExercises } from '@/api/exercises'
import {
  getWorkouts,
  getWorkout,
  createWorkout,
  updateWorkout,
  deleteWorkout,
  addSet as addSetRequest,
  updateSet as updateSetRequest,
  deleteSet as deleteSetRequest,
} from '@/api/workouts'
import { useToast } from '@/stores/toast'
import { formatDateTime } from '@/utils/date'

const route = useRoute()
const router = useRouter()
const { showError, showSuccess } = useToast()

const plans = ref([])                  // шаблоны для запуска тренировки
const selectedPlanId = ref(null)
const workout = ref(null)              // открытая тренировка (WorkoutOut)
const unfinished = ref([])             // список незавершённых тренировок
const history = ref([])                // завершённые и пропущенные тренировки
const exerciseGroups = ref({})         // id упражнения → группы мышц
const loading = ref(false)
const historyLoading = ref(false)
const starting = ref(false)
const busy = ref(false)
const focusMode = ref(false)
const currentExerciseIndex = ref(0)
const restTimer = ref(null)
const historyFilter = ref('all')
const filteredHistory = computed(() => history.value
  .filter(item => historyFilter.value === 'all' || item.status === historyFilter.value)
  .slice().sort((a, b) => new Date(b.date) - new Date(a.date)))

const statusLabel = { planned: 'Ожидает', done: 'Выполнено', skipped: 'Пропущено' }

// --- Подходы, сгруппированные по упражнениям ---
// Сервер отдаёт плоский список подходов, а на экране упражнения идут по одному
const exerciseBlocks = computed(() => {
  if (!workout.value) return []
  const blocks = []
  const byExercise = new Map()
  for (const set of workout.value.sets) {
    let block = byExercise.get(set.exercise_id)
    if (!block) {
      block = { exercise_id: set.exercise_id, name: set.exercise_name, sets: [] }
      byExercise.set(set.exercise_id, block)
      blocks.push(block)
    }
    block.sets.push(set)
  }
  return blocks
})

const currentExercise = computed(() => exerciseBlocks.value[currentExerciseIndex.value] || null)

const currentGroups = computed(() => {
  if (!currentExercise.value) return ''
  const groups = exerciseGroups.value[currentExercise.value.exercise_id] || []
  return groups.map((g) => g.name).join(', ')
})

// --- Загрузка и запуск тренировок ---

const refreshUnfinished = async () => {
  unfinished.value = await getWorkouts({ status: 'planned' })
}

const loadHistory = async () => {
  historyLoading.value = true
  try {
    const all = await getWorkouts({})
    history.value = all.filter((w) => w.status !== 'planned')
  } catch (e) {
    showError(e.message)
  } finally {
    historyLoading.value = false
  }
}

const deleteHistoryWorkout = async (id) => {
  if (!confirm('Удалить эту тренировку из истории? Данные нельзя будет вернуть.')) return
  try {
    await deleteWorkout(id)
    history.value = history.value.filter((w) => w.id !== id)
    if (workout.value?.id === id) workout.value = null
    showSuccess('Тренировка удалена из истории')
  } catch (e) {
    showError(e.message)
  }
}

const openWorkout = async (id) => {
  try {
    workout.value = await getWorkout(id)
    restTimer.value?.stop()
    currentExerciseIndex.value = 0
  } catch (e) {
    showError(e.message)
  }
}

const startWorkout = async (planId) => {
  starting.value = true
  try {
    workout.value = await createWorkout(planId)
    restTimer.value?.stop()
    currentExerciseIndex.value = 0
    await refreshUnfinished()
  } catch (e) {
    showError(e.message)
  } finally {
    starting.value = false
  }
}

const startSelected = () => {
  if (!selectedPlanId.value) return
  const hasActive = workout.value && workout.value.status === 'planned'
  if (hasActive && !confirm('Текущая тренировка останется незавершённой. Начать новую?')) return
  startWorkout(selectedPlanId.value)
}

// --- Действия над подходами ---

const workoutFinished = computed(
  () => workout.value !== null && workout.value.status !== 'planned'
)

const doneSetsCount = computed(
  () => workout.value?.sets.filter((s) => s.status === 'done').length ?? 0
)
const plannedSetsCount = computed(
  () => workout.value?.sets.filter((s) => s.status === 'planned').length ?? 0
)

// Итог тренировки: сколько подходов выполнено и общий объём (вес × повторения)
const summary = computed(() => {
  if (!workout.value) return null
  const sets = workout.value.sets
  const done = sets.filter((s) => s.status === 'done')
  return {
    done: done.length,
    total: sets.length,
    volume: done.reduce((sum, s) => sum + (s.weight ?? 0) * (s.reps ?? 0), 0),
  }
})

// Вес: от 0 до 1000 с шагом 1.25, пустое поле означает «не указан»
const normalizeWeight = (value) => {
  if (value === '' || value === null || Number.isNaN(Number(value))) return null
  const limited = Math.min(Math.max(Number(value), 0), 1000)
  return Math.round(limited / 1.25) * 1.25
}

// Повторения: целое от 1 до 1000
const normalizeReps = (value) => {
  if (value === '' || value === null || Number.isNaN(Number(value))) return null
  return Math.min(Math.max(Math.round(Number(value)), 1), 1000)
}

// Сервер сам завершает тренировку, когда подходов «Ожидает» не осталось,
// и сообщает об этом в ответе вместе с новыми достижениями
const handleServerResult = (result) => {
  if (result.workout_status !== workout.value.status) {
    workout.value.status = result.workout_status
    showSuccess(
      result.workout_status === 'done'
        ? 'Тренировка завершена'
        : 'Тренировка завершена: все подходы пропущены'
    )
    refreshUnfinished().catch(() => {})
    loadHistory()
  }
  for (const item of result.new_achievements ?? []) {
    showSuccess(`Новое достижение: ${item.title}`)
  }
}

// Вес и повторения сохраняем, когда пользователь вышел из поля
const saveField = async (set, field) => {
  if (workoutFinished.value) return
  const value = field === 'weight' ? normalizeWeight(set.weight) : normalizeReps(set.reps)
  set[field] = value
  try {
    const result = await updateSetRequest(workout.value.id, set.id, { [field]: value })
    handleServerResult(result)
  } catch (e) {
    showError(e.message)
  }
}

const setStatus = async (set, status) => {
  if (set.pending || workoutFinished.value) return
  // Повторное нажатие на ту же кнопку возвращает подход в «Ожидает»
  const newStatus = set.status === status ? 'planned' : status

  if (newStatus === 'done' && (set.weight == null || set.reps == null)) {
    showError('Укажите вес и повторения, чтобы отметить подход выполненным')
    return
  }

  set.pending = true
  try {
    const result = await updateSetRequest(workout.value.id, set.id, { status: newStatus })
    set.status = result.status
    if (set.status === 'done') restTimer.value?.start()
    handleServerResult(result)
  } catch (e) {
    showError(e.message)
  } finally {
    set.pending = false
  }
}

const addSet = async () => {
  if (!currentExercise.value || workoutFinished.value) return
  const block = currentExercise.value
  const last = block.sets[block.sets.length - 1]
  try {
    // Новый подход копирует вес и повторения предыдущего
    const created = await addSetRequest(workout.value.id, {
      exercise_id: block.exercise_id,
      weight: last?.weight ?? null,
      reps: last?.reps ?? null,
    })
    workout.value.sets.push(created)
  } catch (e) {
    showError(e.message)
  }
}

// Подход удаляется из базы без возможности вернуть. Сервер ничего не отдаёт при удалении,
// поэтому тренировку загружаем заново: после удаления она могла завершиться
const removeSet = async (set) => {
  if (set.pending || workoutFinished.value) return
  set.pending = true
  try {
    await deleteSetRequest(workout.value.id, set.id)
    const previousStatus = workout.value.status
    workout.value = await getWorkout(workout.value.id)
    if (currentExerciseIndex.value >= exerciseBlocks.value.length) {
      currentExerciseIndex.value = Math.max(0, exerciseBlocks.value.length - 1)
    }
    if (workout.value.status !== previousStatus) {
      showSuccess('Тренировка завершена')
      refreshUnfinished().catch(() => {})
      loadHistory()
    }
  } catch (e) {
    showError(e.message)
    set.pending = false
  }
}

// --- Завершение и отмена тренировки ---

const changeWorkoutStatus = async (status, message) => {
  busy.value = true
  try {
    // Сервер вернёт тренировку с обновлёнными статусами подходов и новыми достижениями
    const result = await updateWorkout(workout.value.id, { status })
    workout.value = result
    restTimer.value?.stop()
    showSuccess(message)
    for (const item of result.new_achievements ?? []) {
      showSuccess(`Новое достижение: ${item.title}`)
    }
    refreshUnfinished().catch(() => {})
    loadHistory().catch(() => {})
  } catch (e) {
    showError(e.message)
  } finally {
    busy.value = false
  }
}

const finishWorkout = async () => {
  if (busy.value || workoutFinished.value) return
  if (doneSetsCount.value === 0) {
    showError('Отметьте хотя бы один подход выполненным или пропустите тренировку целиком')
    return
  }
  if (
    plannedSetsCount.value > 0 &&
    !confirm(
      `Подходов без отметки: ${plannedSetsCount.value}. Они будут отмечены пропущенными. Завершить тренировку?`
    )
  ) {
    return
  }
  await changeWorkoutStatus('done', 'Тренировка завершена')
}

const skipWorkout = async () => {
  if (busy.value || workoutFinished.value) return
  if (!confirm('Пропустить всю тренировку? Все подходы будут отмечены пропущенными.')) return
  await changeWorkoutStatus('skipped', 'Тренировка пропущена')
}

const cancelWorkout = async () => {
  if (busy.value) return
  const text = workoutFinished.value
    ? 'Удалить эту тренировку из дневника? Данные нельзя будет вернуть.'
    : 'Отменить тренировку? Все введённые данные будут удалены.'
  if (!confirm(text)) return

  busy.value = true
  try {
    await deleteWorkout(workout.value.id)
    workout.value = null
    currentExerciseIndex.value = 0
    restTimer.value?.stop()
    showSuccess('Тренировка удалена')
    await refreshUnfinished().catch(() => {})
    await loadHistory().catch(() => {})
    // Если есть другая незавершённая тренировка, открываем её
    if (unfinished.value.length > 0) await openWorkout(unfinished.value[0].id)
  } catch (e) {
    showError(e.message)
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  loading.value = true
  try {
    const [plansData, unfinishedData, exercisesData] = await Promise.all([
      getPlans(),
      getWorkouts({ status: 'planned' }),
      getExercises(),
    ])
    plans.value = plansData
    unfinished.value = unfinishedData
    exerciseGroups.value = Object.fromEntries(
      exercisesData.map((ex) => [ex.id, ex.muscle_groups])
    )

    const planFromQuery = Number(route.query.plan)
    if (planFromQuery) {
      // Пришли со страницы программ: создаём тренировку и убираем параметр из адреса,
      // чтобы после обновления страницы не создалась вторая
      selectedPlanId.value = planFromQuery
      router.replace('/diary')
      await startWorkout(planFromQuery)
    } else if (unfinishedData.length > 0) {
      await openWorkout(unfinishedData[0].id)
    }

    if (!selectedPlanId.value && plansData.length > 0) {
      selectedPlanId.value = plansData[0].id
    }

    await loadHistory().catch(() => {})
  } catch (e) {
    showError(e.message)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
@layer legacy {
.diary-page {
  width: 100%;
  max-width: 960px;
  margin: 20px auto;
  padding: 0 16px;
  color: #0f172a;
}

.top-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border: 1px solid #94a3b8;
  background-color: #f8fafc;
  color: #0f172a;
  margin-bottom: 20px;
}

.template-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #0f172a;
}

.template-selector select {
  padding: 6px 12px;
  border: 1px solid #64748b;
  border-radius: 4px;
  background-color: #ffffff;
  color: #0f172a;
  font-weight: 600;
}

.focus-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid #94a3b8;
  background-color: #ffffff;
  color: #0f172a;
  cursor: pointer;
  font-size: 0.9rem;
}

.workout-card {
  width: 100%;
  border: 1px solid #475569;
  padding: 24px;
  background-color: #ffffff;
  color: #0f172a;
}

.rest-timer {
  text-align: center;
  color: #b91c1c;
  font-size: 1.25rem;
  font-weight: 700;
  margin-bottom: 12px;
}

.exercise-header {
  text-align: center;
  margin-bottom: 20px;
}

.exercise-header h2 {
  margin: 0 0 4px;
  font-size: 1.3rem;
  color: #0f172a;
}

.muscle-groups {
  margin: 0;
  color: #2563eb;
  font-size: 0.9rem;
}

.sets-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.set-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  border: 1px solid #64748b;
  background-color: #ffffff;
  color: #0f172a;
  gap: 10px;
}

.set-inputs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  color: #0f172a;
}

.set-inputs input {
  width: 64px;
  padding: 4px;
  text-align: center;
  font-weight: 700;
  background-color: #ffffff;
  color: #0f172a;
  border: 1px solid #94a3b8;
}

.divider {
  color: #94a3b8;
}

.set-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-btn {
  padding: 6px 12px;
  border: 1px solid #cbd5e1;
  background-color: #f1f5f9;
  color: #475569;
  cursor: pointer;
  font-weight: 600;
}

.status-btn.done.active {
  background-color: #dcfce7;
  border-color: #16a34a;
  color: #15803d;
}

.status-btn.skipped.active {
  background-color: #fee2e2;
  border-color: #dc2626;
  color: #b91c1c;
}

.delete-btn {
  background: none;
  border: none;
  color: #b91c1c;
  font-weight: 700;
  cursor: pointer;
  padding: 4px 8px;
}

.hint-text {
  font-size: 0.8rem;
  font-style: italic;
  color: #64748b;
  margin: 10px 0 18px;
}

.bottom-actions {
  display: flex;
  gap: 16px;
}

.btn-primary {
  background-color: #2563eb;
  color: #ffffff;
  border: none;
  padding: 8px 16px;
  border-radius: 4px;
  font-weight: 600;
  cursor: pointer;
}

.btn-secondary {
  flex: 1;
  padding: 10px;
  background-color: #f8fafc;
  color: #0f172a;
  border: 1px solid #475569;
  font-weight: 700;
  cursor: pointer;
}

.btn-save {
  flex: 2;
  padding: 10px;
  background-color: #dbeafe;
  border: 1px solid #2563eb;
  color: #1e3a8a;
  font-weight: 700;
  cursor: pointer;
}

.undo-banner {
  margin-top: 16px;
  padding: 10px 16px;
  background-color: #fee2e2;
  border: 1px solid #b91c1c;
  color: #7f1d1d;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  font-weight: 700;
}

.undo-btn {
  background: none;
  border: none;
  color: #1d4ed8;
  font-weight: 700;
  cursor: pointer;
}

.finished-banner {
  margin: 0 0 12px;
  padding: 10px 14px;
  border: 1px solid #86efac;
  border-radius: 6px;
  background: #f0fdf4;
  color: #15803d;
  font-weight: 600;
}

.status-btn:disabled,
.delete-btn:disabled,
.btn-secondary:disabled,
.set-inputs input:disabled {
  opacity: 0.6;
  cursor: default;
}

.secondary-actions {
  margin-top: 10px;
}

.btn-danger {
  padding: 10px 16px;
  border: 1px solid #fca5a5;
  border-radius: 6px;
  background: #fee2e2;
  color: #b91c1c;
  font-weight: 600;
  cursor: pointer;
}

.btn-danger:disabled,
.btn-save:disabled {
  opacity: 0.6;
  cursor: default;
}

/* История тренировок */
.history-section {
  margin-top: 32px;
}

.section-title {
  margin: 0 0 12px;
  font-size: 1.15rem;
  font-weight: 700;
  color: #0f172a;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.history-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border: 1px solid #64748b;
  background-color: #ffffff;
  gap: 12px;
}

.history-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  cursor: pointer;
  flex: 1;
}

.history-info:hover {
  background-color: #f8fafc;
}

.history-name {
  font-weight: 700;
  color: #0f172a;
}

.history-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 0.85rem;
  color: #475569;
}

.status-badge {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
  text-transform: uppercase;
}

.status-badge.done {
  background-color: #dcfce7;
  color: #15803d;
  border: 1px solid #16a34a;
}

.status-badge.skipped {
  background-color: #fee2e2;
  color: #b91c1c;
  border: 1px solid #dc2626;
}

.history-sets {
  font-size: 0.85rem;
  color: #64748b;
}

.btn-delete-history {
  padding: 6px 12px;
  border: 1px solid #fca5a5;
  border-radius: 4px;
  background: #fee2e2;
  color: #b91c1c;
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
  white-space: nowrap;
}

.btn-delete-history:hover {
  background: #fecaca;
}

}
</style>
