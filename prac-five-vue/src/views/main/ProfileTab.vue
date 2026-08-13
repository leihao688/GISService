<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useSettingsStore, THEMES, LAYER_OPTIONS } from '@/stores/settings'
import { useSamplesStore } from '@/stores/samples'
import { useCommunityStore } from '@/stores/community'
import { PROVINCES } from '@/config/provinces'
import ProfileIcon from '@/components/ProfileIcon.vue'
import UserAvatar from '@/components/UserAvatar.vue'

const router = useRouter()
const userStore = useUserStore()
const settingsStore = useSettingsStore()
const samplesStore = useSamplesStore()
const communityStore = useCommunityStore()

const stats = computed(() => [
  { label: '采样点', value: String(samplesStore.count) },
  { label: '关注区域', value: String(samplesStore.provinceCount) },
  { label: '动态', value: String(communityStore.count) },
])

const gridItems = [
  { label: '地图库', icon: 'map', route: '/main/profile/map-library' },
  { label: '社区讨论', icon: 'community', route: '/main/profile/community' },
  { label: '数据导出', icon: 'export', route: '/main/profile/export' },
]

const showLayerPanel = ref(false)
const showLocationPanel = ref(false)
const showThemePanel = ref(false)
const toast = ref('')
const locating = ref(false)
const locationResult = ref(null)

const moreServices = [
  { label: 'AI监控', icon: 'chart', route: '/main/profile/monitor' },
  { label: '联系客服', icon: 'service', route: '/main/profile/service' },
  { label: '离线地图', icon: 'offline', route: '/main/profile/offline-map' },
  { label: '数据权限', icon: 'shield', route: '/main/profile/permissions' },
  { label: '设置', icon: 'settings', route: '/main/profile/settings' },
]

const themeList = Object.values(THEMES)

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2000)
}

function goToEdit() {
  router.push('/main/profile/edit')
}

function closePanels() {
  showLayerPanel.value = false
  showLocationPanel.value = false
  showThemePanel.value = false
}

function findNearestProvince(lng, lat) {
  let nearest = null
  let minDist = Infinity

  Object.entries(PROVINCES).forEach(([key, config]) => {
    const [plng, plat] = config.center
    const dist = (lng - plng) ** 2 + (lat - plat) ** 2
    if (dist < minDist) {
      minDist = dist
      nearest = { key, name: config.name }
    }
  })

  return nearest
}

function handleLocate() {
  showLocationPanel.value = true
  locating.value = true
  locationResult.value = null

  if (!navigator.geolocation) {
    locating.value = false
    locationResult.value = { error: '当前浏览器不支持定位' }
    return
  }

  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const { longitude, latitude } = pos.coords
      const nearest = findNearestProvince(longitude, latitude)
      locationResult.value = {
        lng: longitude.toFixed(4),
        lat: latitude.toFixed(4),
        province: nearest,
      }
      settingsStore.setLocation({ lng: longitude, lat: latitude, province: nearest?.key })
      locating.value = false
    },
    () => {
      locating.value = false
      locationResult.value = { error: '定位失败，请检查浏览器权限' }
    },
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

function openProvinceMap() {
  const key = locationResult.value?.province?.key
  if (key) {
    closePanels()
    router.push(`/main/map/${key}`)
  }
}

function selectTheme(themeId) {
  settingsStore.setTheme(themeId)
  showToast(`已切换为${THEMES[themeId].name}`)
}

function toggleDarkMode() {
  settingsStore.toggleDarkMode()
  showToast(settingsStore.darkMode ? '已开启夜间模式' : '已关闭夜间模式')
}

function toggleLayer(layerId) {
  settingsStore.toggleLayer(layerId)
}

function openService(item) {
  if (item.route) {
    router.push(item.route)
  }
}

function openGridItem(item) {
  if (item.route) {
    router.push(item.route)
  }
}
</script>

