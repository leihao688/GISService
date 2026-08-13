<script setup>
import { computed, onUnmounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { userApi } from '@/api'
import fafuLogo from '@/assets/fafu.png'

const router = useRouter()
const userStore = useUserStore()

const activeTab = ref('login')

const loginForm = reactive({
  phone: '',
  password: '',
})

const registerForm = reactive({
  phone: '',
  code: '',
  password: '',
  confirmPassword: '',
})

const errors = reactive({
  phone: '',
  code: '',
  password: '',
  confirmPassword: '',
})

const countdown = ref(0)
const codeRemaining = ref(0)
const showSuccessModal = ref(false)
const successCountdown = ref(3)
const submitting = ref(false)
const toast = ref('')

let countdownTimer = null
let codeTimer = null
let successTimer = null
let toastTimer = null

const phonePattern = /^1[3-9]\d{9}$/
const passwordPattern = /^.{6,32}$/

const codeButtonText = computed(() => {
  return countdown.value > 0 ? `${countdown.value}s 后重试` : '获取验证码'
})

const isCodeDisabled = computed(() => countdown.value > 0)

const hasActiveCode = computed(() => codeRemaining.value > 0)

function showToast(msg) {
  toast.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toast.value = ''
  }, 2500)
}

function clearErrors() {
  errors.phone = ''
  errors.code = ''
  errors.password = ''
  errors.confirmPassword = ''
}

function validatePhone(phone) {
  if (!phone) return '请输入手机号'
  if (!phonePattern.test(phone)) return '请输入正确的手机号'
  return ''
}

function validateCode(code) {
  if (!code) return '请输入验证码'
  if (!/^\d{6}$/.test(code)) return '请输入6位验证码'
  if (codeRemaining.value <= 0) return '验证码已失效，请重新获取'
  return ''
}

function validatePassword(password) {
  if (!password) return '请输入密码'
  if (!passwordPattern.test(password)) return '密码需为6-32位'
  return ''
}

function clearSuccessTimer() {
  if (successTimer) {
    clearInterval(successTimer)
    successTimer = null
  }
}

function startCountdown() {
  countdown.value = 60
  countdownTimer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(countdownTimer)
      countdownTimer = null
    }
  }, 1000)
}

function startCodeTimer() {
  if (codeTimer) clearInterval(codeTimer)
  codeRemaining.value = 300 // 验证码5分钟有效
  codeTimer = setInterval(() => {
    codeRemaining.value -= 1
    if (codeRemaining.value <= 0) {
      clearInterval(codeTimer)
      codeTimer = null
    }
  }, 1000)
}

function switchTab(tab) {
  activeTab.value = tab
  clearErrors()
}

async function handleGetCode() {
  const phoneError = validatePhone(registerForm.phone)
  if (phoneError) {
    errors.phone = phoneError
    return
  }
  errors.phone = ''
  errors.code = ''
  try {
    // 后端真实生成验证码并存入 Redis（不返回验证码），开发时请查看后端日志/Redis
    await userApi.sendCode(registerForm.phone)
    startCountdown()
    startCodeTimer()
    registerForm.code = ''
    showToast('验证码已发送，请查看后端日志或 Redis')
  } catch (e) {
    showToast(e.message || '验证码发送失败')
  }
}

function handleLogin() {
  clearErrors()

  errors.phone = validatePhone(loginForm.phone)
  errors.password = validatePassword(loginForm.password)

  if (errors.phone || errors.password) return

  submitting.value = true
  userStore
    .login(loginForm.phone, loginForm.password)
    .then(() => {
      router.push('/main/home')
    })
    .catch((e) => {
      errors.password = e.message || '登录失败'
    })
    .finally(() => {
      submitting.value = false
    })
}

function showRegisterSuccess() {
  showSuccessModal.value = true
  successCountdown.value = 3

  clearSuccessTimer()
  successTimer = setInterval(() => {
    successCountdown.value -= 1
    if (successCountdown.value <= 0) {
      clearSuccessTimer()
      showSuccessModal.value = false
      loginForm.phone = registerForm.phone
      loginForm.password = ''
      registerForm.phone = ''
      registerForm.code = ''
      registerForm.password = ''
      registerForm.confirmPassword = ''
      clearErrors()
      switchTab('login')
    }
  }, 1000)
}

