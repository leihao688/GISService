<script setup>
defineProps({
  title: { type: String, required: true },
  desc: { type: String, default: '功能开发中，敬请期待' },
})
</script>

<template>
  <div class="tab-placeholder">
    <div class="placeholder-icon">
      <svg viewBox="0 0 64 64" fill="none">
        <rect width="64" height="64" rx="16" fill="#e8f5e9" />
        <path d="M32 18 C32 28 22 32 24 42 C26 36 30 34 32 38" stroke="#2d8a45" stroke-width="2.5" fill="none" stroke-linecap="round" />
        <ellipse cx="32" cy="44" rx="10" ry="4" fill="#8B6914" opacity="0.6" />
      </svg>
    </div>
    <h2>{{ title }}</h2>
    <p>{{ desc }}</p>
  </div>
</template>

<style scoped>
.tab-placeholder {
  min-height: calc(100vh - 56px);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
  text-align: center;
}

.placeholder-icon svg {
  width: 80px;
  height: 80px;
  margin-bottom: 20px;
}

.tab-placeholder h2 {
  margin: 0 0 8px;
  font-size: 20px;
  color: #333;
}

.tab-placeholder p {
  margin: 0;
  font-size: 14px;
  color: #999;
}
</style>
