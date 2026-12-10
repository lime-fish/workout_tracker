<template>
  <div class="programs-page">
    <PageHeading title="Ваши программы" description="Соберите тренировку под свои цели и запускайте её в один клик." />
    <div class="columns-grid">
      <!-- 1. ЛЕВАЯ КОЛОНКА: Список шаблонов -->
      <section class="column-box">
        <h2 class="column-title">Шаблоны тренировок</h2>

        <button type="button" class="btn-create" @click="createNewTemplate">
          + Создать новый шаблон
        </button>

        <p v-if="loading" class="empty-hint">Загрузка...</p>

        <div class="templates-list">
          <!-- Новый шаблон, который ещё не сохранён -->
          <div v-if="isNew" class="template-item active">
            <div class="tpl-name">
              <span class="radio-dot">●</span>
              <strong>{{ draft.name || 'Без названия' }}</strong>
            </div>
            <div class="tpl-meta">Не сохранён</div>
          </div>

          <button
            v-for="plan in plans"
            type="button"
            :key="plan.id"
            :class="['template-item', { active: plan.id === selectedId }]"
            :aria-pressed="plan.id === selectedId"
            @click="selectTemplate(plan.id)"
          >
            <div class="tpl-name">
              <span class="radio-dot">{{ plan.id === selectedId ? '●' : '○' }}</span>
              <strong>{{ plan.name }}</strong>
            </div>
            <div class="tpl-meta">
              {{ plan.exercises.length }} упр. • План: {{ plan.total_duration_min }} мин
            </div>
          </button>
        </div>

        <button
          type="button"
          class="btn-launch"
          :disabled="!draft || isNew || isDirty"
          @click="launchWorkout"
        >
          <span class="launch-main">▶ Запустить тренировку</span>
          <span class="launch-sub">по выбранному шаблону</span>
        </button>
        <p v-if="isNew || isDirty" class="dirty-hint">
          Сначала сохраните шаблон, чтобы запустить по нему тренировку.
        </p>
      </section>

      <!-- 2. ЦЕНТРАЛЬНАЯ КОЛОНКА: Редактор шаблона -->
      <section class="column-box" v-if="draft">
        <h2 class="column-title">Редактор шаблона: {{ shortTitle }}</h2>

        <div class="field-group">
          <label for="tpl-name-input">Название шаблона:</label>
          <input
            id="tpl-name-input"
            type="text"
            v-model="draft.name"
            class="name-input"
            maxlength="100"
            placeholder="Например: Силовая А (Грудь, Трицепс)"
          />
        </div>

        <div class="plan-exercises">
          <div v-for="(ex, idx) in draft.exercises" :key="ex.uid" class="plan-card">
            <div class="plan-card-header">
              <strong>{{ idx + 1 }}. {{ ex.name }}</strong>
              <button
                type="button"
                class="remove-ex-btn"
                title="Убрать из плана"
                @click="removeExerciseFromPlan(idx)"
              >
                ×
              </button>
            </div>

            <div class="plan-muscles">Группы: {{ groupNames(ex.muscle_groups) }}</div>

            <div class="plan-params">
              <label>
                Подходы:
                <input type="number" v-model.number="ex.target_sets" min="1" max="20" />
              </label>
              <span>|</span>
              <label>
                Повт:
                <input type="number" v-model.number="ex.target_reps" min="1" max="100" />
              </label>
            </div>
          </div>

          <p v-if="draft.exercises.length === 0" class="empty-hint">
            В шаблоне пока нет упражнений. Выберите их в блоке «Добавить упражнения».
          </p>
        </div>

        <p class="plan-total">Время по плану: {{ draftDuration }} мин</p>
        <p v-if="isDirty" class="dirty-hint">Есть несохранённые изменения</p>

        <div class="editor-actions">
          <button type="button" class="btn-save" :disabled="saving" @click="saveTemplate">
            {{ saving ? 'Сохраняем...' : 'Сохранить' }}
          </button>
          <button type="button" class="btn-delete" :disabled="saving" @click="deleteTemplate">
            Удалить
          </button>
        </div>
      </section>

      <section class="column-box" v-else-if="!loading">
        <p class="empty-hint">
          Выберите шаблон слева или создайте новый.
        </p>
      </section>

            <!-- 3. ПРАВАЯ КОЛОНКА: Выбор упражнений -->
      <section class="column-box favorites-box">
        <h2 class="column-title fav-title">Добавить упражнения</h2>

        <div class="source-tabs">
          <button
            type="button"
            :class="['source-tab', { active: sourceTab === 'favorites' }]"
            @click="switchSource('favorites')"
          >
            ★ Избранное
          </button>
          <button
            type="button"
            :class="['source-tab', { active: sourceTab === 'all' }]"
            @click="switchSource('all')"
          >
            Все упражнения
          </button>
        </div>

        <input
          v-if="sourceTab === 'all'"
          v-model="exerciseSearch"
          type="text"
          class="picker-search"
          placeholder="Поиск: жим..."
          aria-label="Поиск упражнений"
        />

        <div class="favorites-list">
          <div v-for="ex in pickerList" :key="ex.id" class="fav-card">
            <div class="fav-info">
              <div class="fav-name">{{ ex.is_favorite ? '★ ' : '' }}{{ ex.name }}</div>
              <div class="fav-muscles">{{ groupNames(ex.muscle_groups) }}</div>
            </div>
            <button
              type="button"
              class="btn-add-plan"
              :disabled="!draft"
              @click="addExerciseToPlan(ex)"
            >
              + В план
            </button>
          </div>

          <p v-if="pickerLoading" class="empty-hint">Загрузка...</p>
          <p
            v-else-if="sourceTab === 'favorites' && favoriteExercises.length === 0"
            class="empty-hint"
          >
            Избранного пока нет. Отметьте упражнения звёздочкой в справочнике или откройте вкладку «Все упражнения».
          </p>
          <p v-else-if="sourceTab === 'all' && allExercises.length === 0" class="empty-hint">
            Ничего не найдено.
          </p>
        </div>

        <button type="button" class="btn-directory" @click="router.push('/directory')">
          Открыть весь справочник...
        </button>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter, onBeforeRouteLeave } from 'vue-router'
