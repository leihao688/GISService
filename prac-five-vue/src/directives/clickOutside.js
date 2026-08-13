// 全局指令：点击元素外部时触发回调
export const clickOutside = {
  mounted(el, binding) {
    el._clickOutsideHandler = (event) => {
      if (!(el === event.target || el.contains(event.target))) {
        binding.value?.(event)
      }
    }
    // 用 mousedown/touchstart 提前处理，避免按钮 onClick 还没跑就被关掉
    document.addEventListener('mousedown', el._clickOutsideHandler)
    document.addEventListener('touchstart', el._clickOutsideHandler)
  },
  unmounted(el) {
    document.removeEventListener('mousedown', el._clickOutsideHandler)
    document.removeEventListener('touchstart', el._clickOutsideHandler)
    delete el._clickOutsideHandler
  },
}
