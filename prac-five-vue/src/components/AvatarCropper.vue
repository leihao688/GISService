<script setup>
import { onUnmounted, ref, watch } from 'vue'

const props = defineProps({
  src: { type: String, required: true },
})

const emit = defineEmits(['confirm', 'cancel'])

const CONTAINER_SIZE = 280
const OUTPUT_SIZE = 200

const imageRef = ref(null)
const naturalWidth = ref(0)
const naturalHeight = ref(0)
const scale = ref(1)
const minScale = ref(1)
const maxScale = ref(3)
const offsetX = ref(0)
const offsetY = ref(0)
const zoomPercent = ref(50)

let dragging = false
let startX = 0
let startY = 0
let startOffsetX = 0
let startOffsetY = 0

function getFitScale(nw, nh) {
  if (nw > nh) return CONTAINER_SIZE / nh
  if (nw < nh) return CONTAINER_SIZE / nw
  return CONTAINER_SIZE / nw
}

function getDrawSize() {
  const img = imageRef.value
  if (!img) return { width: 0, height: 0 }
  return {
    width: img.naturalWidth * scale.value,
    height: img.naturalHeight * scale.value,
  }
}

function constrainOffset() {
  const { width, height } = getDrawSize()

  if (width <= CONTAINER_SIZE) {
    offsetX.value = (CONTAINER_SIZE - width) / 2
  } else {
    offsetX.value = Math.min(0, Math.max(CONTAINER_SIZE - width, offsetX.value))
  }

  if (height <= CONTAINER_SIZE) {
    offsetY.value = (CONTAINER_SIZE - height) / 2
  } else {
    offsetY.value = Math.min(0, Math.max(CONTAINER_SIZE - height, offsetY.value))
  }
}

function initTransform() {
  const img = imageRef.value
  if (!img?.naturalWidth) return

  const fitScale = getFitScale(img.naturalWidth, img.naturalHeight)
  minScale.value = fitScale
  maxScale.value = fitScale * 3
  scale.value = fitScale
  offsetX.value = (CONTAINER_SIZE - img.naturalWidth * fitScale) / 2
  offsetY.value = (CONTAINER_SIZE - img.naturalHeight * fitScale) / 2
  zoomPercent.value = 50
}

function onImageLoad() {
  const img = imageRef.value
  if (!img) return
  naturalWidth.value = img.naturalWidth
  naturalHeight.value = img.naturalHeight
  initTransform()
}

function applyZoom(percent) {
  const targetScale = minScale.value + ((maxScale.value - minScale.value) * (percent - 50)) / 100
  const clampedScale = Math.min(maxScale.value, Math.max(minScale.value, targetScale))
  const centerX = CONTAINER_SIZE / 2
  const centerY = CONTAINER_SIZE / 2
  const ratio = clampedScale / scale.value

  offsetX.value = centerX - (centerX - offsetX.value) * ratio
  offsetY.value = centerY - (centerY - offsetY.value) * ratio
  scale.value = clampedScale
  constrainOffset()
}

function onZoomInput(e) {
  zoomPercent.value = Number(e.target.value)
  applyZoom(zoomPercent.value)
}

function onPointerDown(e) {
  dragging = true
  startX = e.clientX
  startY = e.clientY
  startOffsetX = offsetX.value
  startOffsetY = offsetY.value
  e.currentTarget.setPointerCapture(e.pointerId)
}

function onPointerMove(e) {
  if (!dragging) return
  offsetX.value = startOffsetX + (e.clientX - startX)
  offsetY.value = startOffsetY + (e.clientY - startY)
  constrainOffset()
}

function onPointerUp(e) {
  dragging = false
  e.currentTarget.releasePointerCapture(e.pointerId)
}

