<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getProvinceConfig } from '@/config/provinces'
import ProvinceMapView from './ProvinceMapView.vue'

const route = useRoute()
const router = useRouter()

const provinceConfig = computed(() => getProvinceConfig(route.params.province))

onMounted(() => {
  if (!provinceConfig.value) {
    router.replace('/main/map')
  }
})
</script>

<template>
  <ProvinceMapView
    v-if="provinceConfig"
    :title="provinceConfig.name"
    :center="provinceConfig.center"
    :zoom="provinceConfig.zoom"
    :extent="provinceConfig.extent"
    :wms="provinceConfig.wms"
  />
</template>
