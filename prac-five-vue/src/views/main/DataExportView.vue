<script setup>
import { computed, ref } from 'vue'
import { usePrivateMapsStore } from '@/stores/privateMaps'
import { useSamplesStore } from '@/stores/samples'
import { useSettingsStore } from '@/stores/settings'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const samplesStore = useSamplesStore()
const privateMapsStore = usePrivateMapsStore()
const settingsStore = useSettingsStore()
const toast = ref('')

const options = computed(() => [
  { id: 'samples', label: '采样记录', count: samplesStore.count, checked: true },
  { id: 'maps', label: '私有地图清单', count: privateMapsStore.maps.length, checked: true },
  { id: 'settings', label: '应用设置摘要', count: 1, checked: false },
])

const selected = ref({
  samples: true,
  maps: true,
  settings: false,
})

function buildExportData() {
  const data = { exportedAt: new Date().toISOString(), version: '1.0' }
  if (selected.value.samples) data.samples = samplesStore.records
  if (selected.value.maps) data.privateMaps = privateMapsStore.maps
  if (selected.value.settings) {
    data.settings = {
      theme: settingsStore.theme,
      darkMode: settingsStore.darkMode,
      layers: settingsStore.layers,
      location: settingsStore.location,
    }
  }
  return data
}

function downloadFile(content, filename, mime) {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

function exportJson() {
  if (!selected.value.samples && !selected.value.maps && !selected.value.settings) {
    showToast('请至少选择一项数据')
    return
  }
  const json = JSON.stringify(buildExportData(), null, 2)
  downloadFile(json, `soil-webgis-export-${Date.now()}.json`, 'application/json')
  showToast('JSON 导出成功')
}

function exportCsv() {
  if (!selected.value.samples) {
    showToast('CSV 仅支持采样记录，请勾选采样记录')
    return
  }
  const csv = samplesStore.exportCsv()
  downloadFile(`\uFEFF${csv}`, `soil-samples-${Date.now()}.csv`, 'text/csv;charset=utf-8')
  showToast('CSV 导出成功')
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
    <PageBackHeader title="数据导出" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="intro-card">
        <h2>导出本地数据</h2>
        <p>将采样记录、私有地图等信息导出为文件，便于备份或在 Excel 中分析</p>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">选择导出内容</h3>
        <div
          v-for="item in options"
          :key="item.id"
          class="profile-cell"
          @click="selected[item.id] = !selected[item.id]"
        >
          <span class="profile-cell-label">
            {{ item.label }}
            <span class="profile-cell-desc">共 {{ item.count }} 条</span>
          </span>
          <span class="check-box" :class="{ on: selected[item.id] }">
            <span v-if="selected[item.id]">✓</span>
          </span>
        </div>
      </div>

      <button class="profile-primary-btn" @click="exportJson">导出 JSON</button>
      <button class="profile-secondary-btn" @click="exportCsv">导出采样 CSV</button>

      <p class="profile-tip">
        JSON 包含完整数据结构；CSV 仅导出采样记录表格，可用 Excel 打开。
      </p>
    </div>

    <Teleport to="body">
      <div v-if="toast" class="page-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.intro-card {
  margin: 12px 16px 0;
  padding: 16px;
  background: var(--card-bg);
  border-radius: 12px;
}

.intro-card h2 {
  margin: 0 0 6px;
  font-size: 17px;
  color: var(--text-primary);
}

.intro-card p {
  margin: 0;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.check-box {
  width: 22px;
  height: 22px;
  border: 2px solid var(--border-color);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  color: #fff;
  flex-shrink: 0;
}

.check-box.on {
  background: var(--theme-primary);
  border-color: var(--theme-primary);
}

.profile-secondary-btn {
  display: block;
  width: calc(100% - 32px);
  margin: 10px 16px 0;
  height: 44px;
  border: 1px solid var(--theme-primary);
  border-radius: 8px;
  background: var(--card-bg);
  color: var(--theme-primary);
  font-size: 15px;
  cursor: pointer;
}

.page-toast {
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
