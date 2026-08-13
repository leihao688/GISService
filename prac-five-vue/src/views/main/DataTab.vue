<script setup>
import { onMounted, ref, reactive, watch, nextTick } from 'vue'
import { queryRecordApi, surveyApi } from '@/api'
import SelectDropdown from '@/components/SelectDropdown.vue'
import * as echarts from 'echarts'

// ===== 视图切换 =====
const activeView = ref('records')
const viewOptions = [
  { value: 'records', label: '查询记录' },
  { value: 'soil', label: '土壤信息管理' },
  { value: 'chart', label: '图表统计' },
]

// ===== 查询记录 =====
const records = ref([])
const loading = ref(false)
const toast = ref('')

function fmtArea(v) {
  if (v == null) return '-'
  const n = Number(v)
  if (isNaN(n)) return '-'
  if (n >= 10000) return (n / 10000).toFixed(2) + ' 万 km²'
  return n.toFixed(3) + ' km²'
}

function fmtDate(iso) {
  if (!iso) return '-'
  const d = new Date(iso)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function showToast(msg) {
  toast.value = msg
  setTimeout(() => (toast.value = ''), 2000)
}

async function loadRecords() {
  loading.value = true
  try {
    const res = await queryRecordApi.list()
    records.value = res.data || []
  } catch (e) {
    showToast(e.message || '加载失败')
  } finally {
    loading.value = false
  }
}

async function removeRecord(id) {
  if (!confirm('确定删除这条查询记录？')) return
  try {
    await queryRecordApi.remove(id)
    records.value = records.value.filter((r) => r.id !== id)
    showToast('已删除')
  } catch (e) {
    showToast(e.message || '删除失败')
  }
}

// ===== 土壤信息管理（trsh_part 学生管理系统风格） =====
const soilLoading = ref(false)
const soilData = reactive({
  list: [],
  total: 0,
  current: 1,
  pages: 0,
})
const soilSearch = reactive({
  provinceName: '',
  cityName: '',
  countyName: '',
  soilGroup: '',
})

// 详情弹窗
const detailModal = ref(false)
const detailItem = ref(null)

function openDetail(item) {
  detailItem.value = item
  detailModal.value = true
}

// 编辑弹窗
const editModal = ref(false)
const editForm = reactive({
  gid: null,
  landTypeName: '',
  provinceSoilGroup: '',
  provinceSoilSubgroup: '',
  organicMatter: '',
  totalNitrogen: '',
  availablePhosphorus: '',
  availablePotassium: '',
  ph2016: '',
  ph2008: '',
  ph1982: '',
  topsoilThickness: '',
  slope: '',
  elevation: '',
  irrigation: '',
  croppingSystem: '',
  remark: '',
})
const editSaving = ref(false)

function openEdit(item) {
  editForm.gid = item.gid
  editForm.landTypeName = item.landTypeName || ''
  editForm.provinceSoilGroup = item.provinceSoilGroup || ''
  editForm.provinceSoilSubgroup = item.provinceSoilSubgroup || ''
  editForm.organicMatter = item.organicMatter != null ? String(item.organicMatter) : ''
  editForm.totalNitrogen = item.totalNitrogen != null ? String(item.totalNitrogen) : ''
  editForm.availablePhosphorus = item.availablePhosphorus != null ? String(item.availablePhosphorus) : ''
  editForm.availablePotassium = item.availablePotassium != null ? String(item.availablePotassium) : ''
  editForm.ph2016 = item.ph2016 != null ? String(item.ph2016) : ''
  editForm.ph2008 = item.ph2008 != null ? String(item.ph2008) : ''
  editForm.ph1982 = item.ph1982 != null ? String(item.ph1982) : ''
  editForm.topsoilThickness = item.topsoilThickness != null ? String(item.topsoilThickness) : ''
  editForm.slope = item.slope != null ? String(item.slope) : ''
  editForm.elevation = item.elevation != null ? String(item.elevation) : ''
  editForm.irrigation = item.irrigation || ''
  editForm.croppingSystem = item.croppingSystem || ''
  editModal.value = true
}

async function saveEdit() {
  editSaving.value = true
  try {
    const data = { gid: editForm.gid }
    if (editForm.landTypeName) data.landTypeName = editForm.landTypeName
    if (editForm.provinceSoilGroup) data.provinceSoilGroup = editForm.provinceSoilGroup
    if (editForm.provinceSoilSubgroup) data.provinceSoilSubgroup = editForm.provinceSoilSubgroup
    if (editForm.organicMatter !== '') data.organicMatter = Number(editForm.organicMatter)
    if (editForm.totalNitrogen !== '') data.totalNitrogen = Number(editForm.totalNitrogen)
    if (editForm.availablePhosphorus !== '') data.availablePhosphorus = Number(editForm.availablePhosphorus)
    if (editForm.availablePotassium !== '') data.availablePotassium = Number(editForm.availablePotassium)
    if (editForm.ph2016 !== '') data.ph2016 = Number(editForm.ph2016)
    if (editForm.ph2008 !== '') data.ph2008 = Number(editForm.ph2008)
    if (editForm.ph1982 !== '') data.ph1982 = Number(editForm.ph1982)
    if (editForm.topsoilThickness !== '') data.topsoilThickness = Number(editForm.topsoilThickness)
    if (editForm.slope !== '') data.slope = Number(editForm.slope)
    if (editForm.elevation !== '') data.elevation = Number(editForm.elevation)
    if (editForm.irrigation) data.irrigation = editForm.irrigation
    if (editForm.croppingSystem) data.croppingSystem = editForm.croppingSystem

    await surveyApi.update(data)
    showToast('保存成功')
    editModal.value = false
    // 刷新当前页数据
    loadSoilData(soilData.current)
  } catch (e) {
    showToast(e.message || '保存失败')
  } finally {
    editSaving.value = false
  }
}

// 加载土壤普查数据列表
async function loadSoilData(page = 1) {
  soilLoading.value = true
  try {
    const params = { page, size: 10 }
    if (soilSearch.provinceName) params.provinceName = soilSearch.provinceName
    if (soilSearch.cityName) params.cityName = soilSearch.cityName
    if (soilSearch.countyName) params.countyName = soilSearch.countyName
    if (soilSearch.soilGroup) params.soilGroup = soilSearch.soilGroup

    const res = await surveyApi.query(params)
    // 后端返回 { page: { records, total, current, pages }, totalArea }
    const pageData = res.data?.page || res.data
    soilData.list = pageData.records || []
    soilData.total = pageData.total || 0
    soilData.current = pageData.current || 1
    soilData.pages = pageData.pages || 0
  } catch (e) {
    showToast(e.message || '加载失败')
  } finally {
    soilLoading.value = false
  }
}

function searchSoil() {
  loadSoilData(1)
}

function resetSoilSearch() {
  Object.assign(soilSearch, { provinceName: '', cityName: '', countyName: '', soilGroup: '' })
  loadSoilData(1)
}

// 切换视图时加载数据
watch(activeView, (val) => {
  if (val === 'records') {
    loadRecords()
  } else if (val === 'soil') {
    loadSoilData(1)
  } else if (val === 'chart') {
    nextTick(async () => {
      await loadChartData(activeChart.value)
      renderChart()
    })
  }
})

onMounted(() => {
  loadRecords()
})

// ===== Echarts 统计图表 =====
const chartRef = ref(null)
let chartInstance = null
const activeChart = ref('soilGroup')
const chartLoading = ref(false)
const chartError = ref('')
const chartDataCache = reactive({
  soilGroup: [],
  nutrient: [],
  phRange: [],
  acidification: [],
})

const chartTabs = [
  { key: 'soilGroup', label: '土类分布' },
  { key: 'nutrient', label: '养分均值' },
  { key: 'phRange', label: 'pH分布' },
  { key: 'acidification', label: '酸化分析' },
]

async function loadChartData(key) {
  if (chartDataCache[key] && chartDataCache[key].length) return
  chartLoading.value = true
  chartError.value = ''
  try {
    let res
    if (key === 'soilGroup') {
      res = await surveyApi.statBySoilGroup()
    } else if (key === 'nutrient') {
      res = await surveyApi.statNutrientAvg()
    } else if (key === 'phRange') {
      res = await surveyApi.statPhFine()
    } else if (key === 'acidification') {
      res = await surveyApi.statPhFine()
    }
    chartDataCache[key] = res?.data || []
  } catch (e) {
    chartError.value = e.message || '加载失败'
  } finally {
    chartLoading.value = false
  }
}

async function switchChart(key) {
  activeChart.value = key
  await loadChartData(key)
  renderChart()
}

function renderChart() {
  if (!chartRef.value) return
  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }

  let option = {}
  switch (activeChart.value) {
    case 'soilGroup':
      option = getSoilGroupChartOption()
      break
    case 'nutrient':
      option = getNutrientChartOption()
      break
    case 'phRange':
      option = getPhRangeChartOption()
      break
    case 'acidification':
      option = getAcidificationChartOption()
      break
  }

  chartInstance.setOption(option, true)
}

