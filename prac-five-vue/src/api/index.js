import axios from 'axios'

// 统一 axios 实例：所有请求走 vite 代理（相对路径），由代理转发到后端 8081
const api = axios.create({
  baseURL: '',
  timeout: 30000,
})

// 请求拦截：自动携带 JWT
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('accessToken')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：统一处理后端 Result 结构 & 401 跳登录
api.interceptors.response.use(
  (res) => {
    // 后端统一返回 { code, message, data, timestamp }
    const body = res.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code === 200) {
        return body
      }
      // 业务错误，抛出带 message 的错误
      const err = new Error(body.message || '请求失败')
      err.code = body.code
      err.response = res
      return Promise.reject(err)
    }
    // 非 Result 结构（如代理 GeoServer 的二进制/原始响应），原样返回
    return res
  },
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('accessToken')
      // 跳回登录页
      if (location.pathname !== '/') {
        location.href = '/'
      }
    }
    // 优先用后端 message
    const body = err.response?.data
    if (body && typeof body === 'object' && body.message) {
      err.message = body.message
    }
    return Promise.reject(err)
  },
)

export default api

// ===== 用户 API =====
export const userApi = {
  // 发送验证码（后端真实生成存 Redis，不返回验证码）
  sendCode: (phone) => api.post('/user/code', { phone }),
  // 注册 { phone, code, password }
  register: (data) => api.post('/user/register', data),
  // 密码登录，返回 JWT token
  login: (phone, password) => api.post('/user/login/password', { phone, password }),
  // 获取当前用户信息
  info: () => api.get('/user/info'),
  // 登出
  logout: () => api.post('/user/logout'),
  // 更新用户资料 { nickname, ... }
  update: (data) => api.post('/user/update', data),
  // 修改密码 { oldPassword, newPassword }
  changePassword: (data) => api.post('/user/password', data),
  // 上传头像（FormData）
  uploadAvatar: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/user/avatar', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// ===== 土壤样点数据 API（soil_data） =====
export const soilDataApi = {
  query: (params) => api.post('/api/soil/query', params),
  dashboard: () => api.get('/api/soil/dashboard'),
  summary: () => api.get('/api/soil/summary'),
  add: (data) => api.post('/api/soil/add', data),
  remove: (id) => api.delete(`/api/soil/${id}`),
  statBySoilType: () => api.get('/api/soil/stat/soil-type'),
  statByAdmin: () => api.get('/api/soil/stat/admin'),
  statPh: () => api.get('/api/soil/stat/ph'),
  statOrganicMatter: () => api.get('/api/soil/stat/organic-matter'),
  statAcid: (params) => api.get('/api/soil/stat/acid', { params }),
}

// ===== 土壤普查数据 API（trsh_part） =====
export const surveyApi = {
  dashboard: () => api.get('/api/soil/survey/dashboard'),
  query: (params) => api.post('/api/soil/survey/query', params),
  update: (data) => api.put('/api/soil/survey/update', data),
  geoJSON: (params) => api.get('/api/soil/survey/geojson', { params }),
  statBySoilGroup: () => api.get('/api/soil/survey/stat/soil-group'),
  statBySoilSubgroup: () => api.get('/api/soil/survey/stat/soil-subgroup'),
  statByLandType: () => api.get('/api/soil/survey/stat/land-type'),
  statByProvince: () => api.get('/api/soil/survey/stat/province'),
  statByCity: () => api.get('/api/soil/survey/stat/city'),
  statByCounty: () => api.get('/api/soil/survey/stat/county'),
  statPh: () => api.get('/api/soil/survey/stat/ph'),
  statPhFine: () => api.get('/api/soil/survey/stat/ph-fine'),
  statOrganicMatter: () => api.get('/api/soil/survey/stat/organic-matter'),
  statTotalNitrogen: () => api.get('/api/soil/survey/stat/total-nitrogen'),
  statNutrientAvg: () => api.get('/api/soil/survey/stat/nutrient-avg'),
  statAcid: (params) => api.get('/api/soil/survey/stat/acid', { params }),
  statAcidAdmin: (params) => api.get('/api/soil/survey/stat/acid-admin', { params }),
  statPhChange: () => api.get('/api/soil/survey/stat/ph-change'),
  statClimateZone: () => api.get('/api/soil/survey/stat/climate-zone'),
  statLandform: () => api.get('/api/soil/survey/stat/landform'),
  statSlope: () => api.get('/api/soil/survey/stat/slope'),
  statByIrrigation: () => api.get('/api/soil/survey/stat/irrigation'),
  getFieldValues: (field, params) => api.get(`/api/soil/survey/fields/${field}/values`, { params }),
  // 缓冲区分析
  createBuffer: (plotId, distance) => api.post('/api/soil/survey/analysis/buffer', null, {
    params: { plotId, distance }
  }),
  // 基于坐标的缓冲区分析
  createBufferByCoord: (lng, lat, distance) => api.post('/api/soil/survey/analysis/buffer-by-coord', null, {
    params: { lng, lat, distance }
  }),
  // 查询缓冲区内的地块及相交面积
  findPlotsInBuffer: (lng, lat, distance) => api.post('/api/soil/survey/analysis/plots-in-buffer', null, {
    params: { lng, lat, distance }
  }),
  // 多边形叠加分析：相交裁剪(intersect) / 合并(union)
  overlayAnalysis: (wkt, operation) => api.post('/api/soil/survey/analysis/overlay', null, {
    params: { wkt, operation }
  }),
  // 土壤适宜性评价（耕地质量等级 + 适宜作物），返回分级图斑
  suitability: () => api.post('/api/soil/survey/analysis/suitability'),

}

// ===== 查询记录 API =====
export const queryRecordApi = {
  // 保存查询记录
  save: (data) => api.post('/api/query-record', data),
  // 当前用户的查询记录列表
  list: () => api.get('/api/query-record/list'),
  // 删除
  remove: (id) => api.delete(`/api/query-record/${id}`),
}


// ===== 图层组管理 API =====
export const layerGroupApi = {
  // 公开：所有启用的图层组
  listActive: () => api.get('/api/geo/layer-groups/active'),
  // 公开：详情
  detail: (id) => api.get(`/api/geo/layer-groups/${id}`),
  // 公开：解析 SLD（不依赖入库）
  parseSld: (sldXml) => api.post('/api/geo/layer-groups/parse-sld', { sld: sldXml }),
  // 管理：全量
  listAll: () => api.get('/api/geo/layer-groups'),
  // 管理：新增
  create: (data) => api.post('/api/geo/layer-groups', data),
  // 管理：更新
  update: (id, data) => api.put(`/api/geo/layer-groups/${id}`, data),
  // 管理：删除
  remove: (id) => api.delete(`/api/geo/layer-groups/${id}`),
}

// ===== AI 对话 API（流式 SSE，返回 fetch Response） =====
export const agentApi = {
  chatStream: async (query, sessionId = 'default', userId = 'anonymous') => {
    const token = localStorage.getItem('accessToken')
    // user_id 强制转字符串：store 中 id 常为数字(数据库自增)，后端 str 字段收到 int 会 422
    const uid = String(userId ?? 'anonymous')
    return fetch('/agent/chat/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ query, session_id: sessionId, user_id: uid, enable_stream: true }),
    })
  },
  // 结束本轮对话：把当前 session 的对话沉淀到长期记忆（后端 /api/chat/commit）
  commit: (sessionId, userId) =>
    api.post('/agent/chat/commit', { session_id: sessionId, user_id: String(userId ?? 'anonymous') }),
}

// ===== AI 监控大屏 API（RisingWave 物化视图） =====
export const monitorApi = {
  overview: () => api.get('/api/monitor/overview'),
  chatQpm: () => api.get('/api/monitor/chat-qpm'),
  tools: () => api.get('/api/monitor/tools'),
  skills: () => api.get('/api/monitor/skills'),
  slowTools: () => api.get('/api/monitor/slow-tools'),
  rag: () => api.get('/api/monitor/rag'),
  sessions: () => api.get('/api/monitor/sessions'),
}

// ===== 系统公告 API =====
export const announcementApi = {
  list: () => api.get('/api/sys/announcement/list'),
}

// ===== 系统资讯 API =====
export const newsApi = {
  list: () => api.get('/api/sys/news/list'),
  detail: (id) => api.get(`/api/sys/news/${id}`),
}

// ===== 社区讨论 API =====
export const communityApi = {
  list: () => api.get('/api/sys/community/list'),
  create: (content, author, userId) =>
    api.post('/api/sys/community/create', { content, author, userId }),
  delete: (id, userId) => api.delete(`/api/sys/community/${id}?userId=${userId}`),
  like: (id) => api.post(`/api/sys/community/${id}/like`),
}

