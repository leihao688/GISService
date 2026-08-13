<script setup>
import { onUnmounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import UserAvatar from '@/components/UserAvatar.vue'
import AvatarCropper from '@/components/AvatarCropper.vue'
import PageBackHeader from '@/components/PageBackHeader.vue'

const router = useRouter()
const userStore = useUserStore()

const form = reactive({
  nickname: '',
  email: '',
  oldPassword: '',
  password: '',
  confirmPassword: '',
})

const errors = reactive({
  nickname: '',
  email: '',
  oldPassword: '',
  password: '',
  confirmPassword: '',
})

const showSuccessToast = ref(false)
const showAvatarPreview = ref(false)
const showCropper = ref(false)
const cropImageSrc = ref('')
const avatarToast = ref(false)
const fileInputRef = ref(null)
const submitting = ref(false)
const toastMsg = ref('')

let toastTimer = null

const passwordPattern = /^.{6,32}$/

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function initForm() {
  form.nickname = userStore.nickname
  form.email = userStore.email || ''
  form.oldPassword = ''
  form.password = ''
  form.confirmPassword = ''
}

initForm()

function clearErrors() {
  errors.nickname = ''
  errors.email = ''
  errors.oldPassword = ''
  errors.password = ''
  errors.confirmPassword = ''
}

function openAvatarPreview() {
  showAvatarPreview.value = true
}

function closeAvatarPreview() {
  showAvatarPreview.value = false
}

function triggerFileSelect() {
  fileInputRef.value?.click()
}

function onFileSelected(e) {
  const file = e.target.files?.[0]
  if (!file) return
  if (!file.type.startsWith('image/')) {
    alert('请选择图片文件')
    return
  }
  const reader = new FileReader()
  reader.onload = (ev) => {
    cropImageSrc.value = ev.target?.result
    showCropper.value = true
  }
  reader.readAsDataURL(file)
  e.target.value = ''
}

async function onCropConfirm(dataUrl) {
  try {
    await userStore.updateAvatar(dataUrl)
    showCropper.value = false
    avatarToast.value = true
    setTimeout(() => {
      avatarToast.value = false
    }, 1500)
  } catch (e) {
    avatarToast.value = false
    toastMsg.value = e.message || '头像上传失败'
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => {
      toastMsg.value = ''
    }, 2500)
  }
}

async function handleSave() {
  clearErrors()

  const nicknameChanged = form.nickname.trim() !== userStore.nickname
  const emailChanged = form.email.trim() !== (userStore.email || '')
  const passwordChanged = !!form.password

  if (!nicknameChanged && !emailChanged && !passwordChanged) {
    errors.nickname = '请修改信息后再保存'
    return
  }

  if (!form.nickname.trim()) {
    errors.nickname = '昵称不能为空'
  } else if (form.nickname.trim().length > 20) {
    errors.nickname = '昵称不能超过20个字符'
  }

  if (emailChanged && form.email.trim()) {
    if (!emailPattern.test(form.email.trim())) {
      errors.email = '邮箱格式不正确'
    }
  }

  if (passwordChanged) {
    if (!form.oldPassword) {
      errors.oldPassword = '请输入原密码'
    }
    if (!passwordPattern.test(form.password)) {
      errors.password = '密码需为6-32位'
    }
    if (!form.confirmPassword) {
      errors.confirmPassword = '请确认新密码'
    } else if (form.password !== form.confirmPassword) {
      errors.confirmPassword = '两次输入的密码不一致'
    }
  }

  if (errors.nickname || errors.email || errors.oldPassword || errors.password || errors.confirmPassword) return

  submitting.value = true
  try {
    // 改昵称/邮箱（后端 /user/update）
    if (nicknameChanged || emailChanged) {
      const updateData = {}
      if (nicknameChanged) updateData.nickname = form.nickname.trim()
      if (emailChanged) updateData.email = form.email.trim() || null
      await userStore.updateProfile(updateData)
    }
    // 改密码（后端 /user/password，需原密码）
    if (passwordChanged) {
      await userStore.changePassword(form.oldPassword, form.password)
    }
    showSuccessToast.value = true
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => {
      showSuccessToast.value = false
      router.back()
    }, 1500)
  } catch (e) {
    toastMsg.value = e.message || '保存失败'
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => {
      toastMsg.value = ''
    }, 2500)
  } finally {
    submitting.value = false
  }
}