function getSoilGroupChartOption() {
  const rows = chartDataCache.soilGroup || []
  const data = rows.map((r) => ({ name: r.label || '未分类', value: Number(r.count || 0) }))

  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: '5%', left: 'center', textStyle: { fontSize: 11 } },
    series: [{
      name: '土类分布',
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      label: {
        show: true,
        position: 'outside',
        formatter: '{b}\n{d}%',
        fontSize: 11,
        color: '#555'
      },
      labelLine: { show: true, length: 10, length2: 15, smooth: true },
      emphasis: {
        label: { show: true, fontSize: 13, fontWeight: 'bold' },
        itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.2)' }
      },
      data
    }]
  }
}

function getNutrientChartOption() {
  const rows = chartDataCache.nutrient || []
  const names = rows.map((r) => r.label)
  const values = rows.map((r) => Number(r.value || 0))

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: names, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value' },
    series: [{
      name: '养分均值',
      type: 'bar',
      data: values,
      itemStyle: { color: '#2d8a45' },
      label: { show: true, position: 'top' }
    }]
  }
}

// pH 细粒度标签 → 酸化程度标签 + 配色
const ACID_FINE_META = {
  '<4.5':     { label: '重度酸化(<4.5)',    color: '#ff4d4f' },
  '4.5-4.7':  { label: '重度酸化(4.5-4.7)', color: '#ff5a3c' },
  '4.7-4.9':  { label: '中度酸化(4.7-4.9)', color: '#ff7a45' },
  '4.9-5.1':  { label: '中度酸化(4.9-5.1)', color: '#ff9344' },
  '5.1-5.3':  { label: '轻度酸化(5.1-5.3)', color: '#ffa940' },
  '5.3-5.5':  { label: '轻度酸化(5.3-5.5)', color: '#ffc53d' },
  '>=5.5':    { label: '正常(≥5.5)',        color: '#52c41a' },
}

