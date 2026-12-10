<template>
  <div class="analytics-page">
    <PageHeading title="Ваш прогресс" description="Следите за рабочими весами и объёмом нагрузки от тренировки к тренировке." />
    <div class="analytics-card">

      <!-- Панель фильтров -->
      <div class="filters-bar">
        <div class="filter-item">
          <label for="exercise-select">Упражнение:</label>
          <select
            id="exercise-select"
            v-model="selectedExerciseId"
            :disabled="isLoadingExercises || exercises.length === 0"
          >
            <option
              v-for="ex in exercises"
              :key="ex.id"
              :value="ex.id"
            >
              {{ ex.name }}
            </option>
          </select>
        </div>

        <div class="filter-item">
          <label for="period-select">Период:</label>
          <select id="period-select" v-model="selectedPeriod">
            <option value="1m">1 месяц</option>
            <option value="3m">3 месяца</option>
            <option value="6m">6 месяцев</option>
            <option value="all">Всё время</option>
          </select>
        </div>

        <div class="filter-item">
          <label for="metric-select">Метрика:</label>
          <select id="metric-select" v-model="selectedMetric">
            <option value="max_weight">Макс. вес</option>
            <option value="total_volume">Объём</option>
          </select>
        </div>
      </div>

      <div v-if="exercises.length === 0 && !isLoadingExercises" class="empty-state">
        {{ errorMessage || 'Пока нет выполненных подходов. Проведите тренировку в дневнике.' }}
      </div>

      <div v-if="isLoadingExercises" class="loading-indicator">
        <span class="spinner">⟳</span>
        <span>Загрузка упражнений...</span>
      </div>

      <div v-if="exercises.length > 0">
        <div v-if="isLoadingProgress" class="loading-indicator">
          <span class="spinner">⟳</span>
          <span>Загрузка прогресса...</span>
        </div>

        <div v-else-if="errorMessage" class="empty-state">
          {{ errorMessage }}
        </div>

        <div v-else-if="points.length === 0" class="empty-state">
          Нет данных за выбранный период.
        </div>

        <div v-else class="chart-wrapper">
          <svg
            class="progress-chart"
            :viewBox="`0 0 ${svgWidth} ${svgHeight}`"
            role="img"
            aria-label="График силового прогресса"
          >
            <!-- Горизонтальные линии сетки и подписи оси Y -->
            <g v-for="tick in yTicks" :key="tick">
              <line
                :x1="padding.left"
                :y1="getY(tick)"
                :x2="svgWidth - padding.right"
                :y2="getY(tick)"
                class="grid-line"
              />
              <text
                :x="padding.left - 12"
                :y="getY(tick) + 4"
                text-anchor="end"
                class="y-label"
              >
                {{ tick }} {{ yUnit }}
              </text>
            </g>

            <!-- Основная ось Y и ось X -->
            <line
              :x1="padding.left"
              :y1="padding.top"
              :x2="padding.left"
              :y2="svgHeight - padding.bottom"
              class="axis-line"
            />
            <line
              :x1="padding.left"
              :y1="svgHeight - padding.bottom"
              :x2="svgWidth - padding.right"
              :y2="svgHeight - padding.bottom"
              class="axis-line"
            />

            <!-- Линия графика -->
            <polyline
              v-if="points.length > 1"
              :points="polylinePoints"
              fill="none"
              class="trend-line"
            />

            <!-- Точки и подписи оси X -->
            <g
              v-for="(pt, idx) in points"
              :key="pt.index"
              class="point-group"
            >
              <circle
                :cx="getX(idx)"
                :cy="getY(pt.value)"
                r="5"
                class="data-point"
              >
                <title>
                  {{ pt.fullDate }} — макс. вес {{ pt.max_weight }} кг, объём {{ pt.total_volume }} кг·повт, подходов {{ pt.sets_count }}
                </title>
              </circle>

              <text
                v-if="shouldShowXLabel(idx)"
                :x="getX(idx)"
                :y="svgHeight - padding.bottom + 24"
                text-anchor="middle"
                class="x-label"
              >
                {{ pt.shortDate }}
              </text>
            </g>
          </svg>
        </div>

        <div v-if="summary && points.length && !isLoadingProgress && !errorMessage" class="summary">
          <span><strong>Первый:</strong> {{ summary.first.toFixed(1) }} {{ yUnit }}</span>
          <span><strong>Последний:</strong> {{ summary.last.toFixed(1) }} {{ yUnit }}</span>
          <span>
            <strong>Изменение:</strong>
            <span :class="['change-val', summary.change >= 0 ? 'change-up' : 'change-down']">
              {{ formatChange(summary.change) }}
            </span>
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue';
import PageHeading from '@/components/PageHeading.vue';
import { parseUtc } from '@/utils/date';
import { getTrackedExercises, getExerciseProgress } from '@/api/analytics';
import { useToast } from '@/stores/toast';