import PageHeading from '@/components/PageHeading.vue'
import { getPlans, createPlan, updatePlan, deletePlan } from '@/api/plans'
import { getFavorites, getExercises } from '@/api/exercises'
import { useToast } from '@/stores/toast'

const router = useRouter()
const plans = ref([])                // сохранённые шаблоны с сервера
const favoriteExercises = ref([])
const sourceTab = ref('favorites')   // 'favorites' или 'all'
const allExercises = ref([])
const exerciseSearch = ref('')
const pickerLoading = ref(false)
let pickerTimeout = null
let pickerRequestId = 0              // защита от устаревших ответов
const selectedId = ref(null)         // id выбранного сохранённого шаблона (null: новый или ничего)
const draft = ref(null)              // рабочая копия, которую правит пользователь
const savedSnapshot = ref('')        // как выглядел шаблон при последнем сохранении
const loading = ref(false)
const saving = ref(false)
const error = ref('')
const notice = ref('')

let uidCounter = 0
const nextUid = () => ++uidCounter   // ключи для v-for в редакторе
let noticeTimeout = null

const { showError, showSuccess } = useToast()

// Любое сообщение, записанное в error или notice, показываем всплывающим окном
// и сразу очищаем поле, чтобы такое же сообщение можно было показать повторно
watch(error, (text) => {
  if (text) {
    showError(text)
    error.value = ''
  }
})
watch(notice, (text) => {
  if (text) {
    showSuccess(text)
    notice.value = ''
  }
})

// --- Преобразование данных сервера и формы ---

const planToDraft = (plan) => ({
  id: plan.id,
  name: plan.name,
  description: plan.description,
  exercises: plan.exercises.map((pe) => ({
    uid: nextUid(),
    exercise_id: pe.exercise_id,
    name: pe.exercise_name,
    muscle_groups: pe.muscle_groups,
    duration_min: pe.duration_min,
    target_sets: pe.target_sets,
    target_reps: pe.target_reps,
  })),
})

