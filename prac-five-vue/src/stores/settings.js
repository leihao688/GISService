import { ref } from 'vue'
import { defineStore } from 'pinia'

const STORAGE_KEY = 'soil-webgis-settings'

export const DEFAULT_DATA_PERMISSIONS = {
  location: true,
  camera: false,
  storage: true,
  notification: false,
}

export const THEMES = {
  green: { id: 'green', name: '土壤绿', primary: '#2d8a45', primaryLight: '#3cb371' },
  blue: { id: 'blue', name: '海洋蓝', primary: '#1e88e5', primaryLight: '#42a5f5' },
  brown: { id: 'brown', name: '大地棕', primary: '#8d6e63', primaryLight: '#a1887f' },
}

export const LAYER_OPTIONS = [
  { id: 'street', label: '街道底图', desc: 'OpenStreetMap 街道图' },
  { id: 'satellite', label: '卫星影像', desc: 'Esri 卫星影像图层' },
  { id: 'soil', label: '土壤图层', desc: '土壤类型分布（示意）' },
  { id: 'sample', label: '采样点', desc: '现场采样位置标记' },
]

function loadSettings() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function applyTheme(themeId) {
  const theme = THEMES[themeId] ?? THEMES.green
  document.documentElement.style.setProperty('--theme-primary', theme.primary)
  document.documentElement.style.setProperty('--theme-primary-light', theme.primaryLight)
}

function applyDarkMode(enabled) {
  document.documentElement.classList.toggle('dark-mode', enabled)
}

export const useSettingsStore = defineStore('settings', () => {
  const saved = loadSettings()

  const theme = ref(saved?.theme ?? 'green')
  const darkMode = ref(saved?.darkMode ?? false)
  const layers = ref(
    saved?.layers ?? {
      street: true,
      satellite: false,
      soil: true,
      sample: true,
    },
  )
  const location = ref(saved?.location ?? null)
  const dataPermissions = ref(
    saved?.dataPermissions ?? { ...DEFAULT_DATA_PERMISSIONS },
  )
  const offlineMaps = ref(
    saved?.offlineMaps ?? {},
  )
  const appPrefs = ref(
    saved?.appPrefs ?? {
      autoLocate: false,
      notifySample: true,
      wifiOnlyDownload: true,
    },
  )
  const cacheSizeMB = ref(saved?.cacheSizeMB ?? 8.6)

  function persist() {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        theme: theme.value,
        darkMode: darkMode.value,
        layers: layers.value,
        location: location.value,
        dataPermissions: dataPermissions.value,
        offlineMaps: offlineMaps.value,
        appPrefs: appPrefs.value,
        cacheSizeMB: cacheSizeMB.value,
      }),
    )
  }

  function init() {
    applyTheme(theme.value)
    applyDarkMode(darkMode.value)
  }

  function setTheme(themeId) {
    if (!THEMES[themeId]) return
    theme.value = themeId
    applyTheme(themeId)
    persist()
  }

  function toggleDarkMode() {
    darkMode.value = !darkMode.value
    applyDarkMode(darkMode.value)
    persist()
  }

  function toggleLayer(layerId) {
    if (!(layerId in layers.value)) return
    layers.value[layerId] = !layers.value[layerId]
    if (layerId === 'street' && !layers.value.street && !layers.value.satellite) {
      layers.value.satellite = true
    }
    if (layerId === 'satellite' && !layers.value.satellite && !layers.value.street) {
      layers.value.street = true
    }
    persist()
  }

  function setLocation(coords) {
    location.value = coords
    persist()
  }

  function isLayerEnabled(layerId) {
    return !!layers.value[layerId]
  }

  function setDataPermission(key, enabled) {
    if (!(key in dataPermissions.value)) return
    dataPermissions.value[key] = enabled
    persist()
  }

  function resetDataPermissions() {
    dataPermissions.value = { ...DEFAULT_DATA_PERMISSIONS }
    persist()
  }

  function toggleDataPermission(key) {
    setDataPermission(key, !dataPermissions.value[key])
  }

  function getOfflineMap(key) {
    return offlineMaps.value[key] ?? { status: 'none', progress: 0, sizeMB: 0 }
  }

  function getOfflineStorageUsed() {
    return Object.values(offlineMaps.value).reduce(
      (sum, item) => sum + (item.status === 'ready' ? item.sizeMB : 0),
      0,
    )
  }

  let downloadTimer = null

  function downloadOfflineMap(key, sizeMB = 48) {
    if (downloadTimer) return
    offlineMaps.value[key] = { status: 'downloading', progress: 0, sizeMB: 0 }
    persist()

    downloadTimer = setInterval(() => {
      const current = offlineMaps.value[key]
      if (!current || current.status !== 'downloading') {
        clearInterval(downloadTimer)
        downloadTimer = null
        return
      }
      const next = Math.min(current.progress + 8, 100)
      offlineMaps.value[key] = {
        status: next >= 100 ? 'ready' : 'downloading',
        progress: next,
        sizeMB: next >= 100 ? sizeMB : Math.round((sizeMB * next) / 100),
      }
      persist()
      if (next >= 100) {
        clearInterval(downloadTimer)
        downloadTimer = null
      }
    }, 280)
  }

  function deleteOfflineMap(key) {
    if (downloadTimer) {
      clearInterval(downloadTimer)
      downloadTimer = null
    }
    delete offlineMaps.value[key]
    persist()
  }

  function setAppPref(key, value) {
    if (!(key in appPrefs.value)) return
    appPrefs.value[key] = value
    persist()
  }

  function toggleAppPref(key) {
    setAppPref(key, !appPrefs.value[key])
  }

  function clearCache() {
    cacheSizeMB.value = 0
    persist()
  }

  return {
    theme,
    darkMode,
    layers,
    location,
    dataPermissions,
    offlineMaps,
    appPrefs,
    cacheSizeMB,
    init,
    setTheme,
    toggleDarkMode,
    toggleLayer,
    setLocation,
    isLayerEnabled,
    setDataPermission,
    toggleDataPermission,
    resetDataPermissions,
    getOfflineMap,
    getOfflineStorageUsed,
    downloadOfflineMap,
    deleteOfflineMap,
    setAppPref,
    toggleAppPref,
    clearCache,
  }
})