const { showError } = useToast();

// --- Данные ---
const exercises = ref([]);
const selectedExerciseId = ref(null);
const selectedPeriod = ref('1m');
const selectedMetric = ref('max_weight'); // 'max_weight' | 'total_volume'

const serverPoints = ref([]); // сырые точки от сервера
const points = ref([]);       // точки для отрисовки с учётом метрики
const summary = ref(null);    // { first, last, change }

const isLoadingExercises = ref(false);
const isLoadingProgress = ref(false);
const errorMessage = ref('');

// Защита от устаревших ответов: ответ более старого запроса не применяется
let requestCounter = 0;

const svgWidth = 860;
const svgHeight = 360;
const padding = {
  top: 20,
  right: 36,
  bottom: 48,
  left: 72
};

const MONTHS_BY_PERIOD = { '1m': 1, '3m': 3, '6m': 6 };

const yUnit = computed(() =>
  selectedMetric.value === 'max_weight' ? 'кг' : 'кг·повт'
);

// --- Загрузка списка упражнений ---
async function loadExercises() {
  const requestId = ++requestCounter;
  isLoadingExercises.value = true;
  errorMessage.value = '';
  try {
    const data = await getTrackedExercises();
    if (requestId !== requestCounter) return;
    exercises.value = data;
    if (data.length && selectedExerciseId.value === null) {
      selectedExerciseId.value = data[0].id;
    }
  } catch (e) {
    if (requestId !== requestCounter) return;
    errorMessage.value = e.message;
    showError(e.message);
  } finally {
    if (requestId === requestCounter) isLoadingExercises.value = false;
  }
}

// --- Загрузка прогресса по упражнению ---
async function loadProgress() {
  const id = selectedExerciseId.value;
  if (!id) return;

  const requestId = ++requestCounter;
  isLoadingProgress.value = true;
  errorMessage.value = '';

  try {
    const params = {};
    const months = MONTHS_BY_PERIOD[selectedPeriod.value];
    if (months) {
      const from = new Date();
      from.setMonth(from.getMonth() - months);
      params.date_from = from.toISOString();
    }

    const data = await getExerciseProgress(id, params);
    if (requestId !== requestCounter) return;
    serverPoints.value = data.points || [];
    renderPoints();
  } catch (e) {
    if (requestId !== requestCounter) return;
    errorMessage.value = e.message;
    showError(e.message);
    points.value = [];
    summary.value = null;
  } finally {
    if (requestId === requestCounter) isLoadingProgress.value = false;
  }
}

// Пересобрать точки для текущей метрики (без повторного запроса)
function renderPoints() {
  const pts = serverPoints.value.map((p, i) => {
    const d = parseUtc(p.date);
    return {
      index: i,
      date: d,
      value: selectedMetric.value === 'max_weight' ? p.max_weight : p.total_volume,
      max_weight: p.max_weight,
      total_volume: p.total_volume,
      total_reps: p.total_reps,
      sets_count: p.sets_count,
      fullDate: formatFullDate(d),
      shortDate: formatShortDate(d),
    };
  });
  points.value = pts;
  renderSummary();
}

function renderSummary() {
  const pts = serverPoints.value;
  if (!pts.length) {
    summary.value = null;
    return;
  }
  const first = pts[0];
  const last = pts[pts.length - 1];
  const firstVal = selectedMetric.value === 'max_weight' ? first.max_weight : first.total_volume;
  const lastVal = selectedMetric.value === 'max_weight' ? last.max_weight : last.total_volume;
  summary.value = {
    first: firstVal,
    last: lastVal,
    change: lastVal - firstVal,
  };
}

function formatShortDate(d) {
  return d.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit' });
}

