<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import {
  RECOMMEND_LIST,
  navigateToWeb,
} from '@/config/homeContent'
import { announcementApi, newsApi } from '@/api'

const router = useRouter()
const userStore = useUserStore()

const activeBanner = ref(0)

// 公告数据（从数据库加载）
const banners = ref([])
// 资讯数据（从数据库加载）
const newsList = ref([])

onMounted(async () => {
  try {
    const [annRes, newsRes] = await Promise.all([
      announcementApi.list(),
      newsApi.list(),
    ])
    banners.value = annRes.data || []
    newsList.value = newsRes.data || []
    // 如果数据库没有数据，保持空（不使用静态默认值）
  } catch (e) {
    console.error('加载首页数据失败', e)
  }
})

function openRecommend(item) {
  if (item.url) {
    navigateToWeb(router, item.url, item.title)
  } else if (item.route) {
    router.push(item.route)
  }
}

function openNews(id) {
  router.push(`/main/home/news/${id}`)
}

function nextBanner() {
  if (!banners.value.length) return
  activeBanner.value = (activeBanner.value + 1) % banners.value.length
}

/** 格式化日期 */
function fmtDate(dateStr) {
  if (!dateStr) return ''
  return dateStr.substring(0, 10)
}
</script>

<template>
  <div class="home-page">
    <!-- 顶部 -->
    <header class="home-header">
      <div class="header-left">
        <div class="logo-mini">
          <svg viewBox="0 0 32 32" fill="none">
            <rect width="32" height="32" rx="8" fill="var(--theme-primary)" />
            <path d="M16 24 C16 18 12 15 13 10 C14 13 16 14 16 17" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round" />
            <ellipse cx="16" cy="24" rx="8" ry="3" fill="#8B6914" opacity="0.8" />
          </svg>
        </div>
        <div>
          <h1 class="app-title">数字土壤 WebGIS</h1>
          <p class="greeting">你好，{{ userStore.displayName() }}</p>
        </div>
      </div>
    </header>

    <!-- 轮播横幅 -->
    <section class="banner-section" v-if="banners.length">
      <div
        class="banner-card"
        :style="{ background: banners[activeBanner]?.color || '#2d8a45' }"
        @click="nextBanner"
      >
        <span class="banner-tag">{{ banners[activeBanner]?.tag || '公告' }}</span>
        <h2 class="banner-title">{{ banners[activeBanner]?.title }}</h2>
        <p class="banner-desc">{{ banners[activeBanner]?.description || '' }}</p>
        <div class="banner-dots">
          <span
            v-for="(_, i) in banners"
            :key="i"
            class="dot"
            :class="{ active: i === activeBanner }"
          ></span>
        </div>
      </div>
    </section>

    <!-- 相关资讯 -->
    <section class="news-section">
      <div class="section-header">
        <h3>相关资讯</h3>
        <span class="section-more">更多 ›</span>
      </div>
      <div class="news-list">
        <article
          v-for="item in newsList"
          :key="item.id"
          class="news-item"
          @click="openNews(item.id)"
        >
          <div class="news-body">
            <span class="news-tag">{{ item.tag || '资讯' }}</span>
            <h4 class="news-title">{{ item.title }}</h4>
            <p class="news-summary">{{ item.summary }}</p>
            <div class="news-meta">
              <span>{{ item.source || '土壤资讯' }}</span>
              <span>{{ fmtDate(item.createdAt) }}</span>
            </div>
          </div>
          <span class="news-arrow">›</span>
        </article>
      </div>
    </section>

    <!-- 推荐内容 -->
    <section class="recommend-section">
      <div class="section-header">
        <h3>推荐内容</h3>
      </div>
      <div class="recommend-scroll">
        <div
          v-for="item in RECOMMEND_LIST"
          :key="item.id"
          class="recommend-card"
          @click="openRecommend(item)"
        >
          <div class="recommend-cover">
            <img :src="item.cover" :alt="item.title" class="recommend-img" />
            <span class="recommend-tag">{{ item.tag }}</span>
          </div>
          <h4 class="recommend-title">{{ item.title }}</h4>
          <p class="recommend-desc">{{ item.desc }}</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home-page {
  min-height: 100%;
  background: var(--page-bg);
  padding-bottom: 16px;
}

