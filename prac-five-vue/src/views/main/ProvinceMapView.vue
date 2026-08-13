<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import Map from 'ol/Map'
import View from 'ol/View'
import TileLayer from 'ol/layer/Tile'
import OSM from 'ol/source/OSM'
import XYZ from 'ol/source/XYZ'
import TileWMS from 'ol/source/TileWMS'
import { fromLonLat, transformExtent } from 'ol/proj'
import { useSettingsStore } from '@/stores/settings'
import PageBackHeader from '@/components/PageBackHeader.vue'
import 'ol/ol.css'

const props = defineProps({
  title: { type: String, required: true },
  center: { type: Array, required: true },
  zoom: { type: Number, default: 7 },
  extent: { type: Array, default: null },
  wms: {
    type: Object,
    default: null,
  },
})

const settingsStore = useSettingsStore()
const mapContainer = ref(null)

let map = null
let streetLayer = null
let satelliteLayer = null
let wmsLayer = null
let resizeObserver = null

function syncLayerVisibility() {
  if (!streetLayer) return
  streetLayer.setVisible(settingsStore.isLayerEnabled('street'))
  satelliteLayer.setVisible(settingsStore.isLayerEnabled('satellite'))
}

function getFitPadding() {
  const el = mapContainer.value
  if (!el) return [20, 20, 20, 20]

  const w = el.clientWidth
  const h = el.clientHeight
  const padX = Math.round(Math.min(48, Math.max(16, w * 0.06)))
  const padY = Math.round(Math.min(48, Math.max(16, h * 0.05)))

  return [padY, padX, padY, padX]
}

function fitToProvinceExtent() {
  if (!map || !props.extent) return

  map.getView().fit(transformExtent(props.extent, 'EPSG:4326', 'EPSG:3857'), {
    padding: getFitPadding(),
    duration: 0,
  })
}

onMounted(async () => {
  streetLayer = new TileLayer({
    source: new OSM(),
    visible: settingsStore.isLayerEnabled('street'),
  })

  satelliteLayer = new TileLayer({
    source: new XYZ({
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    }),
    visible: settingsStore.isLayerEnabled('satellite'),
  })

  const layers = [streetLayer, satelliteLayer]

  if (props.wms) {
    wmsLayer = new TileLayer({
      source: new TileWMS({
        url: props.wms.url,
        params: {
          LAYERS: props.wms.layers,
          TILED: true,
          VERSION: props.wms.version || '1.1.0',
        },
        serverType: 'geoserver',
      }),
    })
    layers.push(wmsLayer)
  }

  map = new Map({
    target: mapContainer.value,
    layers,
    view: new View({
      center: fromLonLat(props.center),
      zoom: props.zoom,
      minZoom: 5,
      maxZoom: 18,
    }),
    controls: [],
  })

  await nextTick()
  map.updateSize()
  fitToProvinceExtent()

  resizeObserver = new ResizeObserver(() => {
    map?.updateSize()
    fitToProvinceExtent()
  })
  resizeObserver.observe(mapContainer.value)
})

watch(
  () => ({ ...settingsStore.layers }),
  () => syncLayerVisibility(),
  { deep: true },
)

onUnmounted(() => {
  resizeObserver?.disconnect()
  map?.setTarget(undefined)
  map = null
})
</script>

<template>
  <div class="province-map-page">
    <PageBackHeader :title="`${title}地图`" fallback="/main/map" />

    <div ref="mapContainer" class="map-container"></div>
  </div>
</template>

<style scoped>
.province-map-page {
  position: fixed;
  inset: 0;
  display: flex;
  flex-direction: column;
  background: var(--page-bg);
  z-index: 200;
}

.map-container {
  flex: 1;
  width: 100%;
  min-height: 0;
}
</style>
