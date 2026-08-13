<template>
  <div ref="rootRef" class="custom-select" :class="{ open: isOpen }">
    <div class="select-trigger" @click.stop="toggle">
      <span class="select-value">{{ selectedLabel }}</span>
      <span class="select-arrow">▾</span>
    </div>
  </div>

  <Teleport to="body">
    <Transition name="select-drop">
      <div
        v-show="isOpen"
        ref="optionsRef"
        class="select-options"
        :style="optionsStyle"
      >
        <div
          v-for="opt in options"
          :key="opt.value"
          class="select-option"
          :class="{ active: modelValue === opt.value }"
          @click.stop="select(opt)"
        >
          <span>{{ opt.label }}</span>
          <span v-if="modelValue === opt.value" class="option-check">✓</span>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, ref, nextTick, watch, onUnmounted } from 'vue'


const props = defineProps({
  modelValue: { type: [String, Number], default: '' },
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: '请选择' },
})

const emit = defineEmits(['update:modelValue', 'change'])

const isOpen = ref(false)
const rootRef = ref(null)
const optionsRef = ref(null)
const optionsStyle = ref({ top: '0px', left: '0px', width: 'auto' })

const selectedLabel = computed(() => {
  const found = props.options.find((o) => o.value === props.modelValue)
  return found ? found.label : props.placeholder
})

async function updatePosition() {
  await nextTick()
  if (!rootRef.value || !optionsRef.value) return
  const rect = rootRef.value.getBoundingClientRect()
  const winH = window.innerHeight
  const spaceBelow = winH - rect.bottom
  const listHeight = Math.min(optionsRef.value.scrollHeight || 240, 240)
  let top = rect.bottom + 6
  // 如果下方空间不足，向上弹出
  if (spaceBelow < listHeight && rect.top > listHeight + 12) {
    top = rect.top - listHeight - 6
  }
  optionsStyle.value = {
    top: `${top}px`,
    left: `${rect.left}px`,
    width: `${rect.width}px`,
  }
}

watch(isOpen, (open) => {
  if (open) updatePosition()
})

function toggle() {
  isOpen.value = !isOpen.value
}

function close() {
  isOpen.value = false
}

function select(opt) {
  if (opt.value !== props.modelValue) {
    emit('update:modelValue', opt.value)
    emit('change', opt.value)
  }
  isOpen.value = false
}

function onScroll() {
  if (isOpen.value) updatePosition()
}

function onDocClick(e) {
  const t = e.target
  if (rootRef.value && (rootRef.value === t || rootRef.value.contains(t))) return
  if (optionsRef.value && (optionsRef.value === t || optionsRef.value.contains(t))) return
  isOpen.value = false
}

window.addEventListener('mousedown', onDocClick)
window.addEventListener('scroll', onScroll, true)
window.addEventListener('resize', onScroll)

onUnmounted(() => {
  window.removeEventListener('mousedown', onDocClick)
  window.removeEventListener('scroll', onScroll, true)
  window.removeEventListener('resize', onScroll)
})
</script>

<style scoped>
.custom-select {
  position: relative;
  width: 100%;
  font-size: 14px;
  user-select: none;
}

.select-trigger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 38px;
  padding: 0 12px;
  border: 1.5px solid #e8f0e8;
  border-radius: 10px;
  background: #f7faf6;
  color: #2c3e2d;
  cursor: pointer;
  transition: all 0.2s;
}
.select-trigger:hover {
  border-color: #b5d6b5;
  background: #fff;
}
.custom-select.open .select-trigger,
.select-trigger:active {
  border-color: #4caf50;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(76, 175, 80, 0.12);
}

.select-value {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  padding-right: 8px;
}
.select-trigger .placeholder .select-value {
  color: #a8b5a8;
}

.select-arrow {
  color: #2d8a45;
  font-size: 12px;
  transition: transform 0.2s;
}
.custom-select.open .select-arrow {
  transform: rotate(180deg);
}

.select-options {
  position: fixed;
  z-index: 9999;
  max-height: 240px;
  overflow-y: auto;
  background: #fff;
  border: 1.5px solid #e8f0e8;
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  padding: 6px 0;
  box-sizing: border-box;
}

.select-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 12px;
  cursor: pointer;
  color: #333;
  font-size: 14px;
  transition: background 0.15s;
}
.select-option:hover {
  background: #e8f5e9;
}
.select-option.active {
  color: #2d8a45;
  font-weight: 600;
  background: #f0faf0;
}

.option-check {
  color: #2d8a45;
  font-weight: 700;
}

.select-drop-enter-active,
.select-drop-leave-active {
  transition: all 0.18s ease;
  transform-origin: top center;
}
.select-drop-enter-from,
.select-drop-leave-to {
  opacity: 0;
  transform: translateY(-8px) scaleY(0.96);
}
</style>