onUnmounted(() => {
  if (toastTimer) clearTimeout(toastTimer)
})
</script>

<template>
  <div class="edit-page">
    <PageBackHeader title="账号资料" fallback="/main/profile" />

    <!-- 信息展示 -->
    <section class="info-section">
      <button class="info-item clickable" type="button" @click="openAvatarPreview">
        <span class="info-label">头像</span>
        <span class="info-value avatar-value">
          <UserAvatar :size="40" />
          <span class="arrow">›</span>
        </span>
      </button>
      <div class="info-item">
        <span class="info-label">昵称</span>
        <span class="info-value">{{ userStore.nickname || '未设置' }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">手机号码</span>
        <span class="info-value muted">{{ userStore.phone }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">绑定邮箱</span>
        <span class="info-value muted">{{ userStore.email || '未绑定' }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">注册日期</span>
        <span class="info-value muted">{{ userStore.formattedRegisteredAt() }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">最近更改</span>
        <span class="info-value muted">{{ userStore.formattedUpdatedAt() }}</span>
      </div>
      <div class="info-item no-arrow">
        <span class="info-label">UID</span>
        <span class="info-value muted uid">{{ userStore.uid }}</span>
      </div>
    </section>

    <!-- 修改信息 -->
    <section class="edit-section">
      <h2 class="section-title">修改信息</h2>

      <div class="form-group">
        <label>新昵称</label>
        <input
          v-model="form.nickname"
          type="text"
          maxlength="20"
          placeholder="请输入新昵称"
          :class="{ error: errors.nickname }"
        />
        <span v-if="errors.nickname" class="error-msg">{{ errors.nickname }}</span>
      </div>

      <div class="form-group">
        <label>绑定邮箱</label>
        <input
          v-model="form.email"
          type="email"
          placeholder="选填，用于账号安全验证"
          :class="{ error: errors.email }"
        />
        <span v-if="errors.email" class="error-msg">{{ errors.email }}</span>
      </div>

      <div class="form-group">
        <label>原密码</label>
        <input
          v-model="form.oldPassword"
          type="password"
          placeholder="修改密码时必填"
          :class="{ error: errors.oldPassword }"
        />
        <span v-if="errors.oldPassword" class="error-msg">{{ errors.oldPassword }}</span>
      </div>

      <div class="form-group">
        <label>新密码</label>
        <input
          v-model="form.password"
          type="password"
          placeholder="不修改请留空"
          :class="{ error: errors.password }"
        />
        <span v-if="errors.password" class="error-msg">{{ errors.password }}</span>
      </div>

      <div class="form-group">
        <label>确认密码</label>
        <input
          v-model="form.confirmPassword"
          type="password"
          placeholder="再次输入新密码"
          :class="{ error: errors.confirmPassword }"
        />
        <span v-if="errors.confirmPassword" class="error-msg">{{ errors.confirmPassword }}</span>
      </div>

      <button type="button" class="save-btn" :disabled="submitting" @click="handleSave">保存修改</button>
    </section>

    <Teleport to="body">
      <div v-if="showAvatarPreview" class="avatar-preview-overlay" @click.self="closeAvatarPreview">
        <div class="avatar-preview-box">
          <UserAvatar :size="200" />
          <button type="button" class="change-avatar-btn" @click="triggerFileSelect">更换头像</button>
          <button type="button" class="close-preview-btn" @click="closeAvatarPreview">关闭</button>
        </div>
      </div>

      <input
        ref="fileInputRef"
        type="file"
        accept="image/*"
        class="hidden-input"
        @change="onFileSelected"
      />

      <AvatarCropper
        v-if="showCropper"
        :src="cropImageSrc"
        @confirm="onCropConfirm"
        @cancel="showCropper = false"
      />

      <div v-if="showSuccessToast" class="toast">资料已更新</div>
      <div v-if="avatarToast" class="toast">头像已更新</div>
      <div v-if="toastMsg" class="toast">{{ toastMsg }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.edit-page {
  position: fixed;
  inset: 0;
  overflow-y: auto;
  overflow-x: hidden;
  background: var(--page-bg);
}

.info-section {
  background: #fff;
  margin-bottom: 10px;
}

.info-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  min-height: 50px;
}

.info-item.clickable {
  width: 100%;
  border: none;
  border-bottom: 1px solid #f0f0f0;
  background: #fff;
  cursor: pointer;
  text-align: left;
}

.info-item.clickable:active {
  background: #f9f9f9;
}

.info-item:last-child {
  border-bottom: none;
}

.info-label {
  font-size: 15px;
  color: #222;
  flex-shrink: 0;
}

.info-value {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #333;
  text-align: right;
  max-width: 65%;
  word-break: break-all;
}

.info-value.muted {
  color: #999;
}

.info-value.uid {
  font-size: 12px;
}

.avatar-value {
  gap: 4px;
}

.hidden-input {
  display: none;
}

.avatar-preview-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1100;
  padding: 16px;
}

.avatar-preview-box {
  background: #fff;
  border-radius: 16px;
  padding: 32px 28px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  width: 100%;
  max-width: 300px;
}

.change-avatar-btn {
  width: 100%;
  height: 42px;
  border: none;
  border-radius: 8px;
  background: #2d8a45;
  color: #fff;
  font-size: 15px;
  cursor: pointer;
}

.close-preview-btn {
  width: 100%;
  height: 40px;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: #fff;
  color: #666;
  font-size: 14px;
  cursor: pointer;
}

.arrow {
  font-size: 18px;
  color: #ccc;
}

.edit-section {
  background: #fff;
  padding: 16px;
}

.section-title {
  margin: 0 0 16px;
  font-size: 15px;
  font-weight: 600;
  color: #222;
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  font-size: 14px;
  color: #555;
  margin-bottom: 6px;
}

.form-group input {
  width: 100%;
  height: 42px;
  padding: 0 14px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  color: #333;
  outline: none;
  box-sizing: border-box;
  transition: border-color 0.2s;
}

.form-group input:focus {
  border-color: #2d8a45;
}

.form-group input.error {
  border-color: #e74c3c;
}

.error-msg {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: #e74c3c;
}

.hint {
  margin: 4px 0 0;
  font-size: 12px;
  color: #aaa;
}

.timer-hint strong {
  color: #e67e22;
}

.expired-hint {
  color: #e74c3c;
}

.code-row {
  display: flex;
  gap: 10px;
}

.code-row input {
  flex: 1;
}

.code-btn {
  flex-shrink: 0;
  height: 42px;
  padding: 0 14px;
  border: 1px solid #2d8a45;
  border-radius: 8px;
  background: #fff;
  color: #2d8a45;
  font-size: 13px;
  cursor: pointer;
  white-space: nowrap;
}

.code-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.save-btn {
  width: 100%;
  height: 44px;
  margin-top: 8px;
  border: none;
  border-radius: 8px;
  background: #2d8a45;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
}

.save-btn:active {
  background: #257a3c;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 16px;
}

.modal-box {
  width: 100%;
  max-width: 320px;
  background: #fff;
  border-radius: 12px;
  padding: 28px 24px 24px;
  text-align: center;
}

.modal-title {
  margin: 0 0 8px;
  font-size: 18px;
  color: #333;
}

.modal-desc {
  margin: 0 0 16px;
  font-size: 13px;
  color: #888;
}

.modal-code {
  font-size: 36px;
  font-weight: 700;
  letter-spacing: 8px;
  color: #2d8a45;
  margin-bottom: 12px;
}

.modal-timer {
  margin: 0 0 20px;
  font-size: 13px;
  color: #e67e22;
}

.modal-btn {
  width: 100%;
  height: 40px;
  border: none;
  border-radius: 8px;
  background: #2d8a45;
  color: #fff;
  font-size: 15px;
  cursor: pointer;
}

.toast {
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