function handleRegister() {
  clearErrors()

  errors.phone = validatePhone(registerForm.phone)
  errors.code = validateCode(registerForm.code)
  errors.password = validatePassword(registerForm.password)

  if (!registerForm.confirmPassword) {
    errors.confirmPassword = '请再次输入密码'
  } else if (registerForm.confirmPassword !== registerForm.password) {
    errors.confirmPassword = '两次输入的密码不一致'
  }

  if (errors.phone || errors.code || errors.password || errors.confirmPassword) return

  submitting.value = true
  userStore
    .register(registerForm.phone, registerForm.code, registerForm.password)
    .then(() => {
      showRegisterSuccess()
    })
    .catch((e) => {
      errors.code = e.message || '注册失败'
    })
    .finally(() => {
      submitting.value = false
    })
}

onUnmounted(() => {
  if (countdownTimer) clearInterval(countdownTimer)
  if (codeTimer) clearInterval(codeTimer)
  clearSuccessTimer()
  if (toastTimer) clearTimeout(toastTimer)
})
</script>

<template>
  <div class="auth-page">
    <div class="auth-bg" aria-hidden="true">
      <div class="bg-sky"></div>
      <div class="bg-sun"></div>
      <div class="bg-glow bg-glow-1"></div>
      <div class="bg-glow bg-glow-2"></div>
      <div class="bg-glow bg-glow-3"></div>
      <div class="bg-hill bg-hill-far"></div>
      <div class="bg-hill bg-hill-near"></div>
      <div class="bg-soil"></div>

      <div class="plant plant-1">
        <span class="stem"></span>
        <span class="leaf leaf-left"></span>
        <span class="leaf leaf-right"></span>
        <span class="leaf leaf-top"></span>
      </div>
      <div class="plant plant-2">
        <span class="stem"></span>
        <span class="leaf leaf-left"></span>
        <span class="leaf leaf-right"></span>
      </div>
      <div class="plant plant-3">
        <span class="stem"></span>
        <span class="sprout"></span>
      </div>
      <div class="plant plant-4">
        <span class="stem"></span>
        <span class="leaf leaf-left"></span>
        <span class="leaf leaf-right"></span>
        <span class="leaf leaf-top"></span>
      </div>

      <span class="float-leaf float-leaf-1"></span>
      <span class="float-leaf float-leaf-2"></span>
      <span class="float-leaf float-leaf-3"></span>
      <span class="float-leaf float-leaf-4"></span>
      <span class="float-leaf float-leaf-5"></span>
      <div class="bg-shimmer"></div>
    </div>

    <div class="auth-card">
      <!-- Logo & Title -->
      <div class="auth-header">
        <div class="logo-row">
          <div class="logo">
            <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect width="48" height="48" rx="10" fill="#2d8a45" />
              <ellipse cx="24" cy="34" rx="14" ry="6" fill="#8B6914" />
              <ellipse cx="24" cy="32" rx="12" ry="5" fill="#A67C00" />
              <path d="M24 30 C24 22 18 18 20 12 C22 16 24 18 24 22" stroke="#4CAF50" stroke-width="2.5" fill="none" stroke-linecap="round" />
              <path d="M24 26 C26 20 32 16 30 10 C28 14 26 18 24 22" stroke="#66BB6A" stroke-width="2" fill="none" stroke-linecap="round" />
              <ellipse cx="22" cy="14" rx="4" ry="2.5" fill="#4CAF50" transform="rotate(-30 22 14)" />
              <ellipse cx="28" cy="12" rx="3.5" ry="2" fill="#66BB6A" transform="rotate(20 28 12)" />
            </svg>
          </div>
          <img :src="fafuLogo" alt="福建农林大学" class="logo-partner" />
        </div>
        <h1 class="title">数字土壤 WebGIS</h1>
        <p class="subtitle">开源地理信息服务平台</p>
      </div>

      <!-- Tabs -->
      <div class="tabs">
        <button
          class="tab"
          :class="{ active: activeTab === 'login' }"
          @click="switchTab('login')"
        >
          登录
        </button>
        <button
          class="tab"
          :class="{ active: activeTab === 'register' }"
          @click="switchTab('register')"
        >
          注册
        </button>
      </div>

      <!-- Login Form -->
      <form v-if="activeTab === 'login'" class="auth-form" @submit.prevent="handleLogin">
        <div class="form-group">
          <label>手机号</label>
          <input
            v-model="loginForm.phone"
            type="tel"
            maxlength="11"
            placeholder="请输入手机号"
            :class="{ error: errors.phone }"
          />
          <span v-if="errors.phone" class="error-msg">{{ errors.phone }}</span>
        </div>

        <div class="form-group">
          <label>密码</label>
          <input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            :class="{ error: errors.password }"
          />
          <span v-if="errors.password" class="error-msg">{{ errors.password }}</span>
        </div>

        <button type="submit" class="submit-btn" :disabled="submitting">登 录</button>
      </form>

      <!-- Register Form -->
      <form v-else class="auth-form" @submit.prevent="handleRegister">
        <div class="form-group">
          <label>手机号</label>
          <input
            v-model="registerForm.phone"
            type="tel"
            maxlength="11"
            placeholder="请输入手机号"
            :class="{ error: errors.phone }"
          />
          <span v-if="errors.phone" class="error-msg">{{ errors.phone }}</span>
        </div>

        <div class="form-group">
          <label>短信验证码</label>
          <div class="code-row">
            <input
              v-model="registerForm.code"
              type="text"
              maxlength="6"
              placeholder="请输入验证码"
              :class="{ error: errors.code }"
            />
            <button
              type="button"
              class="code-btn"
              :disabled="isCodeDisabled"
              @click="handleGetCode"
            >
              {{ codeButtonText }}
            </button>
          </div>
          <span v-if="errors.code" class="error-msg">{{ errors.code }}</span>
          <p v-if="hasActiveCode" class="hint timer-hint">
            验证码5分钟内有效，请查收后输入
          </p>
          <p v-else class="hint">验证码5分钟内有效，请勿泄露</p>
        </div>

        <div class="form-group">
          <label>设置密码</label>
          <input
            v-model="registerForm.password"
            type="password"
            placeholder="6-32位密码"
            :class="{ error: errors.password }"
          />
          <span v-if="errors.password" class="error-msg">{{ errors.password }}</span>
        </div>

        <div class="form-group">
          <label>确认密码</label>
          <input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="再次输入密码"
            :class="{ error: errors.confirmPassword }"
          />
          <span v-if="errors.confirmPassword" class="error-msg">{{ errors.confirmPassword }}</span>
        </div>

        <button type="submit" class="submit-btn" :disabled="submitting">注 册</button>
      </form>
    </div>

    <!-- 验证码提示 toast -->
    <Teleport to="body">
      <div v-if="toast" class="auth-toast">{{ toast }}</div>

      <!-- 注册成功弹窗 -->
      <div v-if="showSuccessModal" class="modal-overlay">
        <div class="modal-box success-box">
          <div class="success-icon">✓</div>
          <h3 class="modal-title">注册成功</h3>
          <p class="modal-desc">{{ successCountdown }} 秒后自动跳转到登录</p>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.auth-page {
  position: fixed;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  background: #8ee4a8;
  overflow-y: auto;
  overflow-x: hidden;
}

