<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { monitorApi } from '@/api'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const overview = ref({})
const chatQpm = ref([])
const tools = ref([])
const skills = ref([])
const slowTools = ref([])
const sessions = ref([])
const loading = ref(false)

let chartQpm = null
let chartTools = null
let timer = null

async function loadAll() {
  loading.value = true
  try {
    const [ov, qpm, tool, skill, slow, sess] = await Promise.all([
      monitorApi.overview(),
      monitorApi.chatQpm(),
      monitorApi.tools(),
      monitorApi.skills(),
      monitorApi.slowTools(),
      monitorApi.sessions(),
    ])
    overview.value = ov.data || {}
    chatQpm.value = qpm.data || []
    tools.value = tool.data || []
    skills.value = skill.data || []
    slowTools.value = slow.data || []
    sessions.value = sess.data || []
    await nextTick()
    renderCharts()
  } catch (e) {
    console.error('监控数据加载失败', e)
  } finally {
    loading.value = false
  }
}

function renderCharts() {
  // 对话量折线图
  const qpmEl = document.getElementById('chart-qpm')
  if (qpmEl) {
    if (!chartQpm) chartQpm = echarts.init(qpmEl)
    const data = [...chatQpm.value].reverse()
    chartQpm.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '8%', right: '5%', bottom: '10%', top: '15%' },
      xAxis: {
        type: 'category',
        data: data.map((d) => {
          const t = d.window_start
          return typeof t === 'string' ? t.substring(11, 16) : ''
        }),
        axisLabel: { color: '#888', fontSize: 10 },
      },
      yAxis: { type: 'value', axisLabel: { color: '#888', fontSize: 10 } },
      series: [
        {
          name: '对话数',
          type: 'line',
          smooth: true,
          data: data.map((d) => d.chat_count || 0),
          itemStyle: { color: '#4CAF50' },
          areaStyle: { color: 'rgba(76,175,80,0.15)' },
        },
        {
          name: '活跃会话',
          type: 'line',
          smooth: true,
          data: data.map((d) => d.active_sessions || 0),
          itemStyle: { color: '#FF9800' },
        },
      ],
    })
  }

  // 工具性能柱状图
  const toolEl = document.getElementById('chart-tools')
  if (toolEl) {
    if (!chartTools) chartTools = echarts.init(toolEl)
    const data = tools.value
    chartTools.setOption({
      tooltip: {
        trigger: 'axis',
        formatter: (params) => {
          const idx = params[0].dataIndex
          const d = data[idx]
          return `${d.tool_name}<br/>调用: ${d.call_count}次<br/>平均: ${d.avg_duration_ms}ms<br/>成功率: ${(d.success_rate * 100).toFixed(0)}%`
        },
      },
      grid: { left: '15%', right: '8%', bottom: '10%', top: '15%' },
      xAxis: { type: 'value', axisLabel: { color: '#888', fontSize: 10 } },
      yAxis: {
        type: 'category',
        data: data.map((d) => d.tool_name),
        axisLabel: { color: '#666', fontSize: 10 },
        inverse: true,
      },
      series: [
        {
          type: 'bar',
          data: data.map((d) => d.call_count),
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
              { offset: 0, color: '#36D1DC' },
              { offset: 1, color: '#5B86E5' },
            ]),
            borderRadius: [0, 4, 4, 0],
          },
          barWidth: '50%',
        },
      ],
    })
  }
}

function fmtTime(t) {
  if (!t) return '-'
  return typeof t === 'string' ? t.replace('T', ' ').substring(0, 19) : '-'
}

