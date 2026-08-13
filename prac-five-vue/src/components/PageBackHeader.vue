<script setup>
import { usePageBack } from '@/composables/usePageBack'

const props = defineProps({
  title: { type: String, default: '' },
  fallback: { type: String, default: '/main/home' },
})

const { goBack } = usePageBack(props.fallback)
</script>

<template>
  <header class="page-back-header">
    <button class="back-btn" aria-label="返回" @click="goBack">&lt;&lt;&lt;</button>
    <h1 v-if="title">{{ title }}</h1>
    <span class="header-placeholder"></span>
  </header>
</template>

<style scoped>
.page-back-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 48px;
  padding: 0 12px;
  background: var(--card-bg);
  border-bottom: 1px solid var(--border-color);
  position: sticky;
  top: 0;
  z-index: 10;
  flex-shrink: 0;
}

.page-back-header h1 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.back-btn {
  min-width: 48px;
  height: 36px;
  padding: 0 4px;
  border: none;
  background: none;
  color: var(--theme-primary);
  font-size: 14px;
  font-weight: 700;
  letter-spacing: -2px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: flex-start;
}

.header-placeholder {
  width: 48px;
}
</style>
