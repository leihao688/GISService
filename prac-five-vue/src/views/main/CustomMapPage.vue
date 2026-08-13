<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { usePrivateMapsStore } from '@/stores/privateMaps'
import ProvinceMapView from './ProvinceMapView.vue'

const route = useRoute()
const router = useRouter()
const privateMapsStore = usePrivateMapsStore()

const mapConfig = computed(() => privateMapsStore.getMapById(route.params.id))

onMounted(() => {
  if (!mapConfig.value) {
    router.replace('/main/map')
  }
})
</script>

<template>
  <ProvinceMapView
    v-if="mapConfig"
    :title="mapConfig.name"
    :center="mapConfig.center"
    :zoom="mapConfig.zoom"
    :extent="mapConfig.extent"
    :wms="mapConfig.wms"
  />
</template>
