<script setup>
import { ref } from 'vue'
import { KNOWLEDGE_CATEGORIES } from '@/config/knowledgeBase'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const expandedId = ref(null)
const detailArticle = ref(null)

function toggleArticle(id) {
  expandedId.value = expandedId.value === id ? null : id
}

function openDetail(article) {
  detailArticle.value = article
}

function closeDetail() {
  detailArticle.value = null
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="知识库" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="intro-card">
        <h2>数字土壤知识库</h2>
        <p>土壤基础、采样规范与平台使用指南</p>
      </section>

      <div v-for="category in KNOWLEDGE_CATEGORIES" :key="category.id" class="profile-group">
        <h3 class="profile-group-title">{{ category.title }}</h3>
        <div
          v-for="article in category.articles"
          :key="article.id"
          class="article-item"
        >
          <div class="article-head" @click="toggleArticle(article.id)">
            <div>
              <h4>{{ article.title }}</h4>
              <p>{{ article.summary }}</p>
            </div>
            <span class="expand-icon">{{ expandedId === article.id ? '−' : '+' }}</span>
          </div>
          <div v-if="expandedId === article.id" class="article-preview">
            <p>{{ article.content.split('\n\n')[0] }}</p>
            <button class="read-btn" @click="openDetail(article)">阅读全文</button>
          </div>
        </div>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="detailArticle" class="detail-overlay" @click.self="closeDetail">
        <div class="detail-sheet">
          <h3>{{ detailArticle.title }}</h3>
          <p v-for="(para, i) in detailArticle.content.split('\n\n')" :key="i">{{ para }}</p>
          <button class="profile-primary-btn" @click="closeDetail">关闭</button>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.intro-card {
  margin: 12px 16px 0;
  padding: 16px;
  background: var(--card-bg);
  border-radius: 12px;
}

.intro-card h2 {
  margin: 0 0 6px;
  font-size: 17px;
  color: var(--text-primary);
}

.intro-card p {
  margin: 0;
  font-size: 13px;
  color: var(--text-secondary);
}

.article-item {
  border-bottom: 1px solid var(--border-color);
}

.article-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  cursor: pointer;
}

.article-head h4 {
  margin: 0 0 4px;
  font-size: 15px;
  color: var(--text-primary);
}

.article-head p {
  margin: 0;
  font-size: 12px;
  color: var(--text-secondary);
}

.expand-icon {
  font-size: 20px;
  color: var(--theme-primary);
  line-height: 1;
}

.article-preview {
  padding: 0 16px 14px;
}

.article-preview p {
  margin: 0 0 10px;
  font-size: 13px;
  color: var(--text-primary);
  line-height: 1.6;
}

.read-btn {
  border: none;
  background: none;
  color: var(--theme-primary);
  font-size: 13px;
  cursor: pointer;
  padding: 0;
}

.detail-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
}

.detail-sheet {
  width: 100%;
  max-width: 480px;
  max-height: 80vh;
  overflow-y: auto;
  background: var(--card-bg);
  border-radius: 16px 16px 0 0;
  padding: 20px 16px 24px;
}

.detail-sheet h3 {
  margin: 0 0 12px;
  font-size: 18px;
}

.detail-sheet p {
  margin: 0 0 12px;
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.7;
}
</style>
