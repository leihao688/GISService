<script setup>
import { computed, ref } from 'vue'
import { PROVINCE_LIST } from '@/config/provinces'
import { useSettingsStore } from '@/stores/settings'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const settingsStore = useSettingsStore()
const toast = ref('')

const OFFLINE_PACKAGES = PROVINCE_LIST.map((item) => ({
  key: item.key,
  name: item.name,
  sizeMB: 48,
  desc: '含街道底图与基础注记，适合野外无网浏览',
}))

const storageUsed = computed(() => settingsStore.getOfflineStorageUsed())
const storageTotal = 512

function getMapState(key) {
  return settingsStore.getOfflineMap(key)
}

function statusText(key) {
  const state = getMapState(key)
  if (state.status === 'downloading') return `下载中 ${state.progress}%`
  if (state.status === 'ready') return `已下载 ${state.sizeMB} MB`
  return '未下载'
}

function handleDownload(item) {
  const state = getMapState(item.key)
  if (state.status === 'downloading' || state.status === 'ready') return
  if (settingsStore.appPrefs.wifiOnlyDownload && !navigator.onLine) {
    showToast('当前无网络，请连接 Wi-Fi 后下载')
    return
  }
  settingsStore.downloadOfflineMap(item.key, item.sizeMB)
  showToast(`开始下载${item.name}离线包`)
}

function handleDelete(key, name) {
  const state = getMapState(key)
  if (state.status === 'none') return
  if (state.status === 'downloading') {
    settingsStore.deleteOfflineMap(key)
    showToast('已取消下载')
    return
  }
  if (window.confirm(`确定删除「${name}」离线地图包？`)) {
    settingsStore.deleteOfflineMap(key)
    showToast('已删除离线包')
  }
}

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2000)
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="离线地图" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="storage-card">
        <div class="storage-head">
          <span>已用存储</span>
          <span>{{ storageUsed }} / {{ storageTotal }} MB</span>
        </div>
        <div class="storage-bar">
          <div
            class="storage-fill"
            :style="{ width: `${Math.min((storageUsed / storageTotal) * 100, 100)}%` }"
          ></div>
        </div>
        <p class="storage-tip">下载后可无网络浏览对应省份街道底图</p>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">可下载区域</h3>
        <div
          v-for="item in OFFLINE_PACKAGES"
          :key="item.key"
          class="offline-item"
        >
          <div class="offline-info">
            <h4>{{ item.name }}</h4>
            <p>{{ item.desc }}</p>
            <span class="offline-status" :class="getMapState(item.key).status">
              {{ statusText(item.key) }}
            </span>
            <div
              v-if="getMapState(item.key).status === 'downloading'"
              class="progress-bar"
            >
              <div
                class="progress-fill"
                :style="{ width: `${getMapState(item.key).progress}%` }"
              ></div>
            </div>
          </div>
          <div class="offline-actions">
            <button
              v-if="getMapState(item.key).status === 'none'"
              class="btn-download"
              @click="handleDownload(item)"
            >
              下载
            </button>
            <button
              v-else
              class="btn-delete"
              @click="handleDelete(item.key, item.name)"
            >
              {{ getMapState(item.key).status === 'downloading' ? '取消' : '删除' }}
            </button>
          </div>
        </div>
      </div>

      <p class="profile-tip">
        提示：离线包仅包含 OpenStreetMap 街道底图缓存，WMS 土壤栅格需联网加载。
      </p>
    </div>

    <Teleport to="body">
      <div v-if="toast" class="offline-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.storage-card {
  margin: 12px 16px 0;
  padding: 16px;
  background: var(--card-bg);
  border-radius: 12px;
}

.storage-head {
  display: flex;
  justify-content: space-between;
  font-size: 14px;
  color: var(--text-primary);
  margin-bottom: 10px;
}

.storage-bar {
  height: 8px;
  background: var(--page-bg);
  border-radius: 4px;
  overflow: hidden;
}

.storage-fill {
  height: 100%;
  background: var(--theme-primary);
  border-radius: 4px;
  transition: width 0.3s;
}

.storage-tip {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--text-secondary);
}

.offline-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
}

.offline-item:last-child {
  border-bottom: none;
}

.offline-info {
  flex: 1;
  min-width: 0;
}

.offline-info h4 {
  margin: 0 0 4px;
  font-size: 15px;
  color: var(--text-primary);
}

.offline-info p {
  margin: 0 0 8px;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.4;
}

.offline-status {
  font-size: 12px;
  color: var(--text-secondary);
}

.offline-status.downloading {
  color: var(--theme-primary);
}

.offline-status.ready {
  color: #27ae60;
}

.progress-bar {
  margin-top: 8px;
  height: 4px;
  background: var(--page-bg);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--theme-primary);
  transition: width 0.2s;
}

.offline-actions {
  flex-shrink: 0;
}

.btn-download,
.btn-delete {
  min-width: 56px;
  height: 32px;
  padding: 0 12px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  border: none;
}

.btn-download {
  background: var(--theme-primary);
  color: #fff;
}

.btn-delete {
  background: var(--page-bg);
  color: #e74c3c;
}

.offline-toast {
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