// Только то, что принимает бэкенд
const draftToPayload = (d) => ({
  name: d.name.trim(),
  description: d.description ?? '',
  exercises: d.exercises.map((ex) => ({
    exercise_id: ex.exercise_id,
    target_sets: ex.target_sets,
    target_reps: ex.target_reps,
  })),
})

const groupNames = (groups) => groups.map((g) => g.name).join(', ')

// --- Вычисляемые значения ---

const isNew = computed(() => draft.value !== null && draft.value.id === null)

const isDirty = computed(
  () =>
    draft.value !== null &&
    !isNew.value &&
    JSON.stringify(draftToPayload(draft.value)) !== savedSnapshot.value
)

const shortTitle = computed(() => {
  if (!draft.value?.name) return 'Новый'
  return draft.value.name.split('(')[0].trim()
})

// Что показывать в правой колонке: избранное или весь справочник
const pickerList = computed(() =>
  sourceTab.value === 'favorites' ? favoriteExercises.value : allExercises.value
)

// Так же считает бэкенд: длительность упражнения × число подходов
const draftDuration = computed(() => {
  if (!draft.value) return 0
  return draft.value.exercises.reduce(
    (sum, ex) => sum + ex.duration_min * (Number(ex.target_sets) || 0),
    0
  )
})

// --- Служебные функции ---

const showNotice = (text) => {
  notice.value = text
  clearTimeout(noticeTimeout)
  noticeTimeout = setTimeout(() => (notice.value = ''), 3000)
}

const loadDraft = (plan) => {
  draft.value = planToDraft(plan)
  selectedId.value = plan.id
  savedSnapshot.value = JSON.stringify(draftToPayload(draft.value))
}

const canLeaveDraft = () => {
  const hasChanges = isDirty.value || (isNew.value && (draft.value.exercises.length > 0 || draft.value.name !== 'Новый шаблон'))
  return !hasChanges || confirm('Несохранённые изменения будут потеряны. Продолжить?')
}

onBeforeRouteLeave(() => canLeaveDraft())

const validate = () => {
  if (!draft.value.name.trim()) return 'Введите название шаблона'
  for (const ex of draft.value.exercises) {
    const setsOk = Number.isInteger(ex.target_sets) && ex.target_sets >= 1 && ex.target_sets <= 20
    const repsOk = Number.isInteger(ex.target_reps) && ex.target_reps >= 1 && ex.target_reps <= 100
    if (!setsOk || !repsOk) {
      return `Проверьте «${ex.name}»: подходов от 1 до 20, повторений от 1 до 100`
    }
  }
  return ''
}

// --- Загрузка ---

