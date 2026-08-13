<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { PROVINCE_LIST } from '@/config/provinces'
import { usePrivateMapsStore } from '@/stores/privateMaps'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const router = useRouter()
const privateMapsStore = usePrivateMapsStore()

const publicMaps = computed(() => PROVINCE_LIST)
const privateMaps = computed(() => privateMapsStore.maps)
const totalCount = computed(() => publicMaps.value.length + privateMaps.value.length)

function goPublicMap(key) {
  router.push(`/main/map/${key}`)
}

function goPrivateMap(id) {
  router.push(`/main/map/custom/${id}`)
}

function goMapTab() {
  router.push('/main/map')
}

function formatDate(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('zh-CN')
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="地图库" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="summary-card">
        <p class="summary-title">共 {{ totalCount }} 张地图</p>
        <p class="summary-desc">公共 {{ publicMaps.length }} · 私有 {{ privateMaps.length }}</p>
        <button class="profile-primary-btn" @click="goMapTab">前往地图页管理</button>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">公共地图</h3>
        <div
          v-for="item in publicMaps"
          :key="item.key"
          class="profile-cell"
          @click="goPublicMap(item.key)"
        >
          <div class="cell-main">
            <span class="profile-cell-label">{{ item.name }}</span>
            <span class="profile-cell-desc">街道底图 + GeoServer WMS 图层</span>
          </div>
          <span class="profile-cell-arrow">›</span>
        </div>
      </div>

      <div class="profile-group">
        <h3 class="profile-group-title">私有专题地图</h3>
        <div v-if="!privateMaps.length" class="empty-block">
          <p>暂无私有地图</p>
          <button class="link-btn" @click="goMapTab">去创建专题图</button>
        </div>
        <div
          v-for="item in privateMaps"
          :key="item.id"
          class="profile-cell"
          @click="goPrivateMap(item.id)"
        >
          <div class="cell-main">
            <span class="profile-cell-label">{{ item.name }}</span>
            <span class="profile-cell-desc">
              {{ item.desc || '自定义中心与 WMS 配置' }} · {{ formatDate(item.createdAt) }}
            </span>
          </div>
          <span class="profile-cell-arrow">›</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.summary-card {
  margin: 12px 16px 0;
  padding: 16px;
  background: var(--card-bg);
  border-radius: 12px;
}

.summary-title {
  margin: 0 0 4px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.summary-desc {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--text-secondary);
}

.cell-main {
  flex: 1;
  min-width: 0;
}

.empty-block {
  padding: 24px 16px;
  text-align: center;
  color: var(--text-secondary);
  font-size: 14px;
}

.link-btn {
  margin-top: 8px;
  border: none;
  background: none;
  color: var(--theme-primary);
  font-size: 14px;
  cursor: pointer;
}
</style>
