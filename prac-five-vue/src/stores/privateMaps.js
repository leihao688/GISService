import { ref } from 'vue'
import { defineStore } from 'pinia'

const STORAGE_KEY = 'soil-webgis-private-maps'

function loadMaps() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

function generateId() {
  return `pm_${Date.now()}_${Math.floor(Math.random() * 1000)}`
}

export const usePrivateMapsStore = defineStore('privateMaps', () => {
  const maps = ref(loadMaps())

  function persist() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(maps.value))
  }

  function addMap(payload) {
    const item = {
      id: generateId(),
      name: payload.name.trim(),
      desc: payload.desc?.trim() || '',
      center: [Number(payload.centerLng), Number(payload.centerLat)],
      zoom: Number(payload.zoom) || 7.5,
      extent: payload.extent || null,
      wms: payload.wmsUrl?.trim()
        ? {
            url: payload.wmsUrl.trim(),
            layers: payload.wmsLayer?.trim() || '',
            version: payload.wmsVersion?.trim() || '1.1.0',
          }
        : null,
      createdAt: new Date().toISOString(),
    }
    maps.value.unshift(item)
    persist()
    return item
  }

  function getMapById(id) {
    return maps.value.find((item) => item.id === id) ?? null
  }

  function removeMap(id) {
    maps.value = maps.value.filter((item) => item.id !== id)
    persist()
  }

  function updateMap(id, payload) {
    const index = maps.value.findIndex((item) => item.id === id)
    if (index === -1) return null
    const updated = {
      ...maps.value[index],
      name: payload.name.trim(),
      desc: payload.desc?.trim() || '',
      center: [Number(payload.centerLng), Number(payload.centerLat)],
      zoom: Number(payload.zoom) || 7.5,
      wms: payload.wmsUrl?.trim()
        ? {
            url: payload.wmsUrl.trim(),
            layers: payload.wmsLayer?.trim() || '',
            version: payload.wmsVersion?.trim() || '1.1.0',
          }
        : null,
      updatedAt: new Date().toISOString(),
    }
    maps.value.splice(index, 1, updated)
    persist()
    return updated
  }

  return {
    maps,
    addMap,
    getMapById,
    removeMap,
    updateMap,
  }
})
