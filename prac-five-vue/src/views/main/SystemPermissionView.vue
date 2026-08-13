<script setup>
import { onActivated, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { PERMISSION_LIST, useDataPermission } from '@/composables/useDataPermission'
import { useSettingsStore } from '@/stores/settings'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const router = useRouter()
const settingsStore = useSettingsStore()
const toast = ref('')
const showGuide = ref(false)
const guidePlatform = ref('chrome')

const PERMISSION_META = PERMISSION_LIST.map((item) => ({
  ...item,
  canRequest: item.id !== 'storage',
}))

const systemStatus = reactive({
  location: 'unknown',
  camera: 'unknown',
  notification: 'unknown',
  storage: 'unknown',
})

const permissionWatchers = []

const API_KEY_MAP = {
  geolocation: 'location',
  camera: 'camera',
  notifications: 'notification',
}

function apiToKey(name) {
  return API_KEY_MAP[name] ?? name
}

function clearPermissionWatchers() {
  permissionWatchers.forEach(({ result, watcher }) => {
    result.removeEventListener('change', watcher)
  })
  permissionWatchers.length = 0
}

const STATUS_LABEL = {
  granted: '已授权',
  denied: '已拒绝',
  prompt: '待授权',
  unknown: '未知',
  unsupported: '不支持',
  'app-off': '应用已关闭',
}

const STATUS_CLASS = {
  granted: 'ok',
  denied: 'denied',
  prompt: 'pending',
  unknown: 'unknown',
  unsupported: 'unknown',
  'app-off': 'app-off',
}

const browserInfo = ref({
  name: '浏览器',
  os: '未知系统',
})

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2200)
}

const { togglePermission } = useDataPermission(showToast)

