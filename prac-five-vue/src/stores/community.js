import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { communityApi } from '@/api'

export const useCommunityStore = defineStore('community', () => {
  const posts = ref([])
  const loading = ref(false)

  const count = computed(() => posts.value.length)

  /** 从后端加载帖子列表 */
  async function fetchPosts() {
    loading.value = true
    try {
      const res = await communityApi.list()
      posts.value = (res.data || []).map(item => ({
        ...item,
        liked: false,
      }))
    } catch (e) {
      console.error('加载社区讨论失败', e)
    } finally {
      loading.value = false
    }
  }

  /** 发布帖子 */
  async function addPost(content, author, userId) {
    try {
      const res = await communityApi.create(content, author, userId)
      const newPost = { ...res.data, liked: false }
      posts.value.unshift(newPost)
      return newPost
    } catch (e) {
      console.error('发布失败', e)
    }
    return null
  }

  /** 点赞/取消点赞 */
  async function toggleLike(id) {
    try {
      const res = await communityApi.like(id)
      const post = posts.value.find((item) => item.id === id)
      if (post) {
        post.likes = res.data
        post.liked = !post.liked
      }
    } catch (e) {
      console.error('点赞失败', e)
    }
  }

  /** 删除帖子 */
  async function removePost(id) {
    try {
      await communityApi.delete(id)
      posts.value = posts.value.filter((item) => item.id !== id)
    } catch (e) {
      console.error('删除失败', e)
    }
  }

  return {
    posts,
    count,
    loading,
    fetchPosts,
    addPost,
    toggleLike,
    removePost,
  }
})