function getPhRangeChartOption() {
  const rows = chartDataCache.phRange || []
  const labels = rows.map((r) => r.label)
  const values = rows.map((r) => Number(r.count || 0))

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: labels, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value', name: '图斑数' },
    series: [{
      name: 'pH分布',
      type: 'line',
      smooth: true,
      data: values,
      itemStyle: { color: '#ff6b6b' },
      areaStyle: { color: 'rgba(255, 107, 107, 0.3)' },
      label: { show: true, position: 'top' }
    }]
  }
}

function getAcidificationChartOption() {
  const rows = chartDataCache.acidification || []
  const mapped = rows.map((r) => {
    const meta = ACID_FINE_META[r.label] || { label: r.label, color: '#999' }
    return { label: meta.label, value: Number(r.count || 0), color: meta.color }
  })
  const total = mapped.reduce((a, b) => a + b.value, 0)

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: mapped.map((m) => m.label), axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value', name: '图斑数' },
    series: [{
      name: '酸化程度',
      type: 'bar',
      data: mapped.map((m) => ({
        value: m.value,
        itemStyle: { color: m.color }
      })),
      label: {
        show: true,
        position: 'top',
        formatter: (params) => {
          if (!total) return '0%'
          return `${((params.value / total) * 100).toFixed(1)}%`
        }
      },
      barWidth: '40%'
    }]
  }
}

function handleResize() {
  if (chartInstance) chartInstance.resize()
}
</script>

