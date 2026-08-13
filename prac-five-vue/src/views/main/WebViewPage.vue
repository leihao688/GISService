<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getWebViewConfig } from '@/config/homeContent'
import PageBackHeader from '@/components/PageBackHeader.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const loadError = ref(false)
const bodyRef = ref(null)
const bodyWidth = ref(0)
const bodyHeight = ref(0)

const pageTitle = computed(() => {
  const title = route.query.title
  return typeof title === 'string' && title ? title : '网页浏览'
})

const webUrl = computed(() => {
  const url = route.query.url
  return typeof url === 'string' && url ? url : ''
})

const siteConfig = computed(() => getWebViewConfig(webUrl.value))

const scale = computed(() => {
  if (!siteConfig.value || !bodyWidth.value) return 1
  return Math.min(1, bodyWidth.value / siteConfig.value.baseWidth)
})

const scaledFrameHeight = computed(() => {
  if (!siteConfig.value || scale.value >= 1) return '100%'
  return `${bodyHeight.value / scale.value}px`
})

let resizeObserver = null

function updateBodySize() {
  if (!bodyRef.value) return
  bodyWidth.value = bodyRef.value.clientWidth
  bodyHeight.value = bodyRef.value.clientHeight
}

onMounted(() => {
  if (!webUrl.value) {
    router.replace('/main/home')
    return
  }
  updateBodySize()
  window.addEventListener('resize', updateBodySize)
  if (bodyRef.value) {
    resizeObserver = new ResizeObserver(updateBodySize)
    resizeObserver.observe(bodyRef.value)
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', updateBodySize)
  resizeObserver?.disconnect()
})

function onFrameLoad() {
  loading.value = false
}

function onFrameError() {
  loading.value = false
  loadError.value = true
}
</script>

<template>
  <div v-if="webUrl" class="web-view-page">
    <PageBackHeader :title="pageTitle" fallback="/main/home" />

    <div ref="bodyRef" class="web-view-body">
      <div v-if="loading" class="web-loading">正在加载网页...</div>
      <div v-if="loadError" class="web-error">
        <p>该网站可能不允许在应用内嵌浏览。</p>
        <p class="web-url">{{ webUrl }}</p>
      </div>

      <!-- FAO 等桌面宽版站点：缩放适配移动端宽度 -->
      <div
        v-if="siteConfig && !loadError"
        class="frame-scaler"
        :style="{
          width: `${siteConfig.baseWidth}px`,
          height: scaledFrameHeight,
          transform: `scale(${scale})`,
        }"
      >
        <iframe
          :src="webUrl"
          class="web-frame scaled"
          :style="{
            width: `${siteConfig.baseWidth}px`,
            height: scaledFrameHeight,
          }"
          title="外部网页"
          @load="onFrameLoad"
          @error="onFrameError"
        ></iframe>
      </div>

      <!-- 常规模块：100% 宽度 -->
      <iframe
        v-else-if="!loadError"
        :src="webUrl"
        class="web-frame"
        title="外部网页"
        @load="onFrameLoad"
        @error="onFrameError"
      ></iframe>
    </div>
  </div>
</template>

<style scoped>
.web-view-page {
  position: fixed;
  inset: 0;
  display: flex;
  flex-direction: column;
  background: var(--page-bg);
  z-index: 200;
}

.web-view-body {
  flex: 1;
  min-height: 0;
  position: relative;
  background: var(--card-bg);
  overflow: hidden;
}

.frame-scaler {
  transform-origin: top left;
  overflow: hidden;
}

.web-frame {
  width: 100%;
  height: 100%;
  border: none;
  display: block;
}

.web-frame.scaled {
  display: block;
}

.web-loading {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  color: var(--text-secondary);
  background: var(--card-bg);
  z-index: 1;
}

.web-error {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;
  background: var(--card-bg);
  z-index: 2;
}

.web-error p {
  margin: 0 0 8px;
  font-size: 14px;
  color: var(--text-primary);
}

.web-url {
  font-size: 12px;
  color: var(--text-secondary);
  word-break: break-all;
}
</style>
