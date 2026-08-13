<script setup>
import { computed, onMounted } from 'vue'
import { useSamplesStore } from '@/stores/samples'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const samplesStore = useSamplesStore()

const maxSoilCount = computed(() => {
  const stats = samplesStore.soilTypeStats
  return stats.length ? Math.max(...stats.map((item) => item.value)) : 1
})

const recentRecords = computed(() => samplesStore.records.slice(0, 3))

onMounted(() => {
  samplesStore.loadAll()
})
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="数据分析" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="stat-grid">
        <div class="stat-card">
          <span class="stat-num">{{ samplesStore.count }}</span>
          <span class="stat-name">采样点</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ samplesStore.avgPh || '-' }}</span>
          <span class="stat-name">平均 pH</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ samplesStore.avgOrganic || '-' }}%</span>
          <span class="stat-name">平均有机质</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ samplesStore.provinceCount }}</span>
          <span class="stat-name">覆盖省份</span>
        </div>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">土壤类型分布</h3>
        <div v-if="!samplesStore.soilTypeStats.length" class="empty-block">暂无采样数据</div>
        <div v-else class="chart-list">
          <div
            v-for="item in samplesStore.soilTypeStats"
            :key="item.label"
            class="chart-row"
          >
            <span class="chart-label">{{ item.label }}</span>
            <div class="chart-bar-wrap">
              <div
                class="chart-bar"
                :style="{ width: `${(item.value / maxSoilCount) * 100}%` }"
              ></div>
            </div>
            <span class="chart-value">{{ item.value }}</span>
          </div>
        </div>
      </div>

      <div class="profile-group">
        <h3 class="profile-group-title">最近采样</h3>
        <div
          v-for="item in recentRecords"
          :key="item.id"
          class="profile-cell no-click"
        >
          <div class="cell-main">
            <span class="profile-cell-label">{{ item.plotName }}</span>
            <span class="profile-cell-desc">
              pH {{ item.ph ?? '-' }} · 有机质 {{ item.organicMatter ?? '-' }} · {{ item.soilType || '-' }}
            </span>
          </div>
        </div>
        <p v-if="!recentRecords.length" class="profile-tip">暂无记录，请先在「采样记录」中添加</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  padding: 12px 16px 0;
}

.stat-card {
  background: var(--card-bg);
  border-radius: 12px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-num {
  font-size: 22px;
  font-weight: 700;
  color: var(--theme-primary);
}

.stat-name {
  font-size: 12px;
  color: var(--text-secondary);
}

.chart-list {
  padding: 8px 16px 16px;
}

.chart-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.chart-label {
  width: 56px;
  font-size: 13px;
  color: var(--text-primary);
  flex-shrink: 0;
}

.chart-bar-wrap {
  flex: 1;
  height: 10px;
  background: var(--page-bg);
  border-radius: 5px;
  overflow: hidden;
}

.chart-bar {
  height: 100%;
  background: var(--theme-primary);
  border-radius: 5px;
  min-width: 4px;
  transition: width 0.3s;
}

.chart-value {
  width: 20px;
  text-align: right;
  font-size: 13px;
  color: var(--text-secondary);
}

.cell-main {
  flex: 1;
}

.empty-block {
  padding: 20px 16px;
  text-align: center;
  color: var(--text-secondary);
  font-size: 14px;
}
</style>
