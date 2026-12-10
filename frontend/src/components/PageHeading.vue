<template>
  <header class="page-heading">
    <div>
      <p class="eyebrow">ТВОЙ ТЕМП. ТВОЙ ПРОГРЕСС.</p>
      <h1>{{ title }}</h1>
      <p class="page-description">{{ description }}</p>
    </div>
    <slot />
  </header>
</template>

<script setup>
defineProps({ title: String, description: String })
</script>