function formatFullDate(d) {
  return d.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function formatChange(v) {
  const sign = v >= 0 ? '+' : '−';
  return `${sign}${Math.abs(v).toFixed(1)}`;
}

// --- SVG ---
const yRange = computed(() => {
  const vals = points.value.map((p) => p.value);
  if (!vals.length) return { min: 0, max: 10, step: 2 };
  const rawMin = Math.min(...vals);
  const rawMax = Math.max(...vals);
  const span = rawMax - rawMin;

  const step = span <= 5 ? 1 : span <= 25 ? 5 : span <= 100 ? 10 : 20;
  const min = Math.max(0, Math.floor((rawMin - step * 0.6) / step) * step);
  const max = Math.ceil((rawMax + step * 0.4) / step) * step;

  return { min, max: max > min ? max : min + step * 4, step };
});

const yTicks = computed(() => {
  const { min, max, step } = yRange.value;
  const ticks = [];
  for (let v = min; v <= max; v += step) ticks.push(v);
  return ticks;
});

const xLabelStep = computed(() =>
  points.value.length > 12 ? Math.ceil(points.value.length / 12) : 1
);

const shouldShowXLabel = (idx) =>
  idx % xLabelStep.value === 0 || idx === points.value.length - 1;

const getX = (index) => {
  const count = points.value.length;
  const plotWidth = svgWidth - padding.left - padding.right;
  if (count <= 1) return padding.left + plotWidth / 2;
  // Небольшой отступ от краёв оси X, чтобы точки не прилипали к осям
  const usableWidth = plotWidth * 0.84;
  const offset = (plotWidth - usableWidth) / 2;
  return padding.left + offset + (index / (count - 1)) * usableWidth;
};

const getY = (value) => {
  const { min, max } = yRange.value;
  const plotHeight = svgHeight - padding.top - padding.bottom;
  const ratio = max === min ? 0.5 : (value - min) / (max - min);
  return svgHeight - padding.bottom - ratio * plotHeight;
};

const polylinePoints = computed(() =>
  points.value.map((pt, idx) => `${getX(idx)},${getY(pt.value)}`).join(' ')
);

// --- Side effects ---
onMounted(loadExercises);

watch(selectedExerciseId, loadProgress);
watch(selectedPeriod, loadProgress);
watch(selectedMetric, renderPoints);
</script>

<style scoped>
@layer legacy {
.analytics-page {
  width: 100%;
  max-width: 1040px;
  margin: 20px auto;
  padding: 0 16px;
  color: #0f172a;
}

.analytics-card {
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

.filters-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  border: 1px solid #64748b;
  background-color: #ffffff;
  margin-bottom: 24px;
}

.filter-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.filter-item label {
  font-weight: 700;
  color: #0f172a;
}

.filter-item select {
  padding: 6px 12px;
  border: 1px solid #64748b;
  border-radius: 3px;
  background-color: #f8fafc;
  color: #0f172a;
  font-weight: 600;
  min-width: 180px;
  cursor: pointer;
}

.chart-wrapper {
  width: 100%;
  overflow-x: auto;
}

.progress-chart {
  width: 100%;
  min-width: 600px;
  height: auto;
  display: block;
}

.grid-line {
  stroke: #e2e8f0;
  stroke-width: 1;
}

.axis-line {
  stroke: #334155;
  stroke-width: 1.5;
}

.y-label {
  font-size: 13px;
  font-weight: 700;
  fill: #0f172a;
}

.x-label {
  font-size: 13px;
  font-weight: 700;
  fill: #0f172a;
}

.trend-line {
  stroke: #1d4ed8;
  stroke-width: 2.5;
  stroke-linejoin: round;
  stroke-linecap: round;
}

.data-point {
  fill: #1d4ed8;
  cursor: pointer;
  transition: r 0.15s ease;
}

.data-point:hover {
  r: 7;
}

/* Состояния */
.empty-state {
  text-align: center;
  color: #64748b;
  padding: 24px 0;
  margin: 0;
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

/* Сводка под графиком */
.summary {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #e2e8f0;
  display: flex;
  gap: 24px;
  font-size: 0.95rem;
  color: #334155;
}

.summary span {
  display: flex;
  align-items: center;
  gap: 6px;
}

.change-val {
  font-weight: 700;
}

.change-up {
  color: #15803d;
}

.change-down {
  color: #b91c1c;
}
}
</style>