.auth-bg {
  position: absolute;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
}

.bg-sky {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    135deg,
    #a8f0b8 0%,
    #7bed9f 20%,
    #55efc4 45%,
    #74f9ff 70%,
    #ffeaa7 100%
  );
  background-size: 320% 320%;
  animation: skyShift 6s ease-in-out infinite;
}

.bg-shimmer {
  position: absolute;
  inset: -50%;
  background: linear-gradient(
    115deg,
    transparent 30%,
    rgba(255, 255, 255, 0.38) 50%,
    transparent 70%
  );
  animation: shimmerMove 5s linear infinite;
}

.bg-sun {
  position: absolute;
  top: 8%;
  right: 12%;
  width: 88px;
  height: 88px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, #fffef0, #ffeaa7 40%, #fdcb6e 100%);
  box-shadow: 0 0 60px rgba(253, 203, 110, 0.75);
  animation: sunPulse 3.5s ease-in-out infinite;
}

.bg-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(36px);
  opacity: 0.78;
}

.bg-glow-1 {
  width: 340px;
  height: 340px;
  top: -80px;
  left: -60px;
  background: rgba(123, 237, 159, 0.85);
  animation: floatGlow 5s ease-in-out infinite;
}

.bg-glow-2 {
  width: 280px;
  height: 280px;
  bottom: 16%;
  right: -50px;
  background: rgba(129, 236, 236, 0.8);
  animation: floatGlow 6s ease-in-out infinite reverse;
}

