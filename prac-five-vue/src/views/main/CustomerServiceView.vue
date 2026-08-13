<script setup>
import { ref } from 'vue'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const FAQ_LIST = [
  {
    q: '如何查看区域土壤地图？',
    a: '进入底部「地图」Tab，选择省份即可查看街道底图与土壤栅格图层。支持双指缩放与拖动浏览。',
  },
  {
    q: '采样数据如何录入？',
    a: '点击底部「+」进入数据采集页，填写采样点信息并保存。数据可在「数据中心」查看与管理。',
  },
  {
    q: '地图图层无法显示怎么办？',
    a: '请确认本地 GeoServer 已启动且网络正常。可在「我的」→ 图层开关中检查街道底图与卫星影像是否开启。',
  },
  {
    q: '离线地图如何使用？',
    a: '在「离线地图」中下载对应省份包，无网络时仍可浏览已下载区域的街道底图。',
  },
]

const expandedFaq = ref(null)
const feedback = ref('')
const contactPhone = '123-456-7890'
const contactEmail = '2023@edu.com'
const workHours = '工作日 9:00 - 18:00'
const toast = ref('')

function toggleFaq(index) {
  expandedFaq.value = expandedFaq.value === index ? null : index
}

function copyText(text, label) {
  navigator.clipboard?.writeText(text).then(() => {
    showToast(`已复制${label}`)
  }).catch(() => {
    showToast(`${label}：${text}`)
  })
}

function callPhone() {
  window.location.href = `tel:${contactPhone.replace(/-/g, '')}`
}

function submitFeedback() {
  const content = feedback.value.trim()
  if (!content) {
    showToast('请先填写问题描述')
    return
  }
  const records = JSON.parse(localStorage.getItem('soil-webgis-feedback') || '[]')
  records.unshift({
    content,
    time: new Date().toISOString(),
  })
  localStorage.setItem('soil-webgis-feedback', JSON.stringify(records.slice(0, 20)))
  feedback.value = ''
  showToast('反馈已提交，客服将尽快回复')
}

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2000)
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="联系客服" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="service-banner">
        <h2>数字土壤 WebGIS 客服</h2>
        <p>地图浏览、数据采集、账号问题均可咨询</p>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">联系方式</h3>
        <div class="profile-cell" @click="callPhone">
          <span class="profile-cell-label">
            客服热线
            <span class="profile-cell-desc">{{ contactPhone }}</span>
          </span>
          <span class="profile-cell-value">拨打</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell" @click="copyText(contactEmail, '邮箱')">
          <span class="profile-cell-label">
            电子邮箱
            <span class="profile-cell-desc">{{ contactEmail }}</span>
          </span>
          <span class="profile-cell-value">复制</span>
          <span class="profile-cell-arrow">›</span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">
            服务时间
            <span class="profile-cell-desc">{{ workHours }}</span>
          </span>
        </div>
      </div>

      <div class="profile-group">
        <h3 class="profile-group-title">常见问题</h3>
        <div
          v-for="(item, index) in FAQ_LIST"
          :key="index"
          class="faq-item"
          @click="toggleFaq(index)"
        >
          <div class="faq-q">
            <span>{{ item.q }}</span>
            <span class="faq-arrow" :class="{ open: expandedFaq === index }">›</span>
          </div>
          <p v-if="expandedFaq === index" class="faq-a">{{ item.a }}</p>
        </div>
      </div>

      <div class="profile-group feedback-group">
        <h3 class="profile-group-title">在线反馈</h3>
        <textarea
          v-model="feedback"
          class="feedback-input"
          placeholder="请描述您遇到的问题或建议，我们会尽快处理..."
          rows="4"
        ></textarea>
        <button class="profile-primary-btn" @click="submitFeedback">提交反馈</button>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="toast" class="service-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.service-banner {
  margin: 12px 16px 0;
  padding: 20px 16px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--theme-primary), var(--theme-primary-light));
  color: #fff;
}

.service-banner h2 {
  margin: 0 0 6px;
  font-size: 17px;
  font-weight: 600;
}

.service-banner p {
  margin: 0;
  font-size: 13px;
  opacity: 0.9;
}

.faq-item {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-color);
  cursor: pointer;
}

.faq-item:last-child {
  border-bottom: none;
}

.faq-q {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 14px;
  color: var(--text-primary);
}

.faq-arrow {
  font-size: 18px;
  color: var(--text-secondary);
  transition: transform 0.2s;
  flex-shrink: 0;
}

.faq-arrow.open {
  transform: rotate(90deg);
}

.faq-a {
  margin: 10px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.6;
}

.feedback-group {
  padding-bottom: 16px;
}

.feedback-input {
  display: block;
  width: calc(100% - 32px);
  margin: 0 16px;
  padding: 12px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 14px;
  font-family: inherit;
  resize: none;
  background: var(--page-bg);
  color: var(--text-primary);
  box-sizing: border-box;
}

.feedback-input:focus {
  outline: none;
  border-color: var(--theme-primary);
}

.service-toast {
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