<template>
  <div class="profile-page">
    <div class="top-bar">
      <button class="top-icon" aria-label="图层" title="图层" @click="showLayerPanel = true">
        <ProfileIcon name="area" :size="20" />
      </button>
      <button class="top-icon" aria-label="定位" title="定位" @click="handleLocate">
        <ProfileIcon name="sample" :size="20" />
      </button>
      <button class="top-icon" aria-label="主题" title="主题" @click="showThemePanel = true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 2a7 7 0 100 14 7 7 0 000-14z" />
        </svg>
      </button>
      <button
        class="top-icon"
        :class="{ active: settingsStore.darkMode }"
        aria-label="夜间模式"
        title="夜间模式"
        @click="toggleDarkMode"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
        </svg>
      </button>
    </div>

    <div class="user-section">
      <div class="avatar">
        <UserAvatar :size="64" />
      </div>
      <div class="user-info">
        <div class="name-row">
          <span class="nickname">{{ userStore.displayName() }}</span>
          <button class="edit-icon" aria-label="编辑资料" @click="goToEdit">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7" />
              <path d="M18.5 2.5a2.12 2.12 0 013 3L12 15l-4 1 1-4 9.5-9.5z" />
            </svg>
          </button>
          <span class="level-badge">LV1</span>
        </div>
        <div class="tags-row">
          <span class="member-tag">正式用户</span>
        </div>
      </div>
    </div>

    <div class="grid-section">
      <div
        v-for="item in gridItems"
        :key="item.label"
        class="grid-item"
        @click="openGridItem(item)"
      >
        <span class="grid-icon">
          <ProfileIcon :name="item.icon" :size="28" />
        </span>
        <span class="grid-label">{{ item.label }}</span>
      </div>
    </div>

    <div class="more-section">
      <h3 class="section-title">更多服务</h3>
      <div
        v-for="item in moreServices"
        :key="item.label"
        class="list-item"
        @click="openService(item)"
      >
        <span class="list-icon">
          <ProfileIcon :name="item.icon" :size="22" />
        </span>
        <span class="list-label">{{ item.label }}</span>
        <span class="list-arrow">›</span>
      </div>
    </div>

    <Teleport to="body">
      <!-- 图层面板 -->
      <div v-if="showLayerPanel" class="panel-overlay" @click.self="closePanels">
        <div class="panel-sheet">
          <h3 class="panel-title">地图图层</h3>
          <p class="panel-desc">开关图层，在省份地图中生效</p>
          <div
            v-for="layer in LAYER_OPTIONS"
            :key="layer.id"
            class="panel-item"
            @click="toggleLayer(layer.id)"
          >
            <div class="panel-item-text">
              <span class="panel-item-label">{{ layer.label }}</span>
              <span class="panel-item-desc">{{ layer.desc }}</span>
            </div>
            <span class="toggle" :class="{ on: settingsStore.isLayerEnabled(layer.id) }">
              <span class="toggle-thumb"></span>
            </span>
          </div>
          <button class="panel-close-btn" @click="closePanels">完成</button>
        </div>
      </div>

      <!-- 定位面板 -->
      <div v-if="showLocationPanel" class="panel-overlay" @click.self="closePanels">
        <div class="panel-sheet">
          <h3 class="panel-title">我的定位</h3>
          <div v-if="locating" class="locate-status">正在获取位置...</div>
          <div v-else-if="locationResult?.error" class="locate-status error">
            {{ locationResult.error }}
          </div>
          <div v-else-if="locationResult" class="locate-result">
            <p>经度：{{ locationResult.lng }}°</p>
            <p>纬度：{{ locationResult.lat }}°</p>
            <p v-if="locationResult.province">
              最近省份：{{ locationResult.province.name }}
            </p>
            <button class="panel-action-btn" @click="openProvinceMap">在地图中查看</button>
          </div>
          <button class="panel-close-btn" @click="closePanels">关闭</button>
        </div>
      </div>

      <!-- 主题面板 -->
      <div v-if="showThemePanel" class="panel-overlay" @click.self="closePanels">
        <div class="panel-sheet">
          <h3 class="panel-title">主题配色</h3>
          <p class="panel-desc">切换应用主色调</p>
          <div class="theme-list">
            <button
              v-for="item in themeList"
              :key="item.id"
              class="theme-item"
              :class="{ active: settingsStore.theme === item.id }"
              @click="selectTheme(item.id)"
            >
              <span class="theme-dot" :style="{ background: item.primary }"></span>
              <span>{{ item.name }}</span>
            </button>
          </div>
          <button class="panel-close-btn" @click="closePanels">完成</button>
        </div>
      </div>

      <div v-if="toast" class="toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.profile-page {
  background: var(--card-bg);
  min-height: 100%;
  overflow-x: hidden;
}

.top-bar {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  padding: 12px 16px 0;
}

.top-icon {
  width: 36px;
  height: 36px;
  border: none;
  background: none;
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  transition: color 0.2s, background 0.2s;
}

