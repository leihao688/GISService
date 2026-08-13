import { useRouter } from 'vue-router'

export function usePageBack(fallback = '/main/home') {
  const router = useRouter()

  function goBack() {
    if (window.history.length > 1) {
      router.back()
    } else {
      router.push(fallback)
    }
  }

  return { goBack }
}