function fmtMs(ms) {
  if (ms == null) return '-'
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(1)}s`
}

function fmtRate(r) {
  if (r == null) return '-'
  return `${(r * 100).toFixed(0)}%`
}

onMounted(() => {
  loadAll()
  timer = setInterval(loadAll, 15000) // 15秒自动刷新
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  if (chartQpm) chartQpm.dispose()
  if (chartTools) chartTools.dispose()
  window.removeEventListener('resize', handleResize)
})

function handleResize() {
  chartQpm?.resize()
  chartTools?.resize()
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="AI 调用监控" fallback="/main/profile" />

    <div class="profile-sub-body">
      <!-- 刷新按钮 -->
      <div class="monitor-refresh">
        <button class="refresh-btn" :disabled="loading" @click="loadAll">
          {{ loading ? '刷新中...' : '🔄 刷新' }}
        </button>
        <span class="refresh-hint">每15秒自动刷新</span>
      </div>

      <!-- 总览卡片 -->
      <section class="stat-grid">
        <div class="stat-card">
          <span class="stat-num">{{ overview.total_chats ?? 0 }}</span>
          <span class="stat-name">对话总数</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ overview.total_tool_calls ?? 0 }}</span>
          <span class="stat-name">工具调用</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ overview.slow_tool_count ?? 0 }}</span>
          <span class="stat-name">慢调用(>2s)</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ overview.traced_sessions ?? 0 }}</span>
          <span class="stat-name">追踪会话</span>
        </div>
      </section>

      <!-- 对话量趋势 -->
      <div class="profile-group">
        <h3 class="profile-group-title">对话量趋势（每分钟）</h3>
        <div id="chart-qpm" style="width: 100%; height: 200px"></div>
        <div v-if="!chatQpm.length" class="empty-block">暂无数据</div>
      </div>

      <!-- 工具性能 -->
      <div class="profile-group">
        <h3 class="profile-group-title">工具调用统计</h3>
        <div id="chart-tools" style="width: 100%; height: 200px"></div>
        <div v-if="!tools.length" class="empty-block">暂无数据</div>
      </div>

      <!-- 工具明细表 -->
      <div v-if="tools.length" class="profile-group">
        <h3 class="profile-group-title">工具性能明细</h3>
        <div class="monitor-table-wrap">
          <table class="monitor-table">
            <thead>
              <tr>
                <th>工具</th>
                <th>调用</th>
                <th>平均</th>
                <th>P99</th>
                <th>成功率</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="t in tools" :key="t.tool_name">
                <td class="td-name">{{ t.tool_name }}</td>
                <td>{{ t.call_count }}</td>
                <td>{{ fmtMs(t.avg_duration_ms) }}</td>
                <td>{{ fmtMs(t.p99_duration_ms) }}</td>
                <td :class="t.success_rate >= 0.9 ? 'td-ok' : 'td-warn'">
                  {{ fmtRate(t.success_rate) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Skill 统计 -->
      <div v-if="skills.length" class="profile-group">
        <h3 class="profile-group-title">Skill 使用统计</h3>
        <div class="monitor-table-wrap">
          <table class="monitor-table">
            <thead>
              <tr>
                <th>Skill</th>
                <th>次数</th>
                <th>成功率</th>
                <th>平均耗时</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in skills" :key="s.skill_or_mode">
                <td class="td-name">{{ s.skill_or_mode }}</td>
                <td>{{ s.total_count }}</td>
                <td :class="s.success_rate >= 0.9 ? 'td-ok' : 'td-warn'">
                  {{ fmtRate(s.success_rate) }}
                </td>
                <td>{{ fmtMs(s.avg_duration_ms) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 会话追踪 -->
      <div v-if="sessions.length" class="profile-group">
        <h3 class="profile-group-title">会话链路追踪</h3>
        <div class="monitor-table-wrap">
          <table class="monitor-table">
            <thead>
              <tr>
                <th>步骤</th>
                <th>会话</th>
                <th>Agent</th>
                <th>工具</th>
                <th>耗时</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(s, i) in sessions.slice(0, 50)" :key="i">
                <td>{{ s.step }}</td>
                <td class="td-session">{{ s.session_id?.substring(0, 12) }}...</td>
                <td>{{ s.agent_name }}</td>
                <td class="td-name">{{ s.tool_name || '-' }}</td>
                <td :class="s.duration_ms > 2000 ? 'td-warn' : ''">
                  {{ fmtMs(s.duration_ms) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 慢调用 -->
      <div v-if="slowTools.length" class="profile-group">
        <h3 class="profile-group-title">⚠️ 最近1小时慢调用（>2s）</h3>
        <div class="monitor-table-wrap">
          <table class="monitor-table">
            <thead>
              <tr>
                <th>时间</th>
                <th>工具</th>
                <th>耗时</th>
                <th>错误</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(s, i) in slowTools" :key="i">
                <td class="td-time">{{ fmtTime(s.event_time) }}</td>
                <td class="td-name">{{ s.tool_name }}</td>
                <td class="td-warn">{{ fmtMs(s.duration_ms) }}</td>
                <td class="td-err">{{ s.error_msg || '-' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div v-if="!chatQpm.length && !tools.length && !sessions.length" class="empty-block" style="margin-top: 20px">
        暂无监控数据，请先通过 AI 助手发起对话
      </div>
    </div>
  </div>
</template>

<style scoped>
.monitor-refresh {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.refresh-btn {
  background: #4caf50;
  color: #fff;
  border: none;
  border-radius: 8px;
  padding: 6px 18px;
  font-size: 14px;
  cursor: pointer;
  transition: opacity 0.2s;
}
.refresh-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.refresh-hint {
  font-size: 12px;
  color: #999;
}

.monitor-table-wrap {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}
.monitor-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}
.monitor-table th {
  background: #f5f5f5;
  color: #666;
  font-weight: 600;
  padding: 8px 6px;
  text-align: left;
  white-space: nowrap;
  position: sticky;
  top: 0;
}
.monitor-table td {
  padding: 8px 6px;
  border-bottom: 1px solid #eee;
  white-space: nowrap;
}
.monitor-table tbody tr:hover {
  background: #fafafa;
}
.td-name {
  font-weight: 500;
  color: #333;
}
.td-session {
  color: #999;
  font-size: 11px;
}
.td-time {
  color: #999;
  font-size: 11px;
}
.td-ok {
  color: #4caf50;
  font-weight: 600;
}
.td-warn {
  color: #ff9800;
  font-weight: 600;
}
.td-err {
  color: #f44336;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