.top-icon.active {
  color: var(--theme-primary);
  background: color-mix(in srgb, var(--theme-primary) 12%, transparent);
}

.top-icon svg {
  width: 20px;
  height: 20px;
}

.user-section {
  display: flex;
  align-items: center;
  padding: 12px 16px 20px;
  gap: 12px;
}

.avatar {
  flex-shrink: 0;
}

.user-info {
  flex: 1;
  min-width: 0;
}

.name-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.nickname {
  font-size: 17px;
  font-weight: 600;
  color: var(--text-primary);
}

.edit-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 4px;
  border: none;
  background: none;
  cursor: pointer;
}

.edit-icon svg {
  width: 14px;
  height: 14px;
  color: var(--text-secondary);
}

.level-badge {
  font-size: 10px;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(135deg, #e67e22, #f39c12);
  padding: 1px 6px;
  border-radius: 4px;
}

.tags-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.member-tag {
  font-size: 11px;
  color: var(--theme-primary);
  border: 1px solid var(--theme-primary);
  padding: 0 6px;
  border-radius: 3px;
}

.stats-row {
  display: flex;
  padding: 0 16px 20px;
}

.stat-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  gap: 2px;
}

.stat-value {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.stat-divider {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 1px;
  height: 28px;
  background: var(--border-color);
}

.grid-section {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px 8px;
  padding: 16px 16px 24px;
  border-bottom: 8px solid var(--page-bg);
}

.grid-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}

.grid-icon {
  color: var(--theme-primary);
}

.grid-label {
  font-size: 12px;
  color: var(--text-primary);
}

.more-section {
  padding: 16px 0 8px;
}

.section-title {
  margin: 0 0 8px;
  padding: 0 16px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.list-item {
  display: flex;
  align-items: center;
  padding: 14px 16px;
  cursor: pointer;
  transition: background 0.15s;
}

.list-item:active {
  background: var(--page-bg);
}

.list-icon {
  color: var(--theme-primary);
  margin-right: 12px;
  display: flex;
  align-items: center;
}

.list-label {
  flex: 1;
  font-size: 14px;
  color: var(--text-primary);
}

.list-arrow {
  font-size: 18px;
  color: var(--text-secondary);
}

.panel-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
}

.panel-sheet {
  width: 100%;
  max-width: 480px;
  background: var(--card-bg);
  border-radius: 16px 16px 0 0;
  padding: 20px 16px 24px;
}

.panel-title {
  margin: 0 0 4px;
  font-size: 17px;
  font-weight: 600;
  color: var(--text-primary);
}

.panel-desc {
  margin: 0 0 16px;
  font-size: 13px;
  color: var(--text-secondary);
}

.panel-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 0;
  border-bottom: 1px solid var(--border-color);
  cursor: pointer;
}

.panel-item-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.panel-item-label {
  font-size: 15px;
  color: var(--text-primary);
}

.panel-item-desc {
  font-size: 12px;
  color: var(--text-secondary);
}

.toggle {
  width: 44px;
  height: 24px;
  border-radius: 12px;
  background: #ddd;
  position: relative;
  transition: background 0.2s;
  flex-shrink: 0;
}

.toggle.on {
  background: var(--theme-primary);
}

.toggle-thumb {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  transition: transform 0.2s;
}

.toggle.on .toggle-thumb {
  transform: translateX(20px);
}

.panel-close-btn,
.panel-action-btn {
  width: 100%;
  height: 42px;
  margin-top: 16px;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  cursor: pointer;
}

.panel-close-btn {
  background: var(--page-bg);
  color: var(--text-primary);
}

.panel-action-btn {
  background: var(--theme-primary);
  color: #fff;
  margin-top: 12px;
}

.locate-status {
  padding: 24px 0;
  text-align: center;
  color: var(--text-secondary);
  font-size: 14px;
}

.locate-status.error {
  color: #e74c3c;
}

.locate-result {
  padding: 8px 0;
}

.locate-result p {
  margin: 0 0 8px;
  font-size: 14px;
  color: var(--text-primary);
}

.theme-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.theme-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  background: var(--card-bg);
  cursor: pointer;
  font-size: 15px;
  color: var(--text-primary);
}

.theme-item.active {
  border-color: var(--theme-primary);
  background: color-mix(in srgb, var(--theme-primary) 8%, transparent);
}

.theme-dot {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  flex-shrink: 0;
}

.toast {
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