onMounted(async () => {
  loading.value = true
  try {
    const [plansData, favoritesData] = await Promise.all([getPlans(), getFavorites()])
    plans.value = plansData
    favoriteExercises.value = favoritesData
    if (plans.value.length > 0) loadDraft(plans.value[0])
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  clearTimeout(noticeTimeout)
  clearTimeout(pickerTimeout)
})

// --- Действия ---

const loadAllExercises = async () => {
  const requestId = ++pickerRequestId
  pickerLoading.value = true
  try {
    const data = await getExercises({ search: exerciseSearch.value.trim() })
    if (requestId !== pickerRequestId) return
    allExercises.value = data
  } catch (e) {
    if (requestId !== pickerRequestId) return
    error.value = e.message
  } finally {
    if (requestId === pickerRequestId) pickerLoading.value = false
  }
}

const switchSource = (tab) => {
  sourceTab.value = tab
  // Справочник загружаем при первом открытии вкладки
  if (tab === 'all' && allExercises.value.length === 0) loadAllExercises()
}

// Поиск отправляем с задержкой 300 мс, чтобы не делать запрос на каждую букву
watch(exerciseSearch, () => {
  clearTimeout(pickerTimeout)
  pickerTimeout = setTimeout(loadAllExercises, 300)
})

const selectTemplate = (id) => {
  if (id === selectedId.value) return
  if (!canLeaveDraft()) return
  error.value = ''
  loadDraft(plans.value.find((p) => p.id === id))
}

const createNewTemplate = () => {
  if (!canLeaveDraft()) return
  error.value = ''
  selectedId.value = null
  savedSnapshot.value = ''
  draft.value = { id: null, name: 'Новый шаблон', description: '', exercises: [] }
}

const addExerciseToPlan = (fav) => {
  if (!draft.value) return
  draft.value.exercises.push({
    uid: nextUid(),
    exercise_id: fav.id,
    name: fav.name,
    muscle_groups: fav.muscle_groups,
    duration_min: fav.duration_min,
    target_sets: 3,
    target_reps: 10,
  })
}

const removeExerciseFromPlan = (index) => {
  draft.value.exercises.splice(index, 1)
}

const saveTemplate = async () => {
  error.value = ''
  const problem = validate()
  if (problem) {
    error.value = problem
    return
  }

  saving.value = true
  try {
    const payload = draftToPayload(draft.value)
    const saved = isNew.value
      ? await createPlan(payload)
      : await updatePlan(draft.value.id, payload)

    const idx = plans.value.findIndex((p) => p.id === saved.id)
    if (idx === -1) {
      plans.value.unshift(saved)
    } else {
      plans.value[idx] = saved
    }
    loadDraft(saved)
    showNotice('Шаблон сохранён')
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

const deleteTemplate = async () => {
  error.value = ''

  // Несохранённый шаблон просто отбрасываем
  if (isNew.value) {
    if (!canLeaveDraft()) return
    draft.value = null
    if (plans.value.length > 0) loadDraft(plans.value[0])
    return
  }

  if (!confirm(`Удалить шаблон «${draft.value.name}»? Уже проведённые тренировки останутся.`)) return

  saving.value = true
  try {
    await deletePlan(draft.value.id)
    plans.value = plans.value.filter((p) => p.id !== draft.value.id)
    if (plans.value.length > 0) {
      loadDraft(plans.value[0])
    } else {
      draft.value = null
      selectedId.value = null
    }
    showNotice('Шаблон удалён')
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

// Тренировку по плану создаёт страница дневника (этап 6), мы передаём ей id плана
const launchWorkout = () => {
  router.push({ path: '/diary', query: { plan: draft.value.id } })
}
</script>

<style scoped>
@layer legacy {
.programs-page {
  width: 100%;
  max-width: 1180px;
  margin: 20px auto;
  padding: 0 16px;
  color: #0f172a;
}

.columns-grid {
  display: grid;
  grid-template-columns: 1fr 1.35fr 1fr;
  gap: 18px;
  align-items: stretch;
}

@media (max-width: 920px) {
  .columns-grid {
    grid-template-columns: 1fr;
  }
}

.column-box {
  display: flex;
  flex-direction: column;
  border: 1px solid #475569;
  background-color: #ffffff;
  color: #0f172a;
  padding: 16px;
}

.favorites-box {
  border-color: #b45309;
  background-color: #fffbeb;
}

.column-title {
  margin: 0 0 14px;
  font-size: 1.1rem;
  font-weight: 700;
  color: #0f172a;
}

.fav-title {
  color: #92400e;
}

/* Левая колонка */
.btn-create {
  width: 100%;
  padding: 10px;
  margin-bottom: 14px;
  background-color: #eff6ff;
  border: 1px solid #2563eb;
  color: #1d4ed8;
  font-weight: 700;
  cursor: pointer;
}

.btn-create:hover {
  background-color: #dbeafe;
}

.templates-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1;
  margin-bottom: 20px;
}

.template-item {
  padding: 12px;
  border: 1px solid #94a3b8;
  background-color: #ffffff;
  cursor: pointer;
  transition: all 0.15s;
}

.template-item:hover {
  border-color: #2563eb;
}

.template-item.active {
  border: 2px solid #0284c7;
  background-color: #e0f2fe;
}

.tpl-name {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
  color: #0f172a;
}

.radio-dot {
  font-size: 0.85rem;
}

.tpl-meta {
  font-size: 0.82rem;
  color: #475569;
  padding-left: 18px;
}

.btn-launch {
  width: 100%;
  padding: 12px;
  background-color: #16a34a;
  border: 1px solid #15803d;
  color: #ffffff;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.btn-launch:hover {
  background-color: #15803d;
}

.launch-main {
  font-weight: 700;
  font-size: 0.95rem;
}

.launch-sub {
  font-size: 0.8rem;
  opacity: 0.95;
}

/* Центральная колонка */
.field-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
}

.field-group label {
  font-size: 0.85rem;
  color: #475569;
}

.name-input {
  padding: 8px 10px;
  border: 1px solid #94a3b8;
  background-color: #f8fafc;
  color: #0f172a;
  font-weight: 700;
  font-size: 0.95rem;
}

.plan-exercises {
  display: flex;
  flex-direction: column;
  gap: 12px;
  flex: 1;
  margin-bottom: 20px;
}

.plan-card {
  padding: 12px;
  border: 1px solid #475569;
  background-color: #ffffff;
}

.plan-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.remove-ex-btn {
  background: none;
  border: none;
  color: #b91c1c;
  font-weight: 700;
  cursor: pointer;
}

.plan-muscles {
  font-size: 0.85rem;
  color: #2563eb;
  margin-bottom: 8px;
}

.plan-params {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 0.85rem;
  color: #334155;
}

.plan-params input {
  width: 48px;
  padding: 2px 4px;
  border: 1px solid #cbd5e1;
  background-color: #f8fafc;
  color: #0f172a;
  font-weight: 600;
  text-align: center;
}

.empty-hint {
  text-align: center;
  color: #64748b;
  font-size: 0.9rem;
  padding: 24px 0;
}

.editor-actions {
  display: flex;
  gap: 12px;
}

.btn-save {
  flex: 1.5;
  padding: 10px;
  background-color: #dbeafe;
  border: 1px solid #2563eb;
  color: #1e3a8a;
  font-weight: 700;
  cursor: pointer;
}

.btn-delete {
  flex: 1;
  padding: 10px;
  background-color: #fee2e2;
  border: 1px solid #dc2626;
  color: #991b1b;
  font-weight: 700;
  cursor: pointer;
}

/* Правая колонка */
.favorites-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1;
  margin-bottom: 20px;
}

.fav-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 10px;
  border: 1px solid #d97706;
  background-color: #ffffff;
}

.fav-name {
  font-weight: 700;
  font-size: 0.9rem;
  color: #0f172a;
}

.fav-muscles {
  font-size: 0.8rem;
  color: #64748b;
}

.btn-add-plan {
  padding: 5px 10px;
  background-color: #fef3c7;
  border: 1px solid #d97706;
  color: #92400e;
  font-weight: 700;
  font-size: 0.8rem;
  white-space: nowrap;
  cursor: pointer;
}

.btn-add-plan:hover {
  background-color: #fde68a;
}

.btn-directory {
  width: 100%;
  padding: 10px;
  background-color: #ffffff;
  border: 1px solid #475569;
  color: #0f172a;
  font-weight: 700;
  cursor: pointer;
}

.btn-directory:hover {
  background-color: #f1f5f9;
}

.source-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.source-tab {
  flex: 1;
  padding: 8px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background: #f8fafc;
  color: #334155;
  font-weight: 500;
  cursor: pointer;
}

.source-tab.active {
  background: #2563eb;
  border-color: #2563eb;
  color: #ffffff;
}

.picker-search {
  width: 100%;
  margin-bottom: 12px;
  padding: 8px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.95rem;
}

/* Длинный список справочника прокручивается внутри колонки */
.favorites-list {
  max-height: 480px;
  overflow-y: auto;
}

}
</style>
