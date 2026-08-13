<script setup>
import { ref, onMounted } from 'vue'
import { useCommunityStore } from '@/stores/community'
import { useUserStore } from '@/stores/user'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const communityStore = useCommunityStore()
const userStore = useUserStore()
const newContent = ref('')
const toast = ref('')

onMounted(() => {
  communityStore.fetchPosts()
})

function formatDate(iso) {
  return new Date(iso).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

async function submitPost() {
  const content = newContent.value.trim()
  if (!content) {
    showToast('请输入讨论内容')
    return
  }
  if (content.length > 500) {
    showToast('内容不超过 500 字')
    return
  }
  await communityStore.addPost(content, userStore.displayName(), userStore.id)
  newContent.value = ''
  showToast('发布成功')
}

async function handleDelete(item) {
  if (!window.confirm('确定删除这条讨论？')) return
  await communityStore.removePost(item.id)
  showToast('已删除')
}

function isOwnPost(item) {
  // 后端创建帖子时 userId 为 0 表示当前登录用户
  return item.userId === 0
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
    <PageBackHeader title="社区讨论" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="compose-card">
        <textarea
          v-model="newContent"
          rows="3"
          maxlength="500"
          placeholder="分享采样经验、地图使用心得..."
        ></textarea>
        <div class="compose-foot">
          <span>{{ newContent.length }}/500</span>
          <button class="publish-btn" @click="submitPost">发布</button>
        </div>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">最新讨论（{{ communityStore.count }}）</h3>
        <div v-for="item in communityStore.posts" :key="item.id" class="post-item">
          <div class="post-head">
            <span class="post-author">{{ item.author }}</span>
            <span class="post-time">{{ formatDate(item.createdAt) }}</span>
          </div>
          <p class="post-content">{{ item.content }}</p>
          <div class="post-actions">
            <button
              class="action-btn"
              :class="{ liked: item.liked }"
              @click="communityStore.toggleLike(item.id)"
            >
              {{ item.liked ? '已赞' : '点赞' }} {{ item.likes }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="toast" class="page-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.compose-card {
  margin: 12px 16px 0;
  padding: 14px;
  background: var(--card-bg);
  border-radius: 12px;
}

.compose-card textarea {
  width: 100%;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 10px 12px;
  font-size: 14px;
  resize: none;
  box-sizing: border-box;
  background: var(--page-bg);
  color: var(--text-primary);
  outline: none;
}

.compose-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-secondary);
}

.publish-btn {
  height: 34px;
  padding: 0 16px;
  border: none;
  border-radius: 8px;
  background: var(--theme-primary);
  color: #fff;
  font-size: 14px;
  cursor: pointer;
}

.post-item {
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
}

.post-head {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.post-author {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.post-time {
  font-size: 12px;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.post-content {
  margin: 0 0 12px;
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
}

.post-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.action-btn {
  border: none;
  background: var(--page-bg);
  color: var(--text-secondary);
  font-size: 12px;
  padding: 6px 10px;
  border-radius: 6px;
  cursor: pointer;
}

.action-btn.liked {
  color: var(--theme-primary);
  background: color-mix(in srgb, var(--theme-primary) 12%, transparent);
}

.action-btn.danger {
  margin-left: auto;
  color: #e74c3c;
  background: transparent;
}

.comment-count {
  font-size: 12px;
  color: var(--text-secondary);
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
