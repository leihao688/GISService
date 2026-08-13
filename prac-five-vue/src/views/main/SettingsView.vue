<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useSettingsStore, THEMES, LAYER_OPTIONS } from '@/stores/settings'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const router = useRouter()
const userStore = useUserStore()
const settingsStore = useSettingsStore()

const toast = ref('')
const showThemePicker = ref(false)
const showLogoutConfirm = ref(false)

const themeList = Object.values(THEMES)
const currentThemeName = computed(() => THEMES[settingsStore.theme]?.name ?? '土壤绿')
const cacheDisplay = computed(() => {
  const size = settingsStore.cacheSizeMB
  return size > 0 ? `${size.toFixed(1)} MB` : '0 MB'
})

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2000)
}

function go(path) {
  router.push(path)
}

function selectTheme(themeId) {
  settingsStore.setTheme(themeId)
  showThemePicker.value = false
  showToast(`已切换为${THEMES[themeId].name}`)
}

function handleClearCache() {
  if (settingsStore.cacheSizeMB <= 0) {
    showToast('暂无缓存可清理')
    return
  }
  settingsStore.clearCache()
  showToast('缓存已清理')
}

function handleLogout() {
  showLogoutConfirm.value = false
  userStore
    .logout()
    .catch(() => {})
    .finally(() => {
      router.replace('/')
    })
}

function toggleLayer(layerId) {
  settingsStore.toggleLayer(layerId)
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="设置" fallback="/main/profile" />

    <div class="profile-sub-body">
      <!-- 账号 -->
      <div class="profile-group">
        <h3 class="profile-group-title">账号</h3>
        <div class="profile-cell" @click="go('/main/profile/edit')">
          <span class="profile-cell-label">编辑资料</span>
          <span class="profile-cell-value">{{ userStore.displayName() }}</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">
            手机号
            <span class="profile-cell-desc">{{ userStore.maskedPhone() }}</span>
          </span>
        </div>
      </div>

      <!-- 外观 -->
      <div class="profile-group">
        <h3 class="profile-group-title">外观</h3>
        <div class="profile-cell" @click="showThemePicker = true">
          <span class="profile-cell-label">主题配色</span>
          <span class="profile-cell-value">{{ currentThemeName }}</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">夜间模式</span>
          <span
            class="profile-toggle"
            :class="{ on: settingsStore.darkMode }"
            @click="settingsStore.toggleDarkMode(); showToast(settingsStore.darkMode ? '已开启夜间模式' : '已关闭夜间模式')"
          >
            <span class="profile-toggle-thumb"></span>
          </span>
        </div>
      </div>

      <!-- 地图与数据 -->
      <div class="profile-group">
        <h3 class="profile-group-title">地图与数据</h3>
        <div
          v-for="layer in LAYER_OPTIONS"
          :key="layer.id"
          class="profile-cell no-click"
        >
          <span class="profile-cell-label">
            {{ layer.label }}
            <span class="profile-cell-desc">{{ layer.desc }}</span>
          </span>
          <span
            class="profile-toggle"
            :class="{ on: settingsStore.isLayerEnabled(layer.id) }"
            @click="toggleLayer(layer.id)"
          >
            <span class="profile-toggle-thumb"></span>
          </span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">进入地图时自动定位</span>
          <span
            class="profile-toggle"
            :class="{ on: settingsStore.appPrefs.autoLocate }"
            @click="settingsStore.toggleAppPref('autoLocate')"
          >
            <span class="profile-toggle-thumb"></span>
          </span>
        </div>
        <div class="profile-cell" @click="go('/main/profile/offline-map')">
          <span class="profile-cell-label">离线地图管理</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">仅 Wi-Fi 下载离线包</span>
          <span
            class="profile-toggle"
            :class="{ on: settingsStore.appPrefs.wifiOnlyDownload }"
            @click="settingsStore.toggleAppPref('wifiOnlyDownload')"
          >
            <span class="profile-toggle-thumb"></span>
          </span>
        </div>
      </div>

      <!-- 隐私 -->
      <div class="profile-group">
        <h3 class="profile-group-title">隐私与安全</h3>
        <div class="profile-cell" @click="go('/main/profile/permissions')">
          <span class="profile-cell-label">数据权限</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell" @click="handleClearCache">
          <span class="profile-cell-label">清理缓存</span>
          <span class="profile-cell-value">{{ cacheDisplay }}</span>
          <span class="profile-cell-arrow">›</span>
        </div>
      </div>

      <!-- 关于 -->
      <div class="profile-group">
        <h3 class="profile-group-title">关于</h3>
        <div class="profile-cell" @click="go('/main/profile/service')">
          <span class="profile-cell-label">联系客服</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">当前版本</span>
          <span class="profile-cell-value">v1.0.0</span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">用户协议与隐私政策</span>
          <span class="profile-cell-value">已同意</span>
        </div>
      </div>

      <button class="profile-danger-btn" @click="showLogoutConfirm = true">退出登录</button>
    </div>

    <!-- 主题选择 -->
    <Teleport to="body">
      <div v-if="showThemePicker" class="picker-overlay" @click.self="showThemePicker = false">
        <div class="picker-sheet">
          <h3>选择主题</h3>
          <button
            v-for="item in themeList"
            :key="item.id"
            class="theme-option"
            :class="{ active: settingsStore.theme === item.id }"
            @click="selectTheme(item.id)"
          >
            <span class="theme-dot" :style="{ background: item.primary }"></span>
            <span>{{ item.name }}</span>
          </button>
          <button class="picker-cancel" @click="showThemePicker = false">取消</button>
        </div>
      </div>

      <div v-if="showLogoutConfirm" class="picker-overlay" @click.self="showLogoutConfirm = false">
        <div class="confirm-sheet">
          <p>确定退出当前账号？</p>
          <div class="confirm-actions">
            <button @click="showLogoutConfirm = false">取消</button>
            <button class="danger" @click="handleLogout">退出</button>
          </div>
        </div>
      </div>

      <div v-if="toast" class="settings-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.picker-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
}

.picker-sheet {
  width: 100%;
  max-width: 480px;
  background: var(--card-bg);
  border-radius: 16px 16px 0 0;
  padding: 20px 16px 24px;
}

.picker-sheet h3 {
  margin: 0 0 16px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  text-align: center;
}

.theme-option {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 14px 16px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: var(--card-bg);
  font-size: 15px;
  color: var(--text-primary);
  cursor: pointer;
}

.theme-option.active {
  border-color: var(--theme-primary);
  background: color-mix(in srgb, var(--theme-primary) 8%, transparent);
}

.theme-dot {
  width: 20px;
  height: 20px;
  border-radius: 50%;
}

.picker-cancel {
  width: 100%;
  height: 44px;
  margin-top: 8px;
  border: none;
  border-radius: 8px;
  background: var(--page-bg);
  font-size: 15px;
  color: var(--text-primary);
  cursor: pointer;
}

.confirm-sheet {
  width: calc(100% - 48px);
  max-width: 320px;
  margin: auto;
  background: var(--card-bg);
  border-radius: 12px;
  padding: 24px 20px 16px;
  text-align: center;
}

.confirm-sheet p {
  margin: 0 0 20px;
  font-size: 16px;
  color: var(--text-primary);
}

.confirm-actions {
  display: flex;
  gap: 12px;
}

.confirm-actions button {
  flex: 1;
  height: 40px;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  cursor: pointer;
  background: var(--page-bg);
  color: var(--text-primary);
}

.confirm-actions button.danger {
  background: #e74c3c;
  color: #fff;
}

.settings-toast {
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