function detectBrowser() {
  const ua = navigator.userAgent
  let name = '浏览器'
  if (/Edg\//.test(ua)) name = 'Microsoft Edge'
  else if (/Chrome\//.test(ua) && !/Edg\//.test(ua)) name = 'Google Chrome'
  else if (/Firefox\//.test(ua)) name = 'Firefox'
  else if (/Safari\//.test(ua) && !/Chrome\//.test(ua)) name = 'Safari'

  let os = '未知系统'
  if (/Windows/.test(ua)) os = 'Windows'
  else if (/Mac OS X/.test(ua)) os = 'macOS'
  else if (/Android/.test(ua)) os = 'Android'
  else if (/iPhone|iPad/.test(ua)) os = 'iOS'

  browserInfo.value = { name, os }

  if (/Safari\//.test(ua) && !/Chrome\//.test(ua)) guidePlatform.value = 'safari'
  else if (/Firefox\//.test(ua)) guidePlatform.value = 'firefox'
  else if (/Edg\//.test(ua)) guidePlatform.value = 'edge'
  else guidePlatform.value = 'chrome'
}

async function queryPermission(name) {
  if (!navigator.permissions?.query) return 'unknown'
  try {
    const result = await navigator.permissions.query({ name })
    const key = apiToKey(name)
    const watcher = () => {
      systemStatus[key] = result.state
      if (result.state === 'granted') {
        settingsStore.setDataPermission(key, true)
      } else if (result.state === 'denied') {
        settingsStore.setDataPermission(key, false)
      }
    }
    result.addEventListener('change', watcher)
    permissionWatchers.push({ result, watcher })
    return result.state
  } catch {
    return 'unsupported'
  }
}

function applyStorageStatusFromApp() {
  if (!settingsStore.dataPermissions.storage) {
    systemStatus.storage = 'denied'
    return
  }
  try {
    localStorage.setItem('__perm_test__', '1')
    localStorage.removeItem('__perm_test__')
    systemStatus.storage = 'granted'
  } catch {
    systemStatus.storage = 'denied'
  }
}

async function refreshBrowserStatus() {
  clearPermissionWatchers()

  if (navigator.geolocation) {
    systemStatus.location = await queryPermission('geolocation')
  } else {
    systemStatus.location = 'unsupported'
  }

  if (navigator.mediaDevices?.getUserMedia) {
    systemStatus.camera = await queryPermission('camera')
  } else {
    systemStatus.camera = 'unsupported'
  }

  if ('Notification' in window) {
    if (navigator.permissions) {
      try {
        systemStatus.notification = await queryPermission('notifications')
      } catch {
        systemStatus.notification = Notification.permission
      }
    } else {
      systemStatus.notification = Notification.permission
    }
  } else {
    systemStatus.notification = 'unsupported'
  }

  applyStorageStatusFromApp()
}

function getDisplayStatus(id) {
  if (!settingsStore.dataPermissions[id]) return 'app-off'
  return systemStatus[id]
}

async function requestPermission(id) {
  if (!settingsStore.dataPermissions[id]) {
    settingsStore.setDataPermission(id, true)
  }

  if (id === 'location') {
    if (!navigator.geolocation) {
      showToast('当前环境不支持定位')
      return
    }
    navigator.geolocation.getCurrentPosition(
      () => {
        systemStatus.location = 'granted'
        settingsStore.setDataPermission('location', true)
        showToast('位置权限已授权')
      },
      () => {
        systemStatus.location = 'denied'
        settingsStore.setDataPermission('location', false)
        showToast('位置权限被拒绝，请在浏览器设置中开启')
        showGuide.value = true
      },
      { timeout: 8000 },
    )
    return
  }

  if (id === 'camera') {
    if (!navigator.mediaDevices?.getUserMedia) {
      showToast('当前环境不支持相机')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true })
      stream.getTracks().forEach((t) => t.stop())
      systemStatus.camera = 'granted'
      settingsStore.setDataPermission('camera', true)
      showToast('相机权限已授权')
      await refreshBrowserStatus()
    } catch {
      systemStatus.camera = 'denied'
      settingsStore.setDataPermission('camera', false)
      showToast('相机权限被拒绝')
      showGuide.value = true
    }
    return
  }

  if (id === 'notification') {
    if (!('Notification' in window)) {
      showToast('当前环境不支持通知')
      return
    }
    const result = await Notification.requestPermission()
    systemStatus.notification = result
    settingsStore.setDataPermission('notification', result === 'granted')
    showToast(result === 'granted' ? '通知权限已授权' : '通知权限被拒绝')
    if (result === 'denied') showGuide.value = true
  }
}

async function requestAllPermissions() {
  const pending = PERMISSION_META.filter(
    (item) => item.canRequest
      && settingsStore.dataPermissions[item.id]
      && systemStatus[item.id] !== 'granted',
  )

  if (pending.length === 0) {
    showToast('当前无需请求的权限')
    return
  }

  showToast(`正在请求 ${pending.length} 项权限...`)
  for (const item of pending) {
    await requestPermission(item.id)
  }
  await refreshBrowserStatus()
}

function resetDefaultPermissions() {
  if (!window.confirm('确定恢复默认权限设置？')) return
  settingsStore.resetDataPermissions()
  applyStorageStatusFromApp()
  showToast('已恢复默认权限')
}

function openGuide() {
  showGuide.value = true
}

function goCustomerService() {
  router.push('/main/profile/service')
}

function handleRefresh() {
  refreshBrowserStatus()
  showToast('已刷新权限状态')
}

watch(
  () => ({ ...settingsStore.dataPermissions }),
  () => {
    applyStorageStatusFromApp()
  },
  { deep: true },
)

const GUIDE_STEPS = {
  chrome: [
    '点击地址栏左侧的锁形/设置图标',
    '找到「位置信息」「相机」「通知」等权限项',
    '将对应权限设为「允许」',
    '返回本页点击「刷新状态」',
  ],
  edge: [
    '点击地址栏左侧的锁形图标',
    '选择「此网站的权限」',
    '开启位置、相机、通知等权限',
    '返回本页点击「刷新状态」',
  ],
  firefox: [
    '点击地址栏左侧的盾牌/锁形图标',
    '打开「连接安全」→「更多信息」',
    '在「权限」标签中修改各项授权',
    '返回本页点击「刷新状态」',
  ],
  safari: [
    '打开 iOS/macOS「设置」→ Safari → 网站设置',
    '或在 Safari 菜单中选择「此网站的设置」',
    '调整位置、相机、通知权限',
    '返回浏览器并点击「刷新状态」',
  ],
}

onMounted(async () => {
  detectBrowser()
  await refreshBrowserStatus()
})

onActivated(async () => {
  await refreshBrowserStatus()
})

onUnmounted(() => {
  clearPermissionWatchers()
})
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="系统权限管理" fallback="/main/profile/permissions" />

    <div class="profile-sub-body">
      <section class="sys-banner">
        <div class="sys-env">
          <span>{{ browserInfo.name }}</span>
          <span class="sys-dot">·</span>
          <span>{{ browserInfo.os }}</span>
        </div>
        <p>应用权限与系统权限实时同步。在「数据权限」中修改开关后，此处会立即更新。</p>
        <button class="refresh-btn" @click="handleRefresh">刷新状态</button>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">权限设置</h3>
        <div
          v-for="item in PERMISSION_META"
          :key="item.id"
          class="sys-perm-item"
        >
          <div class="sys-perm-head">
            <span class="sys-perm-label">{{ item.label }}</span>
            <span
              class="sys-status"
              :class="STATUS_CLASS[getDisplayStatus(item.id)] || 'unknown'"
            >
              {{ STATUS_LABEL[getDisplayStatus(item.id)] || '未知' }}
            </span>
          </div>
          <p class="sys-perm-desc">{{ item.desc }}</p>
          <div class="sys-perm-actions">
            <div class="app-toggle-row">
              <span class="app-toggle-label">应用权限</span>
              <span
                class="profile-toggle"
                :class="{ on: settingsStore.dataPermissions[item.id] }"
                @click="togglePermission(item.id)"
              >
                <span class="profile-toggle-thumb"></span>
              </span>
            </div>
            <div v-if="item.canRequest && settingsStore.dataPermissions[item.id] && systemStatus[item.id] !== 'granted'" class="action-group">
              <button
                class="action-btn primary"
                @click="requestPermission(item.id)"
              >
                {{ systemStatus[item.id] === 'denied' ? '重新授权' : '请求授权' }}
              </button>
              <button
                v-if="systemStatus[item.id] === 'denied'"
                class="action-btn"
                @click="openGuide"
              >
                去设置
              </button>
            </div>
          </div>
        </div>
      </div>

      <div class="profile-group">
        <h3 class="profile-group-title">快捷操作</h3>
        <div class="profile-cell" @click="requestAllPermissions">
          <span class="profile-cell-label">一键请求全部权限</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell" @click="openGuide">
          <span class="profile-cell-label">如何在浏览器中修改权限</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell" @click="resetDefaultPermissions">
          <span class="profile-cell-label">恢复默认权限设置</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell" @click="goCustomerService">
          <span class="profile-cell-label">权限问题联系客服</span>
          <span class="profile-cell-arrow">›</span>
        </div>
      </div>

      <p class="profile-tip">
        Web 应用无法直接打开系统设置页。若权限已被拒绝，请按引导在浏览器站点设置中手动开启，然后点击「刷新状态」。
      </p>
    </div>

    <Teleport to="body">
      <div v-if="showGuide" class="guide-overlay" @click.self="showGuide = false">
        <div class="guide-sheet">
          <h3>浏览器权限设置引导</h3>
          <div class="guide-tabs">
            <button
              v-for="key in ['chrome', 'edge', 'firefox', 'safari']"
              :key="key"
              class="guide-tab"
              :class="{ active: guidePlatform === key }"
              @click="guidePlatform = key"
            >
              {{ { chrome: 'Chrome', edge: 'Edge', firefox: 'Firefox', safari: 'Safari' }[key] }}
            </button>
          </div>
          <ol class="guide-steps">
            <li v-for="(step, i) in GUIDE_STEPS[guidePlatform]" :key="i">{{ step }}</li>
          </ol>
          <button class="profile-primary-btn" @click="showGuide = false">我知道了</button>
        </div>
      </div>

      <div v-if="toast" class="sys-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.sys-banner {
  margin: 12px 16px 0;
  padding: 16px;
  background: var(--card-bg);
  border-radius: 12px;
}

.sys-env {
  font-size: 13px;
  color: var(--theme-primary);
  font-weight: 600;
  margin-bottom: 8px;
}

.sys-dot {
  margin: 0 4px;
  opacity: 0.6;
}

.sys-banner p {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.refresh-btn {
  height: 34px;
  padding: 0 14px;
  border: 1px solid var(--theme-primary);
  border-radius: 6px;
  background: transparent;
  color: var(--theme-primary);
  font-size: 13px;
  cursor: pointer;
}

.sys-perm-item {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-color);
}

.sys-perm-item:last-child {
  border-bottom: none;
}

.sys-perm-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.sys-perm-label {
  font-size: 15px;
  font-weight: 500;
  color: var(--text-primary);
}

.sys-status {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  flex-shrink: 0;
}

.sys-status.ok {
  background: color-mix(in srgb, #27ae60 15%, transparent);
  color: #27ae60;
}

.sys-status.denied {
  background: color-mix(in srgb, #e74c3c 15%, transparent);
  color: #e74c3c;
}

.sys-status.pending {
  background: color-mix(in srgb, #f39c12 15%, transparent);
  color: #f39c12;
}

.sys-status.unknown,
.sys-status.app-off {
  background: var(--page-bg);
  color: var(--text-secondary);
}

.sys-status.app-off {
  color: #e67e22;
  background: color-mix(in srgb, #e67e22 12%, transparent);
}

.sys-perm-desc {
  margin: 0 0 10px;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.4;
}

.sys-perm-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.app-toggle-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.app-toggle-label {
  font-size: 13px;
  color: var(--text-primary);
}

.action-group {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.action-btn {
  height: 30px;
  padding: 0 12px;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  background: var(--page-bg);
  color: var(--text-primary);
  font-size: 12px;
  cursor: pointer;
  flex-shrink: 0;
}

.action-btn.primary {
  border-color: var(--theme-primary);
  background: var(--theme-primary);
  color: #fff;
}

.guide-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
}

.guide-sheet {
  width: 100%;
  max-width: 480px;
  background: var(--card-bg);
  border-radius: 16px 16px 0 0;
  padding: 20px 16px 24px;
}

.guide-sheet h3 {
  margin: 0 0 16px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  text-align: center;
}

.guide-tabs {
  display: flex;
  gap: 6px;
  margin-bottom: 16px;
  overflow-x: auto;
}

.guide-tab {
  flex-shrink: 0;
  height: 32px;
  padding: 0 12px;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  background: var(--page-bg);
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
}

.guide-tab.active {
  border-color: var(--theme-primary);
  background: color-mix(in srgb, var(--theme-primary) 10%, transparent);
  color: var(--theme-primary);
}

.guide-steps {
  margin: 0 0 8px;
  padding-left: 20px;
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.8;
}

.sys-toast {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 14px;
  z-index: 1100;
}
</style>