<template>
  <div class="data-center">
    <div class="dc-header">
      <h1>数据中心</h1>
      <SelectDropdown
        v-model="activeView"
        :options="viewOptions"
      />
    </div>

    <!-- ===== 查询记录视图 ===== -->
    <template v-if="activeView === 'records'">
      <p class="dc-subtitle">查询记录 · 共 {{ records.length }} 条</p>

      <div class="dc-list" v-if="records.length">
        <div v-for="record in records" :key="record.id" class="record-card">
          <div class="record-main">
            <div class="record-title">{{ record.recordName }}</div>
            <div class="record-meta">
              <span class="tag">{{ record.sourceText }}</span>
              <span class="count">{{ record.resultCount ?? 0 }} 条结果</span>
              <span class="area">{{ fmtArea(record.totalArea) }}</span>
            </div>
            <div class="record-time">{{ fmtDate(record.createdAt) }}</div>
          </div>
          <button class="record-delete" @click="removeRecord(record.id)" title="删除">✕</button>
        </div>
      </div>

      <div v-else-if="!loading" class="dc-empty">
        <div class="empty-icon">📂</div>
        <div class="empty-title">暂无查询记录</div>
        <div class="empty-desc">在地图页查询并保存后，这里会显示记录</div>
      </div>

      <div v-if="loading" class="dc-loading">加载中…</div>
    </template>

    <!-- ===== 土壤信息管理视图（CRUD表格） ===== -->
    <template v-else-if="activeView === 'soil'">
      <p class="dc-subtitle">土壤信息管理 · 共 {{ soilData.total }} 条</p>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <input v-model="soilSearch.provinceName" placeholder="省份" @keyup.enter="searchSoil" />
        <input v-model="soilSearch.cityName" placeholder="城市" @keyup.enter="searchSoil" />
        <input v-model="soilSearch.countyName" placeholder="区县" @keyup.enter="searchSoil" />
        <input v-model="soilSearch.soilGroup" placeholder="土类" @keyup.enter="searchSoil" />
        <button class="btn-search" @click="searchSoil">搜索</button>
        <button class="btn-reset" @click="resetSoilSearch">重置</button>
      </div>

      <!-- 数据表格 -->
      <div class="table-wrap" v-if="soilData.list.length">
        <table class="data-table">
          <thead>
            <tr>
              <th>省份</th>
              <th>城市</th>
              <th>区县</th>
              <th>土类</th>
              <th>亚类</th>
              <th>pH值(2016)</th>
              <th>面积(km²)</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in soilData.list" :key="item.gid">
              <td>{{ item.provinceName || '-' }}</td>
              <td>{{ item.cityName || '-' }}</td>
              <td>{{ item.countyName || '-' }}</td>
              <td><span class="tag-soil">{{ item.provinceSoilGroup || '-' }}</span></td>
              <td>{{ item.provinceSoilSubgroup || '-' }}</td>
              <td>{{ item.ph2016 ?? '-' }}</td>
              <td>{{ fmtArea(item.fArea ?? item.adjustedArea2016 ?? item.unitArea) }}</td>
              <td class="td-actions">
                <button class="btn-action btn-edit" @click="openEdit(item)">编辑</button>
                <button class="btn-action btn-view" @click="openDetail(item)">查看</button>
                <button class="btn-action btn-del" @click="showToast('删除功能开发中')">删除</button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- 分页 -->
        <div class="pager">
          <button :disabled="soilData.current <= 1" @click="loadSoilData(soilData.current - 1)">上一页</button>
          <span class="pager-info">{{ soilData.current }} / {{ soilData.pages || 1 }}</span>
          <button :disabled="soilData.current >= soilData.pages" @click="loadSoilData(soilData.current + 1)">下一页</button>
        </div>
      </div>

      <div v-else-if="!soilLoading" class="dc-empty">
        <div class="empty-icon">🌱</div>
        <div class="empty-title">暂无数据</div>
        <div class="empty-desc">调整搜索条件或添加新数据</div>
      </div>

      <div v-if="soilLoading" class="dc-loading">加载中…</div>
    </template>

    <!-- ===== 图表统计视图 ===== -->
    <template v-else-if="activeView === 'chart'">
      <p class="dc-subtitle">图表统计</p>

      <!-- Echarts 统计图表 -->
      <div class="chart-section">
        <div class="chart-header">
          <span class="chart-title">📊 数据统计</span>
          <div class="chart-tabs">
            <button
              v-for="tab in chartTabs"
              :key="tab.key"
              :class="['chart-tab-btn', { active: activeChart === tab.key }]"
              @click="switchChart(tab.key)"
            >
              {{ tab.label }}
            </button>
          </div>
        </div>
        <div ref="chartRef" class="chart-container"></div>
        <div v-if="chartLoading" class="chart-status">加载中…</div>
        <div v-else-if="chartError" class="chart-status error">{{ chartError }}</div>
        <div v-else-if="!chartDataCache[activeChart]?.length" class="chart-status">暂无数据</div>
      </div>
    </template>

    <!-- 详情弹窗 -->
    <Transition name="fade">
      <div v-if="detailModal && detailItem" class="modal-overlay" @click.self="detailModal = false">
        <div class="modal-box">
          <div class="modal-header">
            <span>土壤普查地块详情</span>
            <button class="modal-close" @click="detailModal = false">✕</button>
          </div>
          <div class="modal-body">
            <div class="detail-grid">
              <div class="detail-item"><label>省份</label><span>{{ detailItem.provinceName }}</span></div>
              <div class="detail-item"><label>城市</label><span>{{ detailItem.cityName }}</span></div>
              <div class="detail-item"><label>区县</label><span>{{ detailItem.countyName }}</span></div>
              <div class="detail-item"><label>乡镇</label><span>{{ detailItem.townName || '-' }}</span></div>
              <div class="detail-item"><label>土类</label><span>{{ detailItem.provinceSoilGroup }}</span></div>
              <div class="detail-item"><label>亚类</label><span>{{ detailItem.provinceSoilSubgroup || '-' }}</span></div>
              <div class="detail-item"><label>地类</label><span>{{ detailItem.landTypeName || '-' }}</span></div>
              <div class="detail-item"><label>质地</label><span>{{ detailItem.textureIntl || '-' }}</span></div>

              <div class="detail-item full" style="margin-top:8px;padding-top:8px;border-top:1px solid #f0f0f0;font-weight:600;color:#2d8a45;">养分指标</div>

              <div class="detail-item"><label>pH(2016)</label><span>{{ detailItem.ph2016 ?? '-' }}</span></div>
              <div class="detail-item"><label>pH(2008)</label><span>{{ detailItem.ph2008 ?? '-' }}</span></div>
              <div class="detail-item"><label>pH(1982)</label><span>{{ detailItem.ph1982 ?? '-' }}</span></div>
              <div class="detail-item"><label>pH变化(82-16)</label><span>{{ detailItem.phChange8216 ?? '-' }}</span></div>
              <div class="detail-item"><label>有机质(g/kg)</label><span>{{ detailItem.organicMatter ?? '-' }}</span></div>
              <div class="detail-item"><label>全氮(g/kg)</label><span>{{ detailItem.totalNitrogen ?? '-' }}</span></div>
              <div class="detail-item"><label>有效磷(mg/kg)</label><span>{{ detailItem.availablePhosphorus ?? '-' }}</span></div>
              <div class="detail-item"><label>速效钾(mg/kg)</label><span>{{ detailItem.availablePotassium ?? '-' }}</span></div>
              <div class="detail-item"><label>CEC</label><span>{{ detailItem.cec ?? '-' }}</span></div>
              <div class="detail-item"><label>酸化分区</label><span>{{ detailItem.acidZone || '-' }}</span></div>

              <div class="detail-item full" style="margin-top:8px;padding-top:8px;border-top:1px solid #f0f0f0;font-weight:600;color:#2d8a45;">物理与地形</div>

              <div class="detail-item"><label>耕层厚度(cm)</label><span>{{ detailItem.topsoilThickness ?? '-' }}</span></div>
              <div class="detail-item"><label>容重</label><span>{{ detailItem.bulkDensity ?? '-' }}</span></div>
              <div class="detail-item"><label>坡度(°)</label><span>{{ detailItem.slope ?? '-' }}</span></div>
              <div class="detail-item"><label>海拔(m)</label><span>{{ detailItem.elevation ?? '-' }}</span></div>
              <div class="detail-item"><label>地貌</label><span>{{ detailItem.landform || '-' }}</span></div>
              <div class="detail-item"><label>气候带</label><span>{{ detailItem.climateZone || '-' }}</span></div>

              <div class="detail-item full" style="margin-top:8px;padding-top:8px;border-top:1px solid #f0f0f0;font-weight:600;color:#2d8a45;">面积与生产</div>

              <div class="detail-item"><label>图斑面积(km²)</label><span>{{ fmtArea(detailItem.fArea) }}</span></div>
              <div class="detail-item"><label>平差面积(km²)</label><span>{{ fmtArea(detailItem.adjustedArea2016) }}</span></div>
              <div class="detail-item"><label>灌溉条件</label><span>{{ detailItem.irrigation || '-' }}</span></div>
              <div class="detail-item"><label>熟制</label><span>{{ detailItem.croppingSystem || '-' }}</span></div>
              <div class="detail-item"><label>石灰分区</label><span>{{ detailItem.limeZone || '-' }}</span></div>
              <div class="detail-item full"><label>中心点坐标</label><span v-if="detailItem.centerLng != null">{{ Number(detailItem.centerLng).toFixed(5) }}, {{ Number(detailItem.centerLat).toFixed(5) }}</span><span v-else>-</span></div>
            </div>
          </div>
        </div>
      </div>
    </Transition>

    <!-- 编辑弹窗 -->
    <Transition name="fade">
      <div v-if="editModal" class="modal-overlay" @click.self="editModal = false">
        <div class="modal-box modal-edit">
          <div class="modal-header">
            <span>编辑土壤普查数据</span>
            <button class="modal-close" @click="editModal = false">✕</button>
          </div>
          <div class="modal-body edit-body">
            <div class="form-section">
              <div class="section-title">基本信息</div>
              <div class="form-row">
                <label>地类名称</label>
                <input v-model="editForm.landTypeName" placeholder="如：水田/旱地" />
              </div>
              <div class="form-row">
                <label>土类</label>
                <input v-model="editForm.provinceSoilGroup" placeholder="如：红壤" />
              </div>
              <div class="form-row">
                <label>亚类</label>
                <input v-model="editForm.provinceSoilSubgroup" placeholder="如：红壤性土" />
              </div>
            </div>

            <div class="form-section">
              <div class="section-title">pH 值</div>
              <div class="form-row form-3col">
                <label>pH(2016)</label>
                <input type="number" step="0.1" v-model="editForm.ph2016" />
              </div>
              <div class="form-row form-3col">
                <label>pH(2008)</label>
                <input type="number" step="0.1" v-model="editForm.ph2008" />
              </div>
              <div class="form-row form-3col">
                <label>pH(1982)</label>
                <input type="number" step="0.1" v-model="editForm.ph1982" />
              </div>
            </div>

            <div class="form-section">
              <div class="section-title">养分指标</div>
              <div class="form-row form-2col">
                <label>有机质(g/kg)</label>
                <input type="number" step="0.01" v-model="editForm.organicMatter" />
              </div>
              <div class="form-row form-2col">
                <label>全氮(g/kg)</label>
                <input type="number" step="0.001" v-model="editForm.totalNitrogen" />
              </div>
              <div class="form-row form-2col">
                <label>有效磷(mg/kg)</label>
                <input type="number" step="0.1" v-model="editForm.availablePhosphorus" />
              </div>
              <div class="form-row form-2col">
                <label>速效钾(mg/kg)</label>
                <input type="number" step="0.1" v-model="editForm.availablePotassium" />
              </div>
            </div>

            <div class="form-section">
              <div class="section-title">物理与生产</div>
              <div class="form-row form-3col">
                <label>耕层厚度(cm)</label>
                <input type="number" step="1" v-model="editForm.topsoilThickness" />
              </div>
              <div class="form-row form-3col">
                <label>坡度(°)</label>
                <input type="number" step="0.1" v-model="editForm.slope" />
              </div>
              <div class="form-row form-3col">
                <label>海拔(m)</label>
                <input type="number" step="1" v-model="editForm.elevation" />
              </div>
              <div class="form-row">
                <label>灌溉条件</label>
                <input v-model="editForm.irrigation" placeholder="如：有灌溉/无灌溉" />
              </div>
              <div class="form-row">
                <label>熟制</label>
                <input v-model="editForm.croppingSystem" placeholder="如：一年两熟" />
              </div>
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn-cancel" @click="editModal = false">取消</button>
            <button class="btn-save" :disabled="editSaving" @click="saveEdit">{{ editSaving ? '保存中...' : '保存' }}</button>
          </div>
        </div>
      </div>
    </Transition>

    <div v-if="toast" class="data-toast">{{ toast }}</div>
  </div>