.bg-glow-3 {
  width: 240px;
  height: 240px;
  top: 38%;
  left: 50%;
  background: rgba(255, 234, 167, 0.75);
  animation: floatGlow 4.5s ease-in-out infinite 0.8s;
}

.bg-hill {
  position: absolute;
  left: -10%;
  width: 120%;
  border-radius: 50% 50% 0 0;
}

.bg-hill-far {
  bottom: 22%;
  height: 28%;
  background: linear-gradient(180deg, rgba(46, 204, 113, 0.55), rgba(39, 174, 96, 0.45));
  animation: hillBreath 5s ease-in-out infinite;
}

.bg-hill-near {
  bottom: 12%;
  height: 22%;
  background: linear-gradient(180deg, rgba(39, 174, 96, 0.65), rgba(34, 153, 84, 0.55));
  animation: hillBreath 6s ease-in-out infinite reverse;
}

.bg-soil {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 20%;
  background: linear-gradient(180deg, #d4b896 0%, #a67c52 50%, #8d6e4a 100%);
  animation: soilShine 7s linear infinite;
}

.bg-soil::after {
  content: '';
  position: absolute;
  inset: 0;
  background: repeating-linear-gradient(
    90deg,
    transparent,
    transparent 18px,
    rgba(255, 255, 255, 0.06) 18px,
    rgba(255, 255, 255, 0.06) 20px
  );
}

.plant {
  position: absolute;
  bottom: 16%;
  display: flex;
  flex-direction: column;
  align-items: center;
  transform-origin: bottom center;
}

.plant-1 {
  left: 6%;
  animation: plantGrow 1.6s ease-out forwards;
}

.plant-2 {
  left: 20%;
  animation: plantGrow 1.8s ease-out 0.2s forwards;
}

.plant-3 {
  right: 16%;
  animation: plantGrow 1.5s ease-out 0.35s forwards;
}

.plant-4 {
  right: 4%;
  animation: plantGrow 1.7s ease-out 0.1s forwards;
}

.plant .stem {
  display: block;
  width: 5px;
  background: linear-gradient(180deg, #1e8449, #2ecc71, #58d68d);
  border-radius: 4px;
  transform-origin: bottom center;
  animation: stemGrow 1.4s ease-out forwards, stemSway 2.2s ease-in-out 1.6s infinite;
}

.plant-1 .stem { height: 120px; animation-delay: 0.1s, 1.6s; }
.plant-2 .stem { height: 95px; animation-delay: 0.3s, 1.8s; }
.plant-3 .stem { height: 80px; animation-delay: 0.4s, 1.7s; }
.plant-4 .stem { height: 130px; animation-delay: 0.15s, 1.65s; }

.plant .leaf {
  position: absolute;
  background: linear-gradient(135deg, #58d68d, #27ae60);
  border-radius: 80% 0 80% 0;
  opacity: 0;
  animation: leafUnfold 0.9s ease-out forwards, leafFlutter 2.4s ease-in-out 2s infinite;
}

.plant-1 .leaf-left {
  width: 28px;
  height: 16px;
  bottom: 52px;
  left: -22px;
  transform: rotate(-35deg);
  animation-delay: 1.1s;
}

.plant-1 .leaf-right {
  width: 32px;
  height: 18px;
  bottom: 68px;
  right: -24px;
  transform: rotate(40deg) scaleX(-1);
  animation-delay: 1.3s;
}

.plant-1 .leaf-top {
  width: 22px;
  height: 14px;
  bottom: 82px;
  transform: rotate(-10deg);
  animation-delay: 1.5s;
}

.plant-2 .leaf-left {
  width: 24px;
  height: 14px;
  bottom: 40px;
  left: -18px;
  transform: rotate(-30deg);
  animation-delay: 1.4s;
}

.plant-2 .leaf-right {
  width: 26px;
  height: 15px;
  bottom: 52px;
  right: -20px;
  transform: rotate(35deg) scaleX(-1);
  animation-delay: 1.6s;
}

.plant-3 .sprout {
  width: 14px;
  height: 20px;
  margin-bottom: 2px;
  background: linear-gradient(180deg, #58d68d, #27ae60);
  border-radius: 50% 50% 40% 40%;
  opacity: 0;
  animation: sproutPop 1s ease-out 1.2s forwards, sproutSway 2s ease-in-out 2.2s infinite;
}

.plant-4 .leaf-left {
  width: 30px;
  height: 17px;
  bottom: 58px;
  left: -24px;
  transform: rotate(-38deg);
  animation-delay: 1.2s;
}

.plant-4 .leaf-right {
  width: 34px;
  height: 19px;
  bottom: 76px;
  right: -26px;
  transform: rotate(42deg) scaleX(-1);
  animation-delay: 1.4s;
}

.plant-4 .leaf-top {
  width: 24px;
  height: 15px;
  bottom: 92px;
  transform: rotate(-8deg);
  animation-delay: 1.6s;
}

.float-leaf {
  position: absolute;
  width: 14px;
  height: 9px;
  background: linear-gradient(135deg, #55efc4, #00b894);
  border-radius: 80% 0 80% 0;
  opacity: 0.9;
}

.float-leaf-1 {
  top: 22%;
  left: 15%;
  animation: leafDrift 12s linear infinite;
}

.float-leaf-2 {
  top: 35%;
  left: 70%;
  animation: leafDrift 15s linear infinite 2s;
  transform: scale(0.85) rotate(20deg);
}

.float-leaf-3 {
  top: 18%;
  left: 45%;
  animation: leafDrift 10s linear infinite 4s;
  transform: scale(1.1) rotate(-15deg);
}

.float-leaf-4 {
  top: 28%;
  left: 82%;
  width: 18px;
  height: 11px;
  animation: leafDrift 9s linear infinite 1s;
  transform: scale(1.15) rotate(25deg);
}

.float-leaf-5 {
  top: 42%;
  left: 8%;
  width: 16px;
  height: 10px;
  animation: leafDrift 11s linear infinite 3.5s;
  transform: scale(0.95) rotate(-20deg);
}

@keyframes skyShift {
  0%, 100% { background-position: 0% 35%; }
  33% { background-position: 100% 65%; }
  66% { background-position: 55% 100%; }
}

@keyframes shimmerMove {
  0% { transform: translateX(-70%) skewX(-8deg); opacity: 0.6; }
  50% { opacity: 1; }
  100% { transform: translateX(70%) skewX(-8deg); opacity: 0.6; }
}

@keyframes sunPulse {
  0%, 100% {
    transform: scale(1) translateY(0);
    box-shadow: 0 0 60px rgba(253, 203, 110, 0.75);
  }
  50% {
    transform: scale(1.14) translateY(-10px);
    box-shadow: 0 0 100px rgba(253, 203, 110, 0.95);
  }
}

@keyframes floatGlow {
  0%, 100% { transform: translate(0, 0) scale(1); opacity: 0.78; }
  25% { transform: translate(35px, -30px) scale(1.1); opacity: 0.95; }
  50% { transform: translate(-20px, -45px) scale(0.92); opacity: 0.85; }
  75% { transform: translate(-30px, -12px) scale(1.06); opacity: 0.92; }
}

@keyframes hillBreath {
  0%, 100% { transform: translateY(0) scale(1); }
  50% { transform: translateY(-16px) scale(1.03); }
}

@keyframes soilShine {
  0%, 100% { filter: brightness(1); }
  50% { filter: brightness(1.12); }
}

@keyframes plantGrow {
  from { transform: scaleY(0); opacity: 0; }
  to { transform: scaleY(1); opacity: 1; }
}

@keyframes stemGrow {
  from { transform: scaleY(0); }
  to { transform: scaleY(1); }
}

@keyframes stemSway {
  0%, 100% { transform: scaleY(1) rotate(-6deg); }
  50% { transform: scaleY(1) rotate(6deg); }
}

@keyframes leafUnfold {
  from { opacity: 0; transform: scale(0) rotate(var(--r, 0deg)); }
  to { opacity: 1; transform: scale(1) rotate(var(--r, 0deg)); }
}

@keyframes leafFlutter {
  0%, 100% { filter: brightness(1); }
  50% { filter: brightness(1.3); }
}

@keyframes sproutPop {
  from { opacity: 0; transform: scale(0.3) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}

@keyframes sproutSway {
  0%, 100% { transform: scale(1) translateY(0) rotate(-8deg); }
  50% { transform: scale(1) translateY(0) rotate(8deg); }
}

@keyframes leafDrift {
  0% { transform: translate(0, 0) rotate(0deg); opacity: 0; }
  8% { opacity: 0.9; }
  50% { transform: translate(50px, 80px) rotate(160deg); }
  92% { opacity: 0.9; }
  100% { transform: translate(140px, 200px) rotate(360deg); opacity: 0; }
}

.auth-card {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 420px;
  background: transparent;
  border: none;
  border-radius: 0;
  padding: 36px 32px 32px;
  box-shadow: none;
}

.auth-header {
  text-align: center;
  margin-bottom: 28px;
}

.logo-row {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-bottom: 12px;
}

.logo {
  display: inline-flex;
}

.logo svg,
.logo-partner {
  width: 52px;
  height: 52px;
}

.logo-partner {
  object-fit: contain;
  display: block;
}

.title {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  color: #1a6b34;
  letter-spacing: 0.5px;
}

.subtitle {
  margin: 6px 0 0;
  font-size: 13px;
  color: rgba(26, 80, 40, 0.75);
}

.tabs {
  display: flex;
  border-bottom: 1px solid rgba(45, 138, 69, 0.35);
  margin-bottom: 24px;
}

.tab {
  flex: 1;
  padding: 10px 0;
  border: none;
  background: none;
  font-size: 15px;
  color: rgba(26, 80, 40, 0.55);
  cursor: pointer;
  position: relative;
  transition: color 0.2s;
}

.tab.active {
  color: #2d8a45;
  font-weight: 600;
}

.tab.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 20%;
  right: 20%;
  height: 3px;
  background: #2d8a45;
  border-radius: 2px;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-group label {
  font-size: 14px;
  color: #0b3d1e;
  font-weight: 600;
}

.form-group input {
  width: 100%;
  height: 44px;
  padding: 0 14px;
  border: 2px solid #1a7a3a;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 500;
  color: #102818;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
  box-sizing: border-box;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 2px 10px rgba(16, 60, 30, 0.12);
}

.form-group input::placeholder {
  color: rgba(16, 60, 30, 0.55);
  font-weight: 400;
}

.form-group input:focus {
  border-color: #0f5c28;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(45, 138, 69, 0.28), 0 4px 14px rgba(16, 60, 30, 0.16);
}

.form-group input.error {
  border-color: #e74c3c;
}

.error-msg {
  font-size: 12px;
  color: #e74c3c;
}

.hint {
  margin: 0;
  font-size: 12px;
  color: rgba(26, 80, 40, 0.6);
}

.timer-hint strong {
  color: #e67e22;
  font-size: 14px;
}

.expired-hint {
  color: #e74c3c;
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
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.18);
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
  font-family: 'Courier New', monospace;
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
  transition: background 0.2s;
}

.modal-btn:hover {
  background: #257a3c;
}

.success-box {
  padding: 32px 24px;
}

.success-icon {
  width: 56px;
  height: 56px;
  margin: 0 auto 16px;
  border-radius: 50%;
  background: #2d8a45;
  color: #fff;
  font-size: 28px;
  line-height: 56px;
  font-weight: 700;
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
  height: 44px;
  padding: 0 14px;
  border: 2px solid #1a7a3a;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.92);
  color: #0b3d1e;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.2s, opacity 0.2s, box-shadow 0.2s;
  box-shadow: 0 2px 10px rgba(16, 60, 30, 0.12);
}

.code-btn:hover:not(:disabled) {
  background: #fff;
  box-shadow: 0 4px 14px rgba(16, 60, 30, 0.16);
}

.code-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.submit-btn {
  width: 100%;
  height: 44px;
  margin-top: 6px;
  border: none;
  border-radius: 8px;
  background: #2d8a45;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 4px;
  cursor: pointer;
  transition: background 0.2s, transform 0.1s;
}

.submit-btn:hover {
  background: #257a3c;
}

.submit-btn:active {
  transform: scale(0.98);
}

.auth-toast {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 14px;
  z-index: 1200;
  max-width: 80%;
  text-align: center;
}

@media (max-width: 480px) {
  .auth-card {
    padding: 28px 20px 24px;
  }

  .title {
    font-size: 20px;
  }

  .code-btn {
    padding: 0 10px;
    font-size: 12px;
  }
}
</style>
