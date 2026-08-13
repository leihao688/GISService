<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="modelValue" class="lg-overlay" @click.self="close">
        <div class="lg-sheet">
          <div class="lg-header">
            <h3>添加 GeoServer 图层组</h3>
            <button class="lg-close" @click="close">✕</button>
          </div>
          <p class="lg-desc">
            配置一个 GeoServer WMS 图层组，保存后会在专题图列表出现，并自动加载 SLD 图例。
          </p>

          <div class="lg-body">
            <div class="form-group">
              <label>编码 <em>*</em></label>
              <input v-model="form.code" placeholder="例如：my_soil_v2" maxlength="50" />
              <span v-if="errors.code" class="err">{{ errors.code }}</span>
            </div>

            <div class="form-group">
              <label>显示名称 <em>*</em></label>
              <input v-model="form.name" placeholder="例如：实验田土壤图" maxlength="100" />
              <span v-if="errors.name" class="err">{{ errors.name }}</span>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>GeoServer Workspace <em>*</em></label>
                <input v-model="form.workspace" placeholder="soil_data" />
              </div>
              <div class="form-group">
                <label>图层名 <em>*</em></label>
                <input v-model="form.layerName" placeholder="fujian_soli_classify" />
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>小圆点颜色</label>
                <input v-model="form.color" type="color" />
              </div>
              <div class="form-group">
                <label>排序</label>
                <input v-model.number="form.sortOrder" type="number" placeholder="0" />
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label>中心经度</label>
                <input v-model.number="form.centerLng" type="number" step="0.0001" placeholder="118.19" />
              </div>
              <div class="form-group">
                <label>中心纬度</label>
                <input v-model.number="form.centerLat" type="number" step="0.0001" placeholder="26.07" />
              </div>
            </div>

            <div class="form-group">
              <label>描述</label>
              <textarea v-model="form.description" rows="2" maxlength="500" placeholder="选填，描述该专题图用途"></textarea>
            </div>

            <div class="form-group">
              <label>SLD 样式文件 <span class="hint">（选填，.sld 或 .xml，解析后自动填图例）</span></label>
              <div class="sld-row">
                <input ref="fileInputRef" type="file" accept=".sld,.xml" @change="onFileChange" />
                <button class="btn-outline" type="button" @click="parseSld" :disabled="!sldText || parsing">
                  {{ parsing ? '解析中…' : '解析图例' }}
                </button>
              </div>
              <span v-if="parseMsg" class="parse-msg" :class="{ ok: legend.length }">
                {{ parseMsg }}
              </span>
              <details v-if="sldText" class="sld-preview">
                <summary>查看 SLD 原文（{{ sldText.length }} 字符）</summary>
                <pre>{{ sldText.slice(0, 500) }}{{ sldText.length > 500 ? '…' : '' }}</pre>
              </details>
            </div>

            <div v-if="legend.length" class="legend-preview">
              <div class="legend-title">解析得到的图例预览（{{ legend.length }} 项）</div>
              <div class="legend-grid">
                <div v-for="(it, i) in legend" :key="i" class="legend-cell">
                  <span class="legend-color" :style="{ background: it.color }"></span>
                  <span class="legend-label">{{ it.label }}</span>
                </div>
              </div>
            </div>
          </div>

          <p v-if="submitError" class="submit-error">{{ submitError }}</p>

          <div class="lg-actions">
            <button class="btn-cancel" @click="close">取消</button>
            <button class="btn-confirm" :disabled="submitting" @click="submit">
              {{ submitting ? '保存中…' : '保存' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { layerGroupApi } from '@/api'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'created'])

const form = reactive({
  code: '',
  name: '',
  workspace: 'soil_data',
  layerName: '',
  color: '#2d8a45',
  centerLng: 118.19,
  centerLat: 26.07,
  zoom: 8,
  sortOrder: 0,
  isActive: 1,
  description: '',
  sldContent: '',
})

const errors = reactive({})
const legend = ref([])
const sldText = ref('')
const parseMsg = ref('')
const parsing = ref(false)
const submitting = ref(false)
const submitError = ref('')
const fileInputRef = ref(null)

function reset() {
  Object.assign(form, {
    code: '', name: '', workspace: 'soil_data', layerName: '',
    color: '#2d8a45', centerLng: 118.19, centerLat: 26.07,
    zoom: 8, sortOrder: 0, isActive: 1, description: '', sldContent: '',
  })
  Object.keys(errors).forEach((k) => delete errors[k])
  legend.value = []
  sldText.value = ''
  parseMsg.value = ''
  submitError.value = ''
  if (fileInputRef.value) fileInputRef.value.value = ''
}

watch(() => props.modelValue, (v) => {
  if (v) reset()
})

function close() {
  emit('update:modelValue', false)
}

function validate() {
  Object.keys(errors).forEach((k) => delete errors[k])
  if (!form.code.trim()) errors.code = '编码不能为空'
  else if (!/^[a-z0-9_]+$/i.test(form.code)) errors.code = '仅允许字母数字下划线'
  if (!form.name.trim()) errors.name = '名称不能为空'
  if (!form.workspace.trim()) errors.workspace = 'workspace 不能为空'
  if (!form.layerName.trim()) errors.layerName = '图层名不能为空'
  return Object.keys(errors).length === 0
}

function onFileChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = (ev) => {
    sldText.value = ev.target.result
    form.sldContent = sldText.value
    parseMsg.value = `已加载 ${file.name}（${sldText.value.length} 字符），点击"解析图例"生成图例`
  }
  reader.readAsText(file)
}

async function parseSld() {
  if (!sldText.value) return
  parsing.value = true
  parseMsg.value = ''
  try {
    const res = await layerGroupApi.parseSld(sldText.value)
    legend.value = res.data || []
    parseMsg.value = legend.value.length
      ? `✅ 解析成功，${legend.value.length} 条图例`
      : '⚠ 解析成功但未提取到图例，请检查 SLD 格式'
  } catch (e) {
    parseMsg.value = '❌ 解析失败：' + (e.message || '未知错误')
  } finally {
    parsing.value = false
  }
}

async function submit() {
  if (!validate()) return
  submitting.value = true
  submitError.value = ''
  try {
    const payload = { ...form }
    if (!payload.sldContent) delete payload.sldContent
    await layerGroupApi.create(payload)
    emit('created', { ...form, legend: legend.value })
    // 全局事件：通知 MapTab 等页面刷新
    window.dispatchEvent(new CustomEvent('layer-group-created', { detail: { ...form, legend: legend.value } }))
    close()
  } catch (e) {
    submitError.value = e.message || '保存失败'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.lg-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 2000;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.lg-sheet {
  width: 100%;
  max-width: 480px;
  max-height: 90vh;
  background: #fff;
  border-radius: 16px 16px 0 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.lg-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid #eee;
}
.lg-header h3 { margin: 0; font-size: 16px; font-weight: 600; color: #222; }
.lg-close {
  border: none; background: none; font-size: 20px; color: #999;
  cursor: pointer; padding: 4px;
}
.lg-desc {
  margin: 0; padding: 12px 16px; font-size: 12px; color: #888;
  background: #fafafa; border-bottom: 1px solid #f0f0f0;
}
.lg-body { flex: 1; overflow-y: auto; padding: 12px 16px; }
.form-group { margin-bottom: 12px; }
.form-group label {
  display: block; margin-bottom: 6px; font-size: 13px; color: #333; font-weight: 500;
}
.form-group label em { color: #e74c3c; font-style: normal; }
.form-group label .hint { color: #999; font-weight: 400; }
.form-group input,
.form-group textarea {
  width: 100%; padding: 9px 11px; border: 1px solid #e0e0e0; border-radius: 8px;
  font-size: 14px; box-sizing: border-box; background: #fff; color: #222;
  font-family: inherit;
}
.form-group input:focus, .form-group textarea:focus {
  outline: none; border-color: #2d8a45;
}
.form-group input[type="color"] { height: 38px; padding: 2px; cursor: pointer; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.err { color: #e74c3c; font-size: 12px; }
.sld-row { display: flex; gap: 8px; align-items: center; }
.sld-row input[type="file"] { flex: 1; font-size: 12px; padding: 6px; }
.btn-outline {
  padding: 8px 14px; border: 1px solid #2d8a45; background: #fff;
  color: #2d8a45; border-radius: 8px; font-size: 13px; cursor: pointer;
}
.btn-outline:disabled { opacity: 0.5; cursor: not-allowed; }
.parse-msg { font-size: 12px; color: #888; margin-top: 4px; }
.parse-msg.ok { color: #2d8a45; }
.sld-preview { margin-top: 6px; font-size: 12px; }
.sld-preview summary { cursor: pointer; color: #666; }
.sld-preview pre {
  max-height: 100px; overflow: auto; background: #f5f5f5; padding: 6px;
  border-radius: 4px; font-size: 11px; white-space: pre-wrap; word-break: break-all;
}
.legend-preview { margin-top: 8px; padding: 10px; background: #f5f5f5; border-radius: 8px; }
.legend-title { font-size: 12px; color: #666; margin-bottom: 6px; }
.legend-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; }
.legend-cell { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #333; }
.legend-color { width: 14px; height: 10px; border-radius: 2px; flex-shrink: 0; }
.submit-error {
  margin: 0; padding: 10px 16px; color: #e74c3c; font-size: 13px; background: #fdecea;
}
.lg-actions {
  display: flex; gap: 10px; padding: 12px 16px;
  border-top: 1px solid #f0f0f0;
}
.btn-cancel, .btn-confirm {
  flex: 1; height: 42px; border: none; border-radius: 8px;
  font-size: 15px; cursor: pointer; font-weight: 500;
}
.btn-cancel { background: #f5f5f5; color: #333; }
.btn-confirm { background: linear-gradient(135deg, #4caf50, #2e7d32); color: #fff; }
.btn-confirm:disabled { opacity: 0.5; cursor: not-allowed; }

.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@media (min-width: 769px) {
  .lg-overlay { align-items: center; }
  .lg-sheet { border-radius: 16px; max-height: 85vh; }
}
</style>
