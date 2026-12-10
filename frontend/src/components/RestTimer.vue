<template>
  <div class="rest-control">
    <div>
      <span class="eyebrow">ОТДЫХ МЕЖДУ ПОДХОДАМИ</span>
      <div class="timer-value" role="timer" aria-label="Осталось времени">{{ formatted }}</div>
    </div>
    <div class="timer-actions">
      <label class="sr-only" for="rest-duration">Длительность отдыха</label>
      <select id="rest-duration" v-model.number="duration">
        <option :value="60">60 сек</option>
        <option :value="90">90 сек</option>
        <option :value="120">120 сек</option>
        <option :value="180">180 сек</option>
      </select>
      <button type="button" class="btn-secondary" @click="running ? stop() : start()">
        {{ running ? 'Сбросить' : 'Запустить' }}
      </button>
    </div>
    <span class="sr-only" role="status">{{ completed ? 'Отдых завершён. Можно начать следующий подход.' : '' }}</span>
  </div>
</template>

<script setup>
import { computed, onUnmounted, ref } from 'vue'

const duration = ref(90)
const remaining = ref(0)
const running = ref(false)
const completed = ref(false)
let interval
const formatted = computed(() => `${String(Math.floor(remaining.value / 60)).padStart(2, '0')}:${String(remaining.value % 60).padStart(2, '0')}`)
const stop = () => {
  clearInterval(interval)
  remaining.value = 0
  running.value = false
  completed.value = false
}
const start = () => {
  stop()
  const end = Date.now() + duration.value * 1000
  remaining.value = duration.value
  running.value = true
  interval = setInterval(() => {
    remaining.value = Math.max(0, Math.ceil((end - Date.now()) / 1000))
    if (!remaining.value) {
      stop()
      completed.value = true
    }
  }, 250)
}
onUnmounted(stop)
defineExpose({ start, stop })
</script>
