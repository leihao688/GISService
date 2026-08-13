<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { newsApi } from '@/api'
import PageBackHeader from '@/components/PageBackHeader.vue'

const route = useRoute()
const router = useRouter()

const news = ref(null)
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await newsApi.detail(route.params.id)
    news.value = res.data
  } catch (e) {
    console.error('加载资讯详情失败', e)
    router.replace('/main/home')
  } finally {
    loading.value = false
  }
})

function goLink() {
  if (news.value?.linkUrl) {
    router.push({
      path: '/main/web',
      query: { url: news.value.linkUrl, title: news.value.linkLabel || '网页浏览' },
    })
  }
}

/** 格式化日期 */
function fmtDate(dateStr) {
  if (!dateStr) return ''
  return dateStr.substring(0, 10)
}
</script>

<template>
  <div class="news-detail-page">
    <PageBackHeader title="资讯详情" fallback="/main/home" />

    <div v-if="loading" class="loading-wrap">
      <span>加载中...</span>
    </div>
    <article v-else-if="news" class="article">
      <span class="article-tag">{{ news.tag || '资讯' }}</span>
      <h2 class="article-title">{{ news.title }}</h2>
      <div class="article-meta">
        <span>{{ news.source || '土壤资讯' }}</span>
        <span>{{ fmtDate(news.createdAt) }}</span>
      </div>
      <p v-for="(para, i) in (news.content || '').split('\n\n').filter(Boolean)" :key="i" class="article-para">
        {{ para }}
      </p>
      <button v-if="news.linkUrl" class="link-btn" @click="goLink">
        {{ news.linkLabel || '查看相关内容' }} ›
      </button>
    </article>
  </div>
</template>

<style scoped>
.news-detail-page {
  position: fixed;
  inset: 0;
  overflow-y: auto;
  overflow-x: hidden;
  background: var(--card-bg);
}

.loading-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: #999;
  font-size: 14px;
}

.article {
  padding: 20px 16px 32px;
}

.article-tag {
  display: inline-block;
  font-size: 11px;
  color: var(--theme-primary);
  border: 1px solid var(--theme-primary);
  padding: 1px 8px;
  border-radius: 4px;
  margin-bottom: 12px;
}

.article-title {
  margin: 0 0 12px;
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.4;
}

.article-meta {
  display: flex;
  gap: 16px;
  margin-bottom: 20px;
  font-size: 13px;
  color: var(--text-secondary);
}

.article-para {
  margin: 0 0 16px;
  font-size: 15px;
  line-height: 1.8;
  color: var(--text-primary);
}

.link-btn {
  margin-top: 8px;
  padding: 10px 20px;
  border: none;
  border-radius: 8px;
  background: var(--theme-primary);
  color: #fff;
  font-size: 14px;
  cursor: pointer;
}
</style>
