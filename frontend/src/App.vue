<template>
  <a class="skip-link" href="#main-content">Перейти к содержимому</a>
  <AppHeader v-if="!route.meta.public" />
  <main id="main-content" tabindex="-1">
    <RouterView />
  </main>
  <ToastList />
</template>

<script setup>
import { useRoute } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import ToastList from './components/ToastList.vue'

const route = useRoute()
</script>
