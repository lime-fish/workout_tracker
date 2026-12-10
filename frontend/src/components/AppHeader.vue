<template>
  <header class="app-header">
    <RouterLink to="/diary" class="logo" aria-label="Трекер тренировок — дневник">
      <span class="brand-mark" aria-hidden="true">↗</span>
      <span>Трекер<span class="brand-caption">ДНЕВНИК ТРЕНИРОВОК</span></span>
    </RouterLink>
    <nav class="nav-tabs" aria-label="Основная навигация">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.to"
        :to="tab.to"
        class="tab-btn"
        active-class="active"
      >
        {{ tab.label }}
      </RouterLink>
    </nav>
  </header>
</template>

<script setup>
const tabs = [
  { to: '/diary', label: 'Дневник' },
  { to: '/programs', label: 'Программы' },
  { to: '/analytics', label: 'Аналитика' },
  { to: '/directory', label: 'Справочник' },
  { to: '/profile', label: 'Профиль' },
]
</script>

<style scoped>
@layer legacy {
.app-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px 24px;
  border-bottom: 2px solid #1e293b;
  background-color: #ffffff;
  color: #0f172a;
}

.logo {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.nav-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tab-btn {
  text-decoration: none;
  display: inline-block;
  padding: 8px 16px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background-color: #f8fafc;
  color: #334155;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.tab-btn:hover {
  background-color: #e2e8f0;
  color: #0f172a;
}

.tab-btn.active {
  background-color: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
  box-shadow: 0 3px 0 #1d4ed8;
}
}
</style>