</template>

<style scoped>
.data-center {
  min-height: 100%;
  background: #f7faf6;
  padding: 20px 16px calc(20px + 56px);
  box-sizing: border-box;
}

.dc-header {
  margin-bottom: 16px;
}
.dc-header h1 {
  margin: 0 0 8px;
  font-size: 22px;
  color: #2c3e2d;
}
.dc-subtitle {
  margin: 0 0 12px;
  font-size: 13px;
  color: #888;
}

/* ===== 查询记录 ===== */
.dc-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.record-card {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  background: #fff;
  border-radius: 14px;
  padding: 14px 16px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.04);
  transition: all 0.2s;
}
.record-card:active {
  transform: scale(0.99);
}

.record-main {
  flex: 1;
  min-width: 0;
}
.record-title {
  font-size: 15px;
  font-weight: 600;
  color: #2c3e2d;
  margin-bottom: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.record-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}
.record-meta span {
  font-size: 12px;
  padding: 3px 8px;
  border-radius: 6px;
  background: #f0f7f0;
  color: #2d8a45;
}
.record-meta .count { background: #e8f5e9; }
.record-meta .area { background: #fff8e1; color: #c79100; }
.record-time { font-size: 12px; color: #aaa; }

.record-delete {
  width: 32px; height: 32px;
  border: none; border-radius: 50%;
  background: #ffe8e8; color: #e74c3c;
  font-size: 14px; cursor: pointer;
  flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}

.dc-empty {
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  padding: 80px 24px; text-align: center;
}
.empty-icon { font-size: 56px; margin-bottom: 12px; }
.empty-title { font-size: 16px; font-weight: 600; color: #333; margin-bottom: 4px; }
.empty-desc { font-size: 13px; color: #999; }

.dc-loading { text-align: center; padding: 20px; color: #888; font-size: 14px; }

/* ===== 统计图表 ===== */
.chart-section {
  background: #fff;
  border-radius: 14px;
  padding: 16px;
  margin-bottom: 16px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.04);
}
.chart-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 8px;
}
.chart-title {
  font-size: 15px;
  font-weight: 600;
  color: #2c3e2d;
}
.chart-tabs {
  display: flex;
  gap: 6px;
}
.chart-tab-btn {
  padding: 5px 12px;
  border: 1px solid #d0d0d0;
  border-radius: 14px;
  background: #fff;
  color: #555;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}
.chart-tab-btn:hover {
  border-color: #2d8a45;
  color: #2d8a45;
}
.chart-tab-btn.active {
  background: #2d8a45;
  border-color: #2d8a45;
  color: #fff;
}
.chart-container {
  width: 100%;
  height: 280px;
  background: #fafafa;
  border-radius: 8px;
}

/* ===== 土壤信息管理 - 搜索栏 ===== */
.search-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}
.search-bar input {
  flex: 1;
  min-width: 120px;
  height: 36px;
  padding: 0 10px;
  border: 1.5px solid #e8f0e8;
  border-radius: 8px;
  background: #fff;
  font-size: 13px;
  color: #333;
  box-sizing: border-box;
}
.search-bar input:focus {
  outline: none;
  border-color: #4caf50;
  box-shadow: 0 0 0 3px rgba(76,175,80,0.1);
}
.btn-search {
  padding: 0 16px;
  height: 36px;
  border: none;
  border-radius: 8px;
  background: #4caf50;
  color: #fff;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
}
.btn-reset {
  padding: 0 16px;
  height: 36px;
  border: 1.5px solid #ddd;
  border-radius: 8px;
  background: #fff;
  color: #666;
  font-size: 13px;
  cursor: pointer;
}

/* ===== 土壤信息管理 - 表格 ===== */
.table-wrap {
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 10px rgba(0,0,0,0.04);
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.data-table thead {
  background: #f5f9f5;
}
.data-table th {
  padding: 10px 8px;
  text-align: left;
  font-weight: 600;
  color: #555;
  font-size: 12px;
  white-space: nowrap;
  border-bottom: 1.5px solid #e8f0e8;
}
.data-table td {
  padding: 10px 8px;
  border-bottom: 1px solid #f0f0f0;
  color: #333;
  vertical-align: middle;
}
.data-table tbody tr:hover {
  background: #fafdfa;
}
.data-table tbody tr:last-child td {
  border-bottom: none;
}
.td-code {
  font-family: monospace;
  font-size: 12px;
  color: #2d8a45;
  font-weight: 500;
}
.tag-soil {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  background: #e8f5e9;
  color: #2d8a45;
  font-size: 12px;
}
.td-actions {
  white-space: nowrap;
}
.btn-action {
  padding: 4px 10px;
  border: none;
  border-radius: 6px;
  font-size: 12px;
  cursor: pointer;
  margin-right: 4px;
}
.btn-view {
  background: #e3f2fd;
  color: #1976d2;
}
.btn-del {
  background: #ffebee;
  color: #e53935;
}

/* 分页 */
.pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 12px;
  border-top: 1px solid #f0f0f0;
}
.pager button {
  padding: 6px 14px;
  border: 1.5px solid #e0e0e0;
  border-radius: 8px;
  background: #fff;
  font-size: 13px;
  color: #555;
  cursor: pointer;
}
.pager button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
.pager-info {
  font-size: 13px;
  color: #888;
}

/* ===== 详情弹窗 ===== */
.modal-overlay {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0,0,0,0.45);
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}
.modal-box {
  width: 100%;
  max-width: 480px;
  max-height: 85vh;
  background: #fff;
  border-radius: 16px;
  overflow-y: auto;
  box-shadow: 0 12px 40px rgba(0,0,0,0.18);
}
.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 16px;
  font-weight: 600;
  color: #2c3e2d;
}
.modal-close {
  width: 28px; height: 28px;
  border: none; border-radius: 50%;
  background: #f5f5f5; color: #999;
  font-size: 14px; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.modal-body {
  padding: 16px 18px;
}
.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.detail-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.detail-item.full {
  grid-column: 1 / -1;
}
.detail-item label {
  font-size: 11px;
  color: #aaa;
  font-weight: 500;
}
.detail-item span {
  font-size: 14px;
  color: #333;
  font-weight: 500;
}

/* Toast */
.data-toast {
  position: fixed;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(0,0,0,0.75);
  color: #fff;
  padding: 10px 20px;
  border-radius: 8px;
  font-size: 14px;
  z-index: 2000;
}

/* 过渡动画 */
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* ===== 编辑按钮 ===== */
.btn-edit {
  background: #2d8a45;
  color: #fff;
}
.btn-edit:hover { background: #247039; }

/* ===== 编辑弹窗 ===== */
.modal-edit {
  max-height: 85vh;
  display: flex;
  flex-direction: column;
}
.modal-edit .modal-body {
  overflow-y: auto;
  padding: 16px;
  -webkit-overflow-scrolling: touch;
}
.edit-body {
  padding: 0 !important;
}
.form-section {
  margin-bottom: 14px;
  background: #f9fafb;
  border-radius: 10px;
  padding: 12px;
}
.section-title {
  font-size: 13px;
  font-weight: 600;
  color: #2d8a45;
  margin-bottom: 10px;
  padding-bottom: 6px;
  border-bottom: 1px solid #e8f0ea;
}
.form-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.form-row:last-child { margin-bottom: 0; }
.form-row label {
  width: 90px;
  flex-shrink: 0;
  font-size: 13px;
  color: #666;
  text-align: right;
}
.form-row input {
  flex: 1;
  padding: 7px 10px;
  border: 1px solid #ddd;
  border-radius: 7px;
  font-size: 13px;
  outline: none;
  transition: border-color 0.2s;
}
.form-row input:focus {
  border-color: #2d8a45;
  box-shadow: 0 0 0 2px rgba(45,138,69,0.1);
}
.form-3col label { width: 70px; }
.form-2col label { width: 100px; }
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 14px 18px;
  border-top: 1px solid #eee;
  background: #fafafa;
  border-radius: 0 0 16px 16px;
}
.btn-cancel {
  padding: 8px 20px;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: #fff;
  font-size: 14px;
  cursor: pointer;
  color: #666;
}
.btn-cancel:active { background: #f5f5f5; }
.btn-save {
  padding: 8px 22px;
  border: none;
  border-radius: 8px;
  background: #2d8a45;
  color: #fff;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
}
.btn-save:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.btn-save:not(:disabled):active { background: #247039; }
</style>
