import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { soilDataApi } from '@/api'

export const useSamplesStore = defineStore('samples', () => {
  const records = ref([])
  const total = ref(0)
  const summary = ref({
    totalCount: 0,
    adminCount: 0,
    soilTypeCount: 0,
    avgPh: null,
    avgOrganicMatter: null,
  })
  const soilTypeStats = ref([])
  const loading = ref(false)

  const count = computed(() => total.value || records.value.length)
  const provinceCount = computed(() => Number(summary.value.adminCount) || 0)
  const avgPh = computed(() => summary.value.avgPh ?? null)
  const avgOrganic = computed(() => summary.value.avgOrganicMatter ?? null)

  async function loadAll() {
    loading.value = true
    try {
      const [sumRes, statsRes, listRes] = await Promise.all([
        soilDataApi.summary(),
        soilDataApi.statBySoilType(),
        soilDataApi.query({ page: 1, size: 100 }),
      ])
      summary.value = sumRes.data || summary.value
      soilTypeStats.value = (statsRes.data || []).map((r) => ({
        label: r.label,
        value: Number(r.count || 0),
      }))
      const page = listRes.data?.page || listRes.data
      records.value = page?.records || []
      total.value = page?.total || records.value.length
    } catch (e) {
      console.error('加载采样数据失败:', e)
    } finally {
      loading.value = false
    }
  }

  async function addRecord(payload) {
    const body = {
      plotName: payload.name?.trim() || '',
      adminName: payload.province || '',
      longitude: Number(payload.lng),
      latitude: Number(payload.lat),
      ph: payload.ph != null ? Number(payload.ph) : null,
      organicMatter: payload.organic != null ? Number(payload.organic) : null,
      soilType: payload.soilType?.trim() || '',
      remark: payload.note?.trim() || '',
    }
    await soilDataApi.add(body)
    await loadAll()
  }

  async function removeRecord(id) {
    await soilDataApi.remove(id)
    await loadAll()
  }

  function getRecordById(id) {
    return records.value.find((item) => String(item.id) === String(id)) ?? null
  }

  function exportJson() {
    return JSON.stringify(records.value, null, 2)
  }

  function exportCsv() {
    const headers = ['名称', '行政区', '经度', '纬度', 'pH', '有机质', '土壤类型', '备注', '采样时间']
    const rows = records.value.map((item) => [
      item.plotName,
      item.adminName,
      item.longitude,
      item.latitude,
      item.ph,
      item.organicMatter,
      item.soilType,
      item.remark,
      item.createTime,
    ])
    return [headers, ...rows]
      .map((row) => row.map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`).join(','))
      .join('\n')
  }

  return {
    records,
    count,
    provinceCount,
    avgPh,
    avgOrganic,
    soilTypeStats,
    loading,
    loadAll,
    addRecord,
    removeRecord,
    getRecordById,
    exportJson,
    exportCsv,
  }
})
