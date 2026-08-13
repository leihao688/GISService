<script setup>
import { useUserStore } from '@/stores/user'
import { ref, computed, watch } from 'vue'

defineProps({
  size: { type: Number, default: 48 },
})

const userStore = useUserStore()
const avatarError = ref(false)
const imageKey = ref(0) // 用于强制重新加载图片

// 计算完整的头像 URL
const avatarUrl = computed(() => {
  if (!userStore.avatar) return ''
  // 如果已经是完整 URL 则直接使用
  if (userStore.avatar.startsWith('http')) return userStore.avatar
  // 相对路径，直接使用（vite 代理会处理 /uploads -> 后端）
  return userStore.avatar
})

// 监听头像变化，重置错误状态
watch(avatarUrl, () => {
  avatarError.value = false
  imageKey.value++ // 强制 img 标签重新加载
})

function onAvatarError() {
  console.error('[UserAvatar] 头像加载失败:', avatarUrl.value)
  avatarError.value = true
}
</script>

<template>
  <div class="user-avatar" :style="{ width: `${size}px`, height: `${size}px` }">
    <img
      v-if="avatarUrl && !avatarError"
      :key="imageKey"
      :src="avatarUrl"
      alt="头像"
      class="avatar-img"
      @error="onAvatarError"
    />
    <svg v-else viewBox="0 0 48 48" fill="none" class="avatar-default">
      <circle cx="24" cy="24" r="24" fill="#e8f5e9" />
      <circle cx="24" cy="18" r="8" fill="#2d8a45" opacity="0.7" />
      <path d="M8 42c0-8 7-14 16-14s16 6 16 14" fill="#2d8a45" opacity="0.5" />
    </svg>
  </div>
</template>

<style scoped>
.user-avatar {
  border-radius: 50%;
  overflow: hidden;
  flex-shrink: 0;
  background: #e8f5e9;
}

.avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.avatar-default {
  width: 100%;
  height: 100%;
  display: block;
}
</style>
