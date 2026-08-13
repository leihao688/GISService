<script setup>
import { onMounted, reactive, ref } from 'vue'
import { PROVINCE_LIST } from '@/config/provinces'
import { useSamplesStore } from '@/stores/samples'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const samplesStore = useSamplesStore()
const showForm = ref(false)
const toast = ref('')
const saving = ref(false)

const form = reactive({
  name: '',
  province: 'fujian',
  lng: '118.3',
  lat: '26.1',
  ph: '6.5',
  organic: '2.0',
  soilType: '红壤',
  note: '',
})

function resetForm() {
  form.name = ''
  form.province = 'fujian'
  form.lng = '118.3'
  form.lat = '26.1'
  form.ph = '6.5'
  form.organic = '2.0'
  form.soilType = '红壤'
  form.note = ''
}

function formatDate(iso) {
  if (!iso) return '-'
  return new Date(iso).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function getProvinceName(key) {
  return PROVINCE_LIST.find((item) => item.key === key)?.name || key
}

async function handleAdd() {
  if (!form.name.trim()) {
    showToast('请填写采样点名称')
    return
  }
  saving.value = true
  try {
    await samplesStore.addRecord(form)
    showForm.value = false
    resetForm()
    showToast('采样记录已保存')
  } catch (e) {
    showToast(e.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function handleDelete(item) {
  if (!window.confirm(`确定删除「${item.plotName}」？`)) return
  try {
    await samplesStore.removeRecord(item.id)
    showToast('已删除')
  } catch (e) {
    showToast(e.message || '删除失败')
  }
}

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2000)
}

onMounted(() => {
  samplesStore.loadAll()
})
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="采样记录" fallback="/main/profile" />

    <div class="profile-sub-body">
      <button class="profile-primary-btn" @click="showForm = true">新增采样记录</button>

      <div class="profile-group">
        <h3 class="profile-group-title">全部记录（{{ samplesStore.count }}）</h3>
        <div v-if="samplesStore.loading" class="empty-block">加载中…</div>
        <div v-else-if="!samplesStore.records.length" class="empty-block">暂无采样记录</div>
        <div v-for="item in samplesStore.records" :key="item.id" class="record-item">
          <div class="record-head">
            <h4>{{ item.plotName }}</h4>
            <button class="delete-btn" @click="handleDelete(item)">删除</button>
          </div>
          <p class="record-meta">
            {{ item.adminName || '-' }} · {{ Number(item.longitude ?? 0).toFixed(4) }}, {{ Number(item.latitude ?? 0).toFixed(4) }}
          </p>
          <p class="record-data">
            pH {{ item.ph ?? '-' }} · 有机质 {{ item.organicMatter ?? '-' }} · {{ item.soilType || '-' }}
          </p>
          <p v-if="item.remark" class="record-note">{{ item.remark }}</p>
          <p class="record-time">{{ formatDate(item.createTime) }}</p>
        </div>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="showForm" class="modal-overlay" @click.self="showForm = false">
        <div class="modal-sheet">
          <h3>新增采样记录</h3>
          <label>名称<input v-model="form.name" placeholder="采样点名称" /></label>
          <label>省份<input v-model="form.province" placeholder="行政区名称" /></label>
          <div class="row-2">
            <label>经度<input v-model="form.lng" type="number" step="0.0001" /></label>
            <label>纬度<input v-model="form.lat" type="number" step="0.0001" /></label>
          </div>
          <div class="row-2">
            <label>pH<input v-model="form.ph" type="number" step="0.1" /></label>
            <label>有机质<input v-model="form.organic" type="number" step="0.1" /></label>
          </div>
          <label>土壤类型<input v-model="form.soilType" /></label>
          <label>备注<input v-model="form.note" placeholder="可选" /></label>
          <div class="modal-actions">
            <button class="btn-cancel" @click="showForm = false">取消</button>
            <button class="btn-confirm" :disabled="saving" @click="handleAdd">{{ saving ? '保存中…' : '保存' }}</button>
          </div>
        </div>
      </div>
      <div v-if="toast" class="page-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.record-item {
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
}

.record-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.record-head h4 {
  margin: 0;
  font-size: 15px;
  color: var(--text-primary);
}

.delete-btn {
  border: none;
  background: none;
  color: #e74c3c;
  font-size: 13px;
  cursor: pointer;
}

.record-meta,
.record-data,
.record-note,
.record-time {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.record-note {
  color: var(--text-primary);
}

.empty-block {
  padding: 24px 16px;
  text-align: center;
  color: var(--text-secondary);
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
}

.modal-sheet {
  width: 100%;
  max-width: 480px;
  background: var(--card-bg);
  border-radius: 16px 16px 0 0;
  padding: 20px 16px 24px;
}

.modal-sheet h3 {
  margin: 0 0 16px;
  font-size: 17px;
}

.modal-sheet label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
  font-size: 13px;
  color: var(--text-secondary);
}

.modal-sheet input,
.modal-sheet select {
  height: 40px;
  padding: 0 12px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  color: var(--text-primary);
  background: var(--page-bg);
}

.row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  margin-top: 8px;
}

.btn-cancel,
.btn-confirm {
  flex: 1;
  height: 42px;
  border: none;
  border-radius: 8px;
  font-size: 15px;
  cursor: pointer;
}

.btn-cancel {
  background: var(--page-bg);
  color: var(--text-primary);
}

.btn-confirm {
  background: var(--theme-primary);
  color: #fff;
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
