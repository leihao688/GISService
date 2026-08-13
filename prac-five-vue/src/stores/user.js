import { ref } from 'vue'
import { defineStore } from 'pinia'
import { userApi } from '@/api'

function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

// dataURL 转 File（裁剪器输出 dataURL，后端需要 File）
function dataURLtoFile(dataURL, filename = 'avatar.png') {
  const arr = dataURL.split(',')
  const mime = arr[0].match(/:(.*?);/)?.[1] || 'image/png'
  const bstr = atob(arr[1])
  let n = bstr.length
  const u8arr = new Uint8Array(n)
  while (n--) u8arr[n] = bstr.charCodeAt(n)
  return new File([u8arr], filename, { type: mime })
}

export const useUserStore = defineStore('user', () => {
  // token 持久化在 localStorage，用户信息靠接口拉取
  const token = ref(localStorage.getItem('accessToken') || '')
  const id = ref(null)
  const phone = ref('')
  const nickname = ref('')
  const avatar = ref('')
  const email = ref('')
  const gender = ref(0)
  const role = ref('USER')
  const createTime = ref('')
  const isLoggedIn = ref(!!token.value)

  function setToken(t) {
    token.value = t || ''
    if (t) {
      localStorage.setItem('accessToken', t)
      isLoggedIn.value = true
    } else {
      localStorage.removeItem('accessToken')
      isLoggedIn.value = false
    }
  }

  function applyUser(u) {
    if (!u) return
    id.value = u.id ?? null
    phone.value = u.phone || ''
    nickname.value = u.nickname || ''
    avatar.value = u.avatar || ''
    email.value = u.email || ''
    gender.value = u.gender ?? 0
    role.value = u.role || 'USER'
    createTime.value = u.createTime || ''
  }

  function clear() {
    token.value = ''
    id.value = null
    phone.value = ''
    nickname.value = ''
    avatar.value = ''
    email.value = ''
    gender.value = 0
    role.value = 'USER'
    createTime.value = ''
    isLoggedIn.value = false
    localStorage.removeItem('accessToken')
  }

  // 登录：拿 token -> 拉取用户信息
  async function login(phoneNumber, password) {
    const res = await userApi.login(phoneNumber, password)
    setToken(res.data)
    await fetchUserInfo()
  }

  // 注册（后端校验验证码）
  async function register(phoneNumber, code, password) {
    await userApi.register({ phone: phoneNumber, code, password })
  }

  // 登出
  async function logout() {
    try {
      await userApi.logout()
    } catch {
      /* 忽略登出接口错误，本地仍清理 */
    }
    clear()
  }

  // 拉取当前用户信息
  async function fetchUserInfo() {
    if (!token.value) return null
    try {
      const res = await userApi.info()
      applyUser(res.data)
      return res.data
    } catch (e) {
      // token 失效则清理
      clear()
      throw e
    }
  }

  // 更新资料（昵称、邮箱）
  async function updateProfile(data) {
    await userApi.update(data)
    if (data.nickname) nickname.value = data.nickname
    if (data.email !== undefined) email.value = data.email || ''
  }

  // 修改密码
  async function changePassword(oldPassword, newPassword) {
    await userApi.changePassword({ oldPassword, newPassword })
  }

  // 上传头像：兼容 dataURL（裁剪器输出）或 File
  async function uploadAvatar(dataURLorFile) {
    const file =
      dataURLorFile instanceof File
        ? dataURLorFile
        : dataURLtoFile(dataURLorFile)
    const res = await userApi.uploadAvatar(file)
    // 确保 avatar URL 是完整路径（后端返回 /uploads/xxx.png）
    avatar.value = res.data.avatar
    console.log('[uploadAvatar] 头像URL:', avatar.value)
    return res.data.avatar
  }

  // 兼容旧调用名
  const updateAvatar = uploadAvatar

  function maskedPhone() {
    if (!phone.value || phone.value.length < 11) return '未绑定'
    return `${phone.value.slice(0, 3)}****${phone.value.slice(-4)}`
  }

  function displayName() {
    return nickname.value || maskedPhone()
  }

  function formattedRegisteredAt() {
    return formatDateTime(createTime.value)
  }

  function formattedUpdatedAt() {
    return formatDateTime(createTime.value)
  }

  return {
    token,
    id,
    uid: id, // 兼容旧模板 userStore.uid
    phone,
    nickname,
    avatar,
    email,
    gender,
    role,
    createTime,
    isLoggedIn,
    setToken,
    applyUser,
    clear,
    login,
    register,
    logout,
    fetchUserInfo,
    updateProfile,
    changePassword,
    uploadAvatar,
    updateAvatar,
    maskedPhone,
    displayName,
    formattedRegisteredAt,
    formattedUpdatedAt,
  }
})