.home-header {
  padding: 16px 16px 12px;
  background: var(--card-bg);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-mini svg {
  width: 40px;
  height: 40px;
  display: block;
}

.app-title {
  margin: 0;
  font-size: 17px;
  font-weight: 700;
  color: var(--text-primary);
}

.greeting {
  margin: 2px 0 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.banner-section {
  padding: 12px 16px;
}

.banner-card {
  border-radius: 12px;
  padding: 20px 18px 16px;
  color: #fff;
  cursor: pointer;
  min-height: 120px;
  display: flex;
  flex-direction: column;
  position: relative;
}

.banner-tag {
  align-self: flex-start;
  font-size: 11px;
  background: rgba(255, 255, 255, 0.25);
  padding: 2px 8px;
  border-radius: 4px;
  margin-bottom: 10px;
}

.banner-title {
  margin: 0 0 6px;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.3;
}

.banner-desc {
  margin: 0;
  font-size: 13px;
  opacity: 0.9;
  flex: 1;
}

.banner-dots {
  display: flex;
  gap: 6px;
  margin-top: 12px;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.4);
}

.dot.active {
  background: #fff;
  width: 16px;
  border-radius: 3px;
}

.news-section,
.recommend-section {
  background: var(--card-bg);
  margin-bottom: 10px;
  padding: 16px 0;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px 12px;
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.section-more {
  font-size: 13px;
  color: var(--text-secondary);
}

.news-list {
  padding: 0 16px;
}

.news-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 0;
  border-bottom: 1px solid var(--border-color);
  cursor: pointer;
}

.news-item:last-child {
  border-bottom: none;
}

.news-body {
  flex: 1;
  min-width: 0;
}

.news-tag {
  font-size: 10px;
  color: var(--theme-primary);
  border: 1px solid var(--theme-primary);
  padding: 0 6px;
  border-radius: 3px;
  margin-right: 6px;
}

.news-title {
  margin: 6px 0 4px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.news-summary {
  margin: 0 0 8px;
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.news-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: var(--text-secondary);
}

.news-arrow {
  font-size: 20px;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.recommend-scroll {
  display: flex;
  gap: 12px;
  padding: 0 16px 10px;
  overflow-x: auto;
  overflow-y: hidden;
  scroll-snap-type: x proximity;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: thin;
  scrollbar-color: var(--theme-primary) var(--page-bg);
}

.recommend-scroll::-webkit-scrollbar {
  display: block;
  height: 6px;
}

.recommend-scroll::-webkit-scrollbar-track {
  background: var(--page-bg);
  border-radius: 3px;
}

.recommend-scroll::-webkit-scrollbar-thumb {
  background: var(--theme-primary);
  border-radius: 3px;
}

.recommend-scroll::-webkit-scrollbar-thumb:hover {
  background: var(--theme-primary-light);
}

.recommend-card {
  flex-shrink: 0;
  width: 160px;
  cursor: pointer;
  scroll-snap-align: start;
}

.recommend-cover {
  position: relative;
  height: 90px;
  border-radius: 10px;
  overflow: hidden;
  margin-bottom: 8px;
  background: var(--page-bg);
}

.recommend-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.recommend-tag {
  position: absolute;
  top: 10px;
  left: 10px;
  font-size: 10px;
  color: #fff;
  background: rgba(0, 0, 0, 0.35);
  padding: 2px 8px;
  border-radius: 4px;
}

.recommend-title {
  margin: 0 0 4px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.recommend-desc {
  margin: 0;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