function handleConfirm() {
  const img = imageRef.value
  if (!img) return

  const canvas = document.createElement('canvas')
  canvas.width = OUTPUT_SIZE
  canvas.height = OUTPUT_SIZE
  const ctx = canvas.getContext('2d')
  const ratio = OUTPUT_SIZE / CONTAINER_SIZE

  ctx.beginPath()
  ctx.arc(OUTPUT_SIZE / 2, OUTPUT_SIZE / 2, OUTPUT_SIZE / 2, 0, Math.PI * 2)
  ctx.closePath()
  ctx.clip()

  ctx.drawImage(
    img,
    offsetX.value * ratio,
    offsetY.value * ratio,
    img.naturalWidth * scale.value * ratio,
    img.naturalHeight * scale.value * ratio,
  )

  emit('confirm', canvas.toDataURL('image/jpeg', 0.85))
}

watch(
  () => props.src,
  () => {
    scale.value = 1
    offsetX.value = 0
    offsetY.value = 0
    naturalWidth.value = 0
    naturalHeight.value = 0
  },
)

onUnmounted(() => {
  dragging = false
})
</script>

<template>
  <div class="cropper-overlay" @click.self="emit('cancel')">
    <div class="cropper-panel">
      <h3 class="cropper-title">框选头像范围</h3>
      <p class="cropper-hint">拖动图片调整位置，滑动滑块缩放</p>

      <div
        class="cropper-viewport"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
      >
        <img
          ref="imageRef"
          :src="src"
          class="cropper-image"
          :style="{
            width: naturalWidth ? `${naturalWidth * scale}px` : 'auto',
            height: naturalHeight ? `${naturalHeight * scale}px` : 'auto',
            transform: `translate(${offsetX}px, ${offsetY}px)`,
          }"
          draggable="false"
          @load="onImageLoad"
        />
        <div class="cropper-mask"></div>
      </div>

      <div class="zoom-control">
        <span class="zoom-label">缩小</span>
        <input
          type="range"
          min="50"
          max="150"
          :value="zoomPercent"
          @input="onZoomInput"
        />
        <span class="zoom-label">放大</span>
      </div>

      <div class="cropper-actions">
        <button type="button" class="btn-cancel" @click="emit('cancel')">取消</button>
        <button type="button" class="btn-confirm" @click="handleConfirm">确定</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cropper-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1200;
  padding: 16px;
}

.cropper-panel {
  width: 100%;
  max-width: 340px;
  background: #fff;
  border-radius: 12px;
  padding: 20px 16px 16px;
}

.cropper-title {
  margin: 0 0 4px;
  font-size: 17px;
  text-align: center;
  color: #222;
}

.cropper-hint {
  margin: 0 0 16px;
  font-size: 12px;
  text-align: center;
  color: #999;
}

.cropper-viewport {
  position: relative;
  width: 280px;
  height: 280px;
  margin: 0 auto;
  overflow: hidden;
  background: #111;
  border-radius: 8px;
  touch-action: none;
  cursor: grab;
}

.cropper-viewport:active {
  cursor: grabbing;
}

.cropper-image {
  position: absolute;
  top: 0;
  left: 0;
  transform-origin: top left;
  user-select: none;
  pointer-events: none;
}

.cropper-mask {
  position: absolute;
  inset: 0;
  pointer-events: none;
  border-radius: 50%;
  box-shadow: 0 0 0 9999px rgba(0, 0, 0, 0.55);
}

.zoom-control {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 16px 0;
  padding: 0 4px;
}

.zoom-label {
  font-size: 12px;
  color: #999;
  flex-shrink: 0;
}

.zoom-control input[type='range'] {
  flex: 1;
  accent-color: #2d8a45;
}

.cropper-actions {
  display: flex;
  gap: 12px;
}

.btn-cancel,
.btn-confirm {
  flex: 1;
  height: 40px;
  border-radius: 8px;
  font-size: 15px;
  cursor: pointer;
}

.btn-cancel {
  border: 1px solid #ddd;
  background: #fff;
  color: #666;
}

.btn-confirm {
  border: none;
  background: #2d8a45;
  color: #fff;
}
</style>
