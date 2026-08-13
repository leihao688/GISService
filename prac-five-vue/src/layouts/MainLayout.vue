<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AddLayerGroupDialog from '@/components/AddLayerGroupDialog.vue'
import { ref } from 'vue'

const route = useRoute()
const router = useRouter()

const tabs = [
  { name: 'home', label: '首页', path: '/main/home' },
  { name: 'map', label: '地图', path: '/main/map' },
  { name: 'addLayer', label: '加图层', center: true },
  { name: 'data', label: '数据', path: '/main/data' },
  { name: 'profile', label: '我的', path: '/main/profile' },
]

const activeTab = computed(() => route.name)

const showAddLayer = ref(false)

function navigate(tab) {
  if (tab.center) {
    // 中间加号按钮：跳到地图并打开"添加图层"对话框
    if (route.path !== '/main/map') {
      router.push('/main/map')
      // 等路由切换到 MapTab 后再开对话框（用 nextTick 不可靠，setTimeout 简单）
      setTimeout(() => (showAddLayer.value = true), 50)
    } else {
      showAddLayer.value = true
    }
    return
  }
  router.push(tab.path)
}
</script>

<template>
  <div class="main-layout">
    <main class="main-content">
      <RouterView />
    </main>

    <nav class="tabbar">
      <button
        v-for="tab in tabs"
        :key="tab.name"
        class="tabbar-item"
        :class="{ active: activeTab === tab.name, center: tab.center }"
        @click="navigate(tab)"
      >
        <span v-if="tab.center" class="center-btn">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <line x1="12" y1="5" x2="12" y2="19" />
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
        </span>
        <template v-else>
          <span class="tabbar-icon">
            <svg v-if="tab.name === 'home'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M3 10.5L12 3l9 7.5V20a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1v-9.5z" />
            </svg>
            <svg v-else-if="tab.name === 'map'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6" />
              <line x1="8" y1="2" x2="8" y2="18" />
              <line x1="16" y1="6" x2="16" y2="22" />
            </svg>
            <svg v-else-if="tab.name === 'data'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <ellipse cx="12" cy="5" rx="9" ry="3" />
              <path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5" />
              <path d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3" />
            </svg>
            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="8" r="4" />
              <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
            </svg>
          </span>
          <span class="tabbar-label">{{ tab.label }}</span>
        </template>
      </button>
    </nav>

    <!-- 添加图层组对话框 -->
    <AddLayerGroupDialog v-model="showAddLayer" />
  </div>
</template>

<style scoped>
.main-layout {
  position: fixed;
  inset: 0;
  background: var(--page-bg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.main-content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding-bottom: calc(56px + env(safe-area-inset-bottom));
}

.tabbar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 56px;
  padding-bottom: env(safe-area-inset-bottom);
  background: var(--card-bg);
  border-top: 1px solid var(--border-color);
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  z-index: 100;
}

.tabbar-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  height: 56px;
  border: none;
  background: none;
  color: #999;
  cursor: pointer;
  padding: 0;
  transition: color 0.2s;
}

.tabbar-item.active {
  color: var(--theme-primary);
}

.tabbar-item.center {
  position: relative;
  top: -14px;
}

.center-btn {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--theme-primary), var(--theme-primary-light));
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px color-mix(in srgb, var(--theme-primary) 40%, transparent);
}

.center-btn svg {
  width: 24px;
  height: 24px;
}

.tabbar-icon svg {
  width: 22px;
  height: 22px;
}

.tabbar-label {
  font-size: 11px;
  line-height: 1;
}
</style>
