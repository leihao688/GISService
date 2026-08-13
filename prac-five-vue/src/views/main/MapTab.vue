<template>
  <div class="map-tab">
    <!-- 地图全屏 -->
    <div id="map" ref="mapRef"></div>

    <!-- 顶部状态栏 -->
    <div class="top-bar">
      <span class="top-title">福建省土壤数据专题图</span>
    </div>

    <!-- 指北针 -->
    <div class="compass">
      <div class="compass-arrow">
        <span class="compass-n">N</span>
      </div>
    </div>

    <!-- 地图点击属性弹窗 - 抽屉型 -->
    <Transition name="drawer">
      <div v-if="featurePopup.visible" class="feature-drawer" :style="{ height: fdHeight + 'vh' }">
        <div class="panel-handle" @pointerdown="fdDrag">
          <div class="handle-bar"></div>
        </div>
        <div class="drawer-header">
          <div class="drawer-title">
            <span class="title-icon">📋</span>
            <span>{{ featurePopup.plotName || '地块详情' }}</span>
          </div>
          <button class="drawer-close" @click="closeFeaturePopup">✕</button>
        </div>
        <div class="drawer-body">
          <template v-for="(group, gi) in featurePopup.groups" :key="gi">
            <div class="drawer-group-title">{{ group.group }}</div>
            <div class="drawer-row" v-for="(val, key) in group.items" :key="key">
              <span class="drawer-label">{{ formatFieldLabel(key) }}</span>
              <span class="drawer-value">{{ val }}</span>
            </div>
          </template>

          <!-- 缓冲区分析按钮 -->
          <div v-if="featurePopup.plotId" class="buffer-actions">
            <button @click="showBufferDialog" class="buffer-btn">🔵 缓冲区分析</button>
          </div>

          <div v-if="!featurePopup.groups || featurePopup.groups.length === 0" class="popup-empty">
            无属性数据
          </div>
        </div>
      </div>
    </Transition>

    <!-- 缓冲区对话框 -->
    <div v-if="bufferDialogVisible" class="buffer-dialog" @click.self="closeBufferDialog">
      <div class="buffer-dialog-content">
        <h3>缓冲区分析</h3>
        <div class="form-item">
          <label>缓冲距离（米）：</label>
          <input v-model.number="bufferDistance" type="number" min="1" max="10000" placeholder="输入距离" />
        </div>
        <div class="buffer-actions">
          <button @click="executeBuffer" :disabled="bufferLoading" class="btn-primary">
            {{ bufferLoading ? '分析中...' : '开始分析' }}
          </button>
          <button @click="closeBufferDialog" class="btn-cancel">取消</button>
        </div>
      </div>
    </div>

    <!-- 空间分析对话框 -->
    <div v-if="analysisDialogVisible" class="buffer-dialog" @click.self="closeAnalysisDialog">
      <div class="buffer-dialog-content">
        <h3>缓冲区分析</h3>
        
        <!-- 场景说明 -->
        <div class="analysis-info">
          <p><strong>应用场景：</strong>以选定点为中心，创建指定半径的圆形缓冲区</p>
        </div>
        
        <div class="form-item">
          <label>缓冲距离（米）：</label>
          <input v-model.number="analysisDistance" type="number" min="1" max="10000" placeholder="输入距离" />
        </div>
        <div class="buffer-actions">
          <button @click="executeAnalysis" :disabled="analysisLoading" class="btn-primary">
            {{ analysisLoading ? '分析中...' : '开始分析' }}
          </button>
          <button @click="closeAnalysisDialog" class="btn-cancel">取消</button>
        </div>
      </div>
    </div>

    <!-- 缓冲区分析结果面板 -->
    <Transition name="result-pop">
      <div v-if="bufferResultVisible" class="buffer-result-panel">
        <div class="panel-handle" @pointerdown="rsDrag">
          <div class="handle-bar"></div>
        </div>
        <div class="panel-header">
          <span>🔬 缓冲区分析结果</span>
          <div class="header-actions">
            <button class="btn-clear-buffer" @click="clearBufferOnMap" title="清除地图上的缓冲区">
              🗑️ 清除
            </button>
            <button class="panel-close" @click="closeBufferResult">✕</button>
          </div>
        </div>
        <div class="panel-body">
          <!-- 统计摘要卡片 - 优化版 -->
          <div class="result-summary-cards">
            <div class="summary-card primary">
              <div class="card-icon"></div>
              <div class="card-value">{{ (bufferResultData.bufferArea / 10000).toFixed(2) }}</div>
              <div class="card-label">缓冲区面积 (公顷)</div>
            </div>
            <div class="summary-card secondary">
              <div class="card-icon">📊</div>
              <div class="card-value">{{ bufferResultData.plotCount }}</div>
              <div class="card-label">相交地块数</div>
            </div>
            <div class="summary-card tertiary">
              <div class="card-icon"></div>
              <div class="card-value">{{ (bufferResultData.totalIntersectionArea / 10000).toFixed(2) }}</div>
              <div class="card-label">相交总面积 (公顷)</div>
            </div>
          </div>

          <!-- 覆盖比例可视化 -->
          <div class="coverage-visualization">
            <div class="coverage-title">覆盖率</div>
            <div class="coverage-bar-container">
              <div 
                class="coverage-bar-fill" 
                :style="{ width: coveragePercentage + '%' }"
              ></div>
            </div>
            <div class="coverage-percentage">{{ coveragePercentage }}%</div>
          </div>

          <!-- 提示信息 -->
          <div class="info-tip">
            <span class="tip-icon">💡</span>
            <span class="tip-text">点击“清除”按钮可移除地图上的红色圆圈</span>
          </div>
        </div>
      </div>
    </Transition>


    <!-- 测量结果面板 -->
    <Transition name="result-pop">
      <div v-if="measureActive" class="buffer-result-panel">
        <div class="panel-handle" @pointerdown="rsDrag">
          <div class="handle-bar"></div>
        </div>
        <div class="panel-header">
          <span>{{ measureMode === 'distance' ? '📏 距离测量' : '▦ 面积量算' }}</span>
          <div class="header-actions">
            <button class="btn-clear-buffer" @click="stopMeasure">✓ 完成</button>
            <button class="btn-clear-buffer" @click="clearMeasure">🗑️ 清除</button>
            <button class="panel-close" @click="clearMeasure">✕</button>
          </div>
        </div>
        <div class="panel-body">
          <div class="result-summary-cards">
            <div class="summary-card primary">
              <div class="card-icon"></div>
              <div class="card-value">{{ formatMeasure() }}</div>
              <div class="card-label">{{ measureMode === 'distance' ? '总长度' : '总面积' }}</div>
            </div>
            <div class="summary-card secondary">
              <div class="card-icon">📍</div>
              <div class="card-value">{{ measurePoints.length }}</div>
              <div class="card-label">顶点数</div>
            </div>
          </div>
          <div class="info-tip">
            <span class="tip-icon">💡</span>
            <span class="tip-text">
              点击地图添加顶点；{{ measureMode === 'distance' ? '点"完成"结束测量' : '≥3 个点后点"完成"结束' }}
            </span>
          </div>
        </div>
      </div>
    </Transition>

    <!-- 叠加分析结果面板 -->
    <Transition name="result-pop">
      <div v-if="overlayResult" class="buffer-result-panel">
        <div class="panel-handle" @pointerdown="rsDrag">
          <div class="handle-bar"></div>
        </div>
        <div class="panel-header">
          <span>🧩 {{ overlayResult.operation === 'union' ? '合并分析' : '相交裁剪分析' }}</span>
          <div class="header-actions">
            <button class="btn-clear-buffer" @click="clearOverlay">🗑️ 清除</button>
            <button class="panel-close" @click="clearOverlay">✕</button>
          </div>
        </div>
        <div class="panel-body">
          <div class="result-summary-cards">
            <div class="summary-card primary">
              <div class="card-icon"></div>
              <div class="card-value">{{ overlayResult.plotCount }}</div>
              <div class="card-label">涉及地块数</div>
            </div>
            <div class="summary-card secondary">
              <div class="card-icon">📐</div>
              <div class="card-value">{{ formatArea(overlayResult.totalArea) }}</div>
              <div class="card-label">总面积</div>
            </div>
          </div>
          <div class="info-tip">
            <span class="tip-icon">💡</span>
            <span class="tip-text">结果已叠加在地图上（紫色高亮）</span>
          </div>
        </div>
      </div>
    </Transition>

    <!-- 土壤适宜性评价结果面板 -->
    <Transition name="result-pop">
      <div v-if="suitabilityResult" class="buffer-result-panel">
        <div class="panel-handle" @pointerdown="rsDrag">
          <div class="handle-bar"></div>
        </div>
        <div class="panel-header">
          <span>🌱 土壤适宜性评价（茶树适宜性分级）</span>
          <div class="header-actions">
              <button class="panel-close" @click="clearSuitability">✕</button>
            </div>
        </div>
        <div class="panel-body">
          <div class="result-summary-cards compact-cards">
            <div class="summary-card primary">
              <div class="card-value">{{ suitabilityResult.total }}</div>
              <div class="card-label">评价图斑</div>
            </div>
            <div class="summary-card secondary">
              <div class="card-value">{{ suitabilityResult.avgScore ?? '-' }}</div>
              <div class="card-label">平均适宜分(茶树)</div>
            </div>
            <div class="summary-card">
              <div class="card-value">{{ suitabilityResult.avgPh ?? '-' }}</div>
              <div class="card-label">平均 pH</div>
            </div>
          </div>
          <div class="grade-legend">
            <div
              class="grade-item"
              v-for="g in suitabilityResult.gradeMeta"
              :key="g.grade"
            >
              <span class="legend-color" :style="{ background: g.color }"></span>
              <span class="grade-label">{{ g.label }}</span>
              <span class="grade-count">{{ g.count }} 个图斑</span>
            </div>
          </div>
          <div class="info-tip">
            <span class="tip-icon">💡</span>
            <span class="tip-text">区域内相对排名分级（非绝对阈值）：前15%一等，15%~50%二等，50%~85%三等，后15%四等。绿=最适宜，黄=适宜，橙=勉强，红=不宜</span>
          </div>
        </div>
      </div>
    </Transition>

    <!-- 叠加分析绘制工具条 -->
    <div v-if="overlayDrawing" class="draw-toolbar">
      <span class="draw-hint">已添加 {{ overlayPoints.length }} 个顶点</span>
      <button class="btn btn-success" :disabled="overlayPoints.length < 3" @click="finishOverlayDraw">✓ 完成绘制</button>
      <button class="btn btn-outline" @click="clearOverlay">取消</button>
    </div>

    <!-- 展开态：工具栏 + 二级面板（整体） -->
    <Transition name="fab">
      <div
        v-if="menuOpen && !panelOpen"
        class="fab-menu"
        v-click-outside="() => (menuOpen = false)"
      >
        <!-- 二级内容面板（点击分类图标时在上方弹出） -->
        <div v-if="menuOpen" class="fab-panel">
          <template v-if="activeTool === 'theme'">
            <div class="fab-panel-header">专题图</div>
            <button
              v-for="t in themes" :key="t.key"
              :class="{ active: currentTheme === t.key }"
              @click="switchTheme(t.key)"
            >
              <span class="fab-dot" :style="{ background: t.color }"></span>
              <span>{{ t.label }}</span>
              <span v-if="currentTheme === t.key" class="fab-check">✓</span>
            </button>
            <div class="fab-divider"></div>
            <button class="fab-add" @click="openAddLayerDialog">
              <span>➕</span>添加新图层
            </button>
          </template>
          <template v-else-if="activeTool === 'legend'">
            <div class="fab-panel-header">图例 · {{ currentThemeLabel }}</div>
            <div class="fab-legend">
              <div class="legend-item" v-for="(item, i) in currentLegend" :key="i">
                <span class="legend-color" :style="{ background: item.color }"></span>
                <span>{{ item.label }}</span>
              </div>
            </div>
          </template>
          <template v-else-if="activeTool === 'analysis'">
            <div class="fab-panel-header">空间分析</div>
            <button @click="selectAnalysisTool('buffer')">
              <span class="tool-icon">🔵</span>缓冲区分析
            </button>
            <button @click="startMeasure('distance')">
              <span class="tool-icon">📏</span>距离测量
            </button>
            <button @click="startMeasure('area')">
              <span class="tool-icon">▦</span>面积量算
            </button>
            <div class="fab-divider"></div>
            <button @click="startOverlayDraw('intersect')">
              <span class="tool-icon">🧩</span>相交裁剪
            </button>
            <button @click="startOverlayDraw('union')">
              <span class="tool-icon">🧩</span>合并
            </button>
            <div class="fab-divider"></div>
            <button :disabled="suitLoading" @click="runSuitability">
              <span class="tool-icon">🌱</span>土壤适宜性评价
            </button>
          </template>
          <template v-else-if="activeTool === 'data'">
            <div class="fab-panel-header">数据</div>
            <button :class="{ active: activeTab === 'dashboard' }" @click="openTab('dashboard')">
              <span>📊</span>总览
            </button>
            <button :class="{ active: activeTab === 'query' }" @click="openTab('query')">
              <span>🔍</span>查询
            </button>
            <button :class="{ active: activeTab === 'stats' }" @click="openTab('stats')">
              <span>📈</span>统计
            </button>
            <button :class="{ active: activeTab === 'acid' }" @click="openTab('acid')">
              <span>🧪</span>酸化分析
            </button>
            <button :class="{ active: activeTab === 'advanced' }" @click="openTab('advanced')">
              <span>🔬</span>高级统计
            </button>
          </template>
        </div>

        <!-- 6 个工具图标：✕ 收起 / ️📋🔬🤖 -->
        <div class="fab-bar">
          <button
            class="fab-toggle"
            @click.stop="toggleToolbar"
            title="收起工具"
          ></button>
          <button
            :class="{ active: activeTool === 'theme' }"
            @click.stop="toggleTool('theme')"
            title="专题图"
          >️</button>
          <button
            :class="{ active: activeTool === 'legend' }"
            @click.stop="toggleTool('legend')"
            title="图例"
          >📋</button>
          <button
            :class="{ active: activeTool === 'analysis' }"
            @click.stop="toggleTool('analysis')"
            title="空间分析"
          >🔬</button>
          <button
            :class="{ active: activeTool === 'data' }"
            @click.stop="toggleTool('data')"
            title="数据"
          ></button>
          <button
            :class="{ active: chatOpen }"
            @click.stop="chatOpen = !chatOpen; menuOpen = false"
            title="AI 对话"
          >🤖</button>
        </div>
      </div>
    </Transition>

    <!-- 收起态：仅显示一个 🛠️ 入口按钮（抽屉打开时也隐藏，避免遮挡） -->
    <button v-if="!menuOpen && !panelOpen" class="fab-entry" @click="toggleToolbar" title="展开工具">🛠️</button>

    <!-- 底部抽屉面板（按内容自适应，拖拽手柄可设最大高度） -->
    <Transition name="slide">
      <div v-if="panelOpen" class="bottom-panel" :style="{ height: bpHeight + 'vh' }">
        <div class="panel-handle" @pointerdown="bpDrag">
          <div class="handle-bar"></div>
        </div>
        <div class="panel-header">
          <span>{{ panelTitle }}</span>
          <button class="panel-close" @click="panelOpen = false">✕</button>
        </div>
        <div class="panel-body">

          <!-- ===== 仪表盘 ===== -->
          <div v-if="activeTab === 'dashboard'">
            <div class="dash-grid">
              <div class="dash-item">
                <div class="di-val">{{ dash.totalCount ?? '-' }}</div>
                <div class="di-label">图斑总数</div>
              </div>
              <div class="dash-item">
                <div class="di-val">{{ fmtArea(dash.totalArea) }}</div>
                <div class="di-label">总面积</div>
              </div>
              <div class="dash-item">
                <div class="di-val">{{ dash.provinceCount ?? '-' }}</div>
                <div class="di-label">省份数</div>
              </div>
              <div class="dash-item">
                <div class="di-val">{{ dash.cityCount ?? '-' }}</div>
                <div class="di-label">城市数</div>
              </div>
              <div class="dash-item">
                <div class="di-val">{{ dash.countyCount ?? '-' }}</div>
                <div class="di-label">区县数</div>
              </div>
              <div class="dash-item">
                <div class="di-val">{{ dash.soilGroupCount ?? '-' }}</div>
                <div class="di-label">土类数</div>
              </div>
            </div>
            <div class="section-title">土壤养分均值</div>
            <div class="dash-grid">
              <div class="dash-item sm">
                <div class="di-val">{{ dash.avgPh ?? '-' }}</div>
                <div class="di-label">pH</div>
              </div>
              <div class="dash-item sm">
                <div class="di-val">{{ dash.avgOrganicMatter ?? '-' }}</div>
                <div class="di-label">有机质</div>
              </div>
              <div class="dash-item sm">
                <div class="di-val">{{ dash.avgTotalNitrogen ?? '-' }}</div>
                <div class="di-label">全氮</div>
              </div>
              <div class="dash-item sm">
                <div class="di-val">{{ dash.avgAvailablePhosphorus ?? '-' }}</div>
                <div class="di-label">有效磷</div>
              </div>
              <div class="dash-item sm">
                <div class="di-val">{{ dash.avgAvailablePotassium ?? '-' }}</div>
                <div class="di-label">速效钾</div>
              </div>
            </div>

            <!-- Echarts 统计图表 -->
            <div class="section-title">统计图表</div>
            <div class="chart-tabs">
              <button
                v-for="tab in chartTabs"
                :key="tab.key"
                :class="['chart-tab-btn', { active: activeChart === tab.key }]"
                @click="switchChart(tab.key)"
              >
                {{ tab.label }}
              </button>
            </div>
            <div ref="chartRef" class="chart-container"></div>
          </div>

          <!-- ===== 查询 ===== -->
          <div v-if="activeTab === 'query'">
            <div class="form-item">
              <SelectDropdown
                v-model="querySource"
                :options="[
                  { value: 'trsh_part', label: '土壤普查数据 (trsh_part)' },
                  { value: 'soil_data', label: '土壤样点数据 (soil_data)' }
                ]"
              />
            </div>

            <!-- trsh_part 查询条件 -->
            <template v-if="querySource === 'trsh_part'">
              <div class="form-item">
                <SelectDropdown
                  v-model="queryForm.soilGroup"
                  :options="[{ value: '', label: '全部土类' }, ...fieldValues.soilGroup.map(v => ({ value: v, label: v }))]"
                />
              </div>
              <div class="form-item">
                <SelectDropdown
                  v-model="queryForm.soilSubgroup"
                  :options="[{ value: '', label: '全部亚类' }, ...fieldValues.soilSubgroup.map(v => ({ value: v, label: v }))]"
                />
              </div>
              <div class="form-row">
                <input v-model.number="queryForm.phMin" type="number" step="0.1" placeholder="16ph 最小" />
                <input v-model.number="queryForm.phMax" type="number" step="0.1" placeholder="16ph 最大" />
              </div>

              <!-- 动态字段查询条件 -->
              <div class="section-title">土壤属性条件</div>
              <div v-for="(cond, idx) in queryConditions" :key="idx" class="form-row cond-row">
                <SelectDropdown
                  v-model="cond.field"
                  class="flex-1"
                  :options="[{ value: '', label: '选择字段' }, ...queryFieldOptions]"
                  @change="onCondFieldChange(idx)"
                />
                <SelectDropdown
                  v-model="cond.operator"
                  class="flex-1"
                  :options="getOperators(cond.field)"
                />
                <input
                  v-if="getFieldType(cond.field) === 'text'"
                  v-model="cond.value"
                  class="flex-1"
                  :placeholder="getPlaceholder(cond.field)"
                />
                <input
                  v-else
                  v-model="cond.value"
                  type="number"
                  step="0.01"
                  class="flex-1"
                  :placeholder="getPlaceholder(cond.field)"
                />
                <button class="btn btn-outline" style="width:50px; padding:0;" @click="removeCondition(idx)">✕</button>
              </div>
              <button class="btn btn-outline w-full" style="margin-bottom:10px;" @click="addCondition">+ 添加条件</button>
            </template>

            <!-- soil_data 查询条件 -->
            <template v-else>
              <div class="form-item">
                <input v-model="soilDataForm.plotCode" placeholder="样点编号" />
              </div>
              <div class="form-item">
                <input v-model="soilDataForm.plotName" placeholder="样点名称" />
              </div>
              <div class="form-item">
                <input v-model="soilDataForm.adminName" placeholder="行政区名称" />
              </div>
              <div class="form-item">
                <input v-model="soilDataForm.soilType" placeholder="土壤类型" />
              </div>
              <div class="form-row">
                <input v-model.number="soilDataForm.phMin" type="number" step="0.1" placeholder="pH 最小" />
                <input v-model.number="soilDataForm.phMax" type="number" step="0.1" placeholder="pH 最大" />
              </div>
            </template>

            <div class="form-row">
              <button class="btn btn-primary flex-1" @click="doQuery()" :disabled="queryLoading">
                {{ queryLoading ? '查询中' : '查询' }}
              </button>
              <button class="btn btn-outline flex-1" @click="resetQuery">重置</button>
            </div>
            <button
              class="btn btn-outline w-full"
              style="margin-top: 4px;"
              @click="saveQuery"
              :disabled="!queryResult || queryResult.total == null"
            >
              💾 保存查询记录
            </button>
          </div>

          <!-- ===== 统计 ===== -->
          <div v-if="activeTab === 'stats'">
            <div class="form-item">
              <SelectDropdown
                v-model="statSource"
                :options="[
                  { value: 'trsh_part', label: '土壤普查数据 (trsh_part)' },
                  { value: 'soil_data', label: '土壤样点数据 (soil_data)' }
                ]"
                @change="statType = ''; statData = []"
              />
            </div>
            <div class="form-item">
              <SelectDropdown
                v-model="statType"
                :options="[{ value: '', label: '请选择统计维度' }, ...statOptions]"
              />
            </div>
            <button class="btn btn-primary w-full" @click="loadStats" :disabled="statLoading || !statType">
              {{ statLoading ? '加载中' : '加载统计' }}
            </button>
            <div v-if="statData.length" class="stat-list">
              <div v-for="(item, i) in statData" :key="i" class="stat-row">
                <span class="sr-name">{{ item.label }}</span>
                <span class="sr-count">{{ item.count }}</span>
                <span class="sr-area">{{ fmtArea(item.totalArea) }}</span>
              </div>
            </div>
          </div>

          <!-- ===== 酸化分析 ===== -->
          <div v-if="activeTab === 'acid'">
            <div class="acid-tip">
              点击"开始绘制"后在地图上点击添加顶点，点击"完成绘制"查询多边形区域内的酸化地块
            </div>
            <div class="form-row">
              <div class="form-group">
                <label>pH 阈值</label>
                <input v-model.number="acidPhThreshold" type="number" step="0.1" placeholder="5.5" />
              </div>
            </div>
            <div class="acid-actions">
              <button class="btn btn-primary" :class="{ active: acidDrawing }" @click="toggleAcidDraw">
                {{ acidDrawing ? '⬛ 绘制中（点击地图添加顶点）' : '⬛ 开始绘制' }}
              </button>
              <button class="btn btn-success" @click="finishAcidDraw" :disabled="!acidDrawing || acidPoints.length < 3">
                ✅ 完成绘制
              </button>
              <button class="btn btn-outline" @click="loadAcidStats" :disabled="acidLoading">
                {{ acidLoading ? '加载中' : '📊 全省酸化统计' }}
              </button>
            </div>
            <!-- 拉框结果 -->
            <div v-if="acidResult" class="acid-result">
              <div class="acid-summary">
                <div class="as-item">
                  <div class="as-val">{{ acidResult.count }}</div>
                  <div class="as-label">酸化地块数</div>
                </div>
                <div class="as-item">
                  <div class="as-val">{{ fmtArea(acidResult.totalArea) }}</div>
                  <div class="as-label">酸化总面积</div>
                </div>
              </div>
              <!-- 按区县统计 -->
              <div v-if="acidCountyStats.length" class="acid-sub-title">按区县统计</div>
              <div v-if="acidCountyStats.length" class="stat-list">
                <div v-for="(item, i) in acidCountyStats" :key="i" class="stat-row">
                  <span class="sr-name">{{ item.countyname }}</span>
                  <span class="sr-count">{{ item.plotcount }} 块</span>
                  <span class="sr-area">{{ fmtArea(item.totalarea) }}</span>
                </div>
              </div>
              <!-- 按土类统计 -->
              <div v-if="acidSoilGroupStats.length" class="acid-sub-title">按土类统计</div>
              <div v-if="acidSoilGroupStats.length" class="stat-list">
                <div v-for="(item, i) in acidSoilGroupStats" :key="i" class="stat-row">
                  <span class="sr-name">{{ item.soilgroup }}</span>
                  <span class="sr-count">{{ item.plotcount }} 块</span>
                  <span class="sr-area">{{ fmtArea(item.totalarea) }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- ===== 高级统计 ===== -->
          <div v-if="activeTab === 'advanced'">
            <div class="adv-grid">
              <button class="adv-card" @click="loadNutrientLevel" :disabled="advLoading">
                <div class="adv-icon">🧪</div>
                <div class="adv-title">养分等级统计</div>
                <div class="adv-desc">有机质/全氮/碱解氮等分级</div>
              </button>
              <button class="adv-card" @click="loadSoilTexture" :disabled="advLoading">
                <div class="adv-icon">🪨</div>
                <div class="adv-title">土壤质地统计</div>
                <div class="adv-desc">砂土/壤土/粘土分布</div>
              </button>
              <button class="adv-card" @click="loadPhTrend" :disabled="advLoading">
                <div class="adv-icon">📉</div>
                <div class="adv-title">pH变化趋势</div>
                <div class="adv-desc">1982-2016年酸化趋势</div>
              </button>
              <button class="adv-card" @click="loadAcidRisk" :disabled="advLoading">
                <div class="adv-icon">⚠️</div>
                <div class="adv-title">酸化风险预警</div>
                <div class="adv-desc">区县酸化风险排名</div>
              </button>
            </div>
            <!-- 养分等级结果 -->
            <div v-if="nutrientLevelData.length" class="adv-result">
              <div class="adv-sub-title">养分等级分布</div>
              <div class="stat-list">
                <div v-for="(item, i) in nutrientLevelData" :key="i" class="stat-row">
                  <span class="sr-name">{{ item.level }}</span>
                  <span class="sr-count">{{ item.plotcount }} 块</span>
                  <span class="sr-area">{{ fmtArea(item.totalarea) }}</span>
                </div>
              </div>
            </div>
            <!-- 土壤质地结果 -->
            <div v-if="soilTextureData.length" class="adv-result">
              <div class="adv-sub-title">土壤质地分布</div>
              <div class="stat-list">
                <div v-for="(item, i) in soilTextureData" :key="i" class="stat-row">
                  <span class="sr-name">{{ item.texture }}</span>
                  <span class="sr-count">{{ item.plotcount }} 块</span>
                  <span class="sr-area">{{ fmtArea(item.totalarea) }}</span>
                </div>
              </div>
            </div>
            <!-- pH趋势结果 -->
            <div v-if="phTrendData.length" class="adv-result">
              <div class="adv-sub-title">区县pH变化趋势（2008-2016）</div>
              <div class="ph-trend-list">
                <div v-for="(item, i) in phTrendData" :key="i" class="ph-trend-item">
                  <span class="pt-name">{{ item.countyname }}</span>
                  <span class="pt-ph">
                    {{ item.avgph2008 }} → {{ item.avgph2016 }}
                    <span :class="['pt-change', parseFloat(item.change0816) < 0 ? 'down' : 'up']">
                      ({{ item.change0816 }})
                    </span>
                  </span>
                </div>
              </div>
            </div>
            <!-- 酸化风险结果 -->
            <div v-if="acidRiskData.length" class="adv-result">
              <div class="adv-sub-title">酸化风险预警</div>
              <div class="acid-risk-list">
                <div v-for="(item, i) in acidRiskData" :key="i" class="risk-item">
                  <span class="ri-name">{{ item.countyname }}</span>
                  <span class="ri-risk">{{ item.riskpercent }}%</span>
                  <span class="ri-detail">
                    重度{{ item.severeacid }} | 轻度{{ item.mildacid }} | 快酸化{{ item.fastacidifying }}
                  </span>
                </div>
              </div>
            </div>
          </div>

        </div>
      </div>
    </Transition>

    <!-- 查询结果弹窗 -->
    <Transition name="fade">
      <div v-if="queryResultModal" class="modal-overlay" @click.self="queryResultModal = false">
        <div class="modal-content">
          <div class="modal-header">
            <span>查询结果</span>
            <button class="modal-close" @click="queryResultModal = false">✕</button>
          </div>
          <div class="modal-body">
            <p class="result-summary">
              共 {{ queryResult.total }} 条，{{ queryResult.current }}/{{ queryResult.pages }} 页
              <span v-if="queryTotalArea != null">，总面积 {{ fmtArea(queryTotalArea) }}</span>
            </p>
            <div class="query-list modal-list">
              <template v-if="querySource === 'trsh_part'">
                <div v-for="row in queryResult.records" :key="row.gid" class="query-card">
                  <div class="qc-title">{{ row.provinceName }} {{ row.cityName }} {{ row.countyName }}</div>
                  <div class="qc-info">土类: {{ row.provinceSoilGroup || '-' }} | 亚类: {{ row.provinceSoilSubgroup || '-' }} | pH: {{ row.ph2016 || '-' }}</div>
                  <div class="qc-info">有机质: {{ row.organicMatter || '-' }} | 全氮: {{ row.totalNitrogen || '-' }} | 面积: {{ fmtArea(row.fArea ?? row.adjustedArea2016 ?? row.unitArea) }}</div>
                  <div class="qc-info" v-if="row.centerLng != null && row.centerLat != null">中心点: {{ Number(row.centerLng).toFixed(5) }}, {{ Number(row.centerLat).toFixed(5) }}</div>
                </div>
              </template>
              <template v-else>
                <div v-for="row in queryResult.records" :key="row.id" class="query-card">
                  <div class="qc-title">{{ row.plotCode }} {{ row.plotName }}</div>
                  <div class="qc-info">行政区: {{ row.adminName || '-' }} | 土壤类型: {{ row.soilType || '-' }}</div>
                  <div class="qc-info">pH: {{ row.ph || '-' }} | 有机质: {{ row.organicMatter || '-' }} | 面积: {{ fmtArea(row.area) }}</div>
                </div>
              </template>
            </div>
            <div class="pager-row">
              <button :disabled="queryResult.current <= 1" @click="doQuery(queryResult.current - 1)">‹ 上一页</button>
              <button :disabled="queryResult.current >= queryResult.pages" @click="doQuery(queryResult.current + 1)">下一页 ›</button>
            </div>
          </div>
        </div>
      </div>
    </Transition>

    <!-- Toast -->
    <Transition name="fade">
      <div v-if="toast.show" :class="['toast', toast.type]">{{ toast.msg }}</div>
    </Transition>

    <!-- AI 对话面板（按钮已合并进右下 fab-bar 工具栏） -->


    <!-- AI 对话面板 -->
    <Transition name="slide">
      <div v-if="chatOpen" class="ai-chat" :style="chatStyle">
        <div class="ac-resize" @pointerdown="startChatResize" title="拖拽缩放"></div>
        <div class="ac-header">
          <span>🤖 土壤AI助手</span>
          <div class="ac-header-actions">
            <button
              class="ac-end"
              @click="endConversation"
              :disabled="committing || chatThinking"
              title="结束本轮对话并保存到长期记忆"
            >{{ committing ? '保存中…' : '结束本轮' }}</button>
            <button class="ac-close" @click="chatOpen = false">✕</button>
          </div>
        </div>
        <div class="ac-body" ref="chatBodyRef">
          <div v-if="chatHistory.length === 0" class="ac-welcome">
            <div class="ac-welcome-title">👋 你好，我是土壤 AI 助手</div>
            <div class="ac-welcome-sub">你可以试着问我：</div>
            <div class="ac-suggest">
              <button v-for="q in chatSuggestions" :key="q" class="ac-chip" @click="sendChat(q)">{{ q }}</button>
            </div>
          </div>
          <div v-for="(msg, i) in chatHistory" :key="i" :class="['ac-msg', msg.role]">
            <div class="ac-avatar">{{ msg.role === 'user' ? '🙋' : '🤖' }}</div>
            <div v-if="msg.role === 'user'" class="ac-bubble">{{ msg.content }}</div>
            <div v-else class="ac-bubble markdown-body" v-html="renderMarkdown(msg.content)"></div>
          </div>
          <div v-if="chatThinking" class="ac-msg assistant">
            <div class="ac-bubble thinking">
              <span class="dot-pulse"></span>
              <span class="calling-text">{{ agentCalling ? '智能体正在调用：' + agentCalling + ' …' : '智能体思考中…' }}</span>
            </div>
          </div>
        </div>
        <div v-if="mapContextHint" class="ac-context-hint">{{ mapContextHint }}</div>
        <div class="ac-footer">
          <input v-model="chatInput" placeholder="问土壤相关问题..." @keyup.enter="sendChat" />
          <button @click="sendChat" :disabled="chatThinking">发送</button>
        </div>
      </div>
    </Transition>

    <!-- 添加图层组对话框 -->
    <AddLayerGroupDialog v-model="addLayerOpen" />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick, computed, watch } from 'vue'
import { surveyApi, agentApi, soilDataApi, layerGroupApi, queryRecordApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import AddLayerGroupDialog from '@/components/AddLayerGroupDialog.vue'
import SelectDropdown from '@/components/SelectDropdown.vue'
import * as echarts from 'echarts'

// OpenLayers ES import
import 'ol/ol.css'
import Map from 'ol/Map'
import View from 'ol/View'
import TileLayer from 'ol/layer/Tile'
import TileWMS from 'ol/source/TileWMS'
import XYZ from 'ol/source/XYZ'
import { fromLonLat, transform } from 'ol/proj'
import { defaults as defaultControls } from 'ol/control/defaults'
import ScaleLine from 'ol/control/ScaleLine'
import Overlay from 'ol/Overlay'
import Feature from 'ol/Feature'
import Polygon from 'ol/geom/Polygon'
import Point from 'ol/geom/Point'
import LineString from 'ol/geom/LineString'
import VectorLayer from 'ol/layer/Vector'
import VectorSource from 'ol/source/Vector'
import Style from 'ol/style/Style'
import Stroke from 'ol/style/Stroke'
import Fill from 'ol/style/Fill'
import Circle from 'ol/style/Circle'
import GeoJSON from 'ol/format/GeoJSON'
import { getArea, getLength } from 'ol/sphere'

// ===== 面板 =====
// 安卓风格底部抽屉：可拖拽伸缩、点击把手折叠/展开；默认收起（仅露把手+标题，不挡地图）
// 向下拖到最小高度即关闭抽屉（onClose）。使用 Pointer Events + 指针捕获，鼠标/触屏均可靠
function useSheet(opts = {}) {
  const peek = opts.peek ?? 10
  const max = opts.max ?? 85
  const initial = opts.initial ?? peek
  const onClose = opts.onClose
  const collapsed = ref(true)
  const heightVh = ref(initial)
  function apply(c) { collapsed.value = c; heightVh.value = c ? peek : max }
  function toggle() { apply(!collapsed.value) }
  function onDrag(e) {
    e.preventDefault()
    const handle = e.currentTarget
    try { handle.setPointerCapture(e.pointerId) } catch (_) {}
    const startY = e.clientY
    const startH = heightVh.value
    let moved = 0
    let dir = 0
    const move = (ev) => {
      const y = ev.clientY
      moved = Math.max(moved, Math.abs(y - startY))
      if (y - startY !== 0) dir = y - startY
      const h = Math.min(max, Math.max(peek, startH + (startY - y) / window.innerHeight * 100))
      heightVh.value = h
    }
    const end = () => {
      handle.removeEventListener('pointermove', move)
      handle.removeEventListener('pointerup', end)
      handle.removeEventListener('pointercancel', end)
      if (moved < 6) { toggle(); return }             // 轻点把手：折叠/展开切换
      if (dir > 0 && heightVh.value <= peek + 1) { onClose && onClose(); return } // 向下拖到底→关闭
      collapsed.value = heightVh.value <= peek + 1    // 其余：保留拖拽出的任意高度（自由调节）
    }
    handle.addEventListener('pointermove', move)
    handle.addEventListener('pointerup', end)
    handle.addEventListener('pointercancel', end)
  }
  return { collapsed, height: heightVh, toggle, onDrag, collapse: () => apply(true) }
}

const activeTab = ref('dashboard')
const panelOpen = ref(false)
const { height: bpHeight, onDrag: bpDrag, collapse: bpCollapse } =
  useSheet({ peek: 10, max: 85, onClose: () => { panelOpen.value = false } })
const { height: fdHeight, onDrag: fdDrag, collapse: fdCollapse } =
  useSheet({ peek: 10, max: 85, onClose: () => closeFeaturePopup() })
// 结果类面板（缓冲区/测量/叠加/适宜性）共用一个可伸缩实例，默认 60vh，范围 20~90vh
const { height: rsHeight, onDrag: rsDrag } = useSheet({ peek: 20, max: 90, initial: 60 })
const menuOpen = ref(false)
const activeTool = ref(null) // null | 'theme' | 'legend' | 'data'
const panelTitle = computed(() => {
  const map = { dashboard: '数据总览', query: '图斑查询', stats: '统计分析', acid: '酸化分析', advanced: '高级统计' }
  return map[activeTab.value] || ''
})

function openTab(tab) {
  if (activeTab.value === tab && panelOpen.value) {
    panelOpen.value = false
  } else {
    activeTab.value = tab
    panelOpen.value = true
    bpCollapse()
    menuOpen.value = false
  }
}

function toggleTool(tool) {
  if (menuOpen.value && activeTool.value === tool) {
    // 再次点击同一图标 -> 关闭菜单
    menuOpen.value = false
  } else {
    activeTool.value = tool
    menuOpen.value = true
    chatOpen.value = false
  }
}

// 第一个开关按钮：纯切换工具栏开合，不依赖当前 activeTool
// 打开"添加图层组"对话框
const addLayerOpen = ref(false)
function openAddLayerDialog() {
  addLayerOpen.value = true
  // 收起工具栏避免遮挡
  menuOpen.value = false
}

function toggleToolbar() {
  if (menuOpen.value) {
    menuOpen.value = false
  } else {
    // 展开时默认显示专题图
    activeTool.value = 'theme'
    menuOpen.value = true
    chatOpen.value = false
  }
}

const currentThemeLabel = computed(
  () => themes.value.find((t) => t.key === currentTheme.value)?.label || '',
)

// ===== Toast =====
const toast = reactive({ show: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') {
  toast.show = true; toast.msg = msg; toast.type = type
  setTimeout(() => toast.show = false, 2500)
}

// ===== 仪表盘 =====
const dash = reactive({})
async function loadDashboard() {
  try {
    // 拦截器已解包 Result，res.data 即后端 data 字段
    const res = await surveyApi.dashboard()
    Object.assign(dash, res.data)
    // 仪表盘数据加载后刷新图表
    renderChart()
  } catch { /* */ }
}

function fmtArea(val) {
  if (val == null) return '-'
  const n = Number(val)
  if (n >= 10000) return (n / 10000).toFixed(2) + '万'
  return n.toFixed(2)
}

// ===== Echarts 统计图表 =====
const chartRef = ref(null)
let chartInstance = null
const activeChart = ref('soilGroup')
const chartDataCache = reactive({
  soilGroup: [],
  nutrient: [],
  phRange: [],
})

const chartTabs = [
  { key: 'soilGroup', label: '土类分布' },
  { key: 'nutrient', label: '养分均值' },
  { key: 'phRange', label: 'pH分布' },
]

async function loadChartData(key) {
  if (chartDataCache[key] && chartDataCache[key].length) return
  try {
    let res
    if (key === 'soilGroup') {
      res = await surveyApi.statBySoilGroup()
    } else if (key === 'nutrient') {
      res = await surveyApi.statNutrientAvg()
    } else if (key === 'phRange') {
      res = await surveyApi.statPhFine()
    }
    chartDataCache[key] = res?.data || []
  } catch (e) {
    console.error('加载图表数据失败:', key, e)
  }
}

async function switchChart(key) {
  activeChart.value = key
  await loadChartData(key)
  renderChart()
}

function renderChart() {
  if (!chartRef.value) return
  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }

  let option = {}
  switch (activeChart.value) {
    case 'soilGroup':
      option = getSoilGroupChartOption()
      break
    case 'nutrient':
      option = getNutrientChartOption()
      break
    case 'phRange':
      option = getPhRangeChartOption()
      break
  }

  chartInstance.setOption(option, true)
}

function getSoilGroupChartOption() {
  const rows = chartDataCache.soilGroup || []
  const data = rows.map((r) => ({ name: r.label || '未分类', value: Number(r.count || 0) }))

  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: '5%', left: 'center', textStyle: { fontSize: 11 } },
    series: [{
      name: '土类分布',
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      label: { show: false, position: 'center' },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
      labelLine: { show: false },
      data
    }]
  }
}

function getNutrientChartOption() {
  const rows = chartDataCache.nutrient || []
  const names = rows.map((r) => r.label)
  const values = rows.map((r) => Number(r.value || 0))

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: names, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value' },
    series: [{
      name: '养分均值',
      type: 'bar',
      data: values,
      itemStyle: { color: '#2d8a45' },
      label: { show: true, position: 'top' }
    }]
  }
}

function getPhRangeChartOption() {
  const rows = chartDataCache.phRange || []
  const labels = rows.map((r) => r.label)
  const values = rows.map((r) => Number(r.count || 0))

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: labels, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value', name: '图斑数' },
    series: [{
      name: 'pH分布',
      type: 'line',
      smooth: true,
      data: values,
      itemStyle: { color: '#ff6b6b' },
      areaStyle: { color: 'rgba(255, 107, 107, 0.3)' },
      label: { show: true, position: 'top' }
    }]
  }
}

// 监听面板打开状态，打开时渲染图表
watch([panelOpen, activeTab], ([isOpen, tab]) => {
  if (isOpen && tab === 'dashboard') {
    nextTick(async () => {
      await loadChartData(activeChart.value)
      renderChart()
    })
  }
})



// 窗口大小变化时重绘图表
function handleResize() {
  if (chartInstance) chartInstance.resize()
}

// ===== 字段枚举值 =====
const fieldValues = reactive({
  soilGroup: [],
  soilSubgroup: [],
})

async function loadFieldValues(field, parentField = null, parentValue = null) {
  try {
    const params = {}
    if (parentField && parentValue) {
      params.parentField = parentField
      params.parentValue = parentValue
    }
    const res = await surveyApi.getFieldValues(field, params)
    fieldValues[field] = res.data
  } catch (e) {
    console.error('加载字段枚举值失败:', field, e)
  }
}

async function loadAllFieldValues() {
  await Promise.all([
    loadFieldValues('soilGroup'),
    loadFieldValues('soilSubgroup'),
  ])
}

// ===== 查询 =====
const querySource = ref('trsh_part')
const queryForm = reactive({
  soilGroup: '', soilSubgroup: '', phMin: null, phMax: null
})
const queryConditions = ref([])
const queryFieldOptions = [
  { value: 'landTypeName', label: '地类', type: 'text' },
  { value: 'provinceSoilGroup', label: '土类', type: 'text' },
  { value: 'provinceSoilSubgroup', label: '亚类', type: 'text' },
  { value: 'provinceSoilGenus', label: '土属', type: 'text' },
  { value: 'provinceSoilSpecies', label: '土种', type: 'text' },
  { value: 'organicMatter', label: '有机质(g/kg)', type: 'number', hint: '例如：20' },
  { value: 'totalNitrogen', label: '全氮(g/kg)', type: 'number', hint: '例如：1.5' },
  { value: 'availablePhosphorus', label: '有效磷(mg/kg)', type: 'number', hint: '例如：15' },
  { value: 'availablePotassium', label: '速效钾(mg/kg)', type: 'number', hint: '例如：100' },
  { value: 'ph2016', label: '2016年pH', type: 'number', hint: '例如：5.5' },
  { value: 'ph2008', label: '2008年pH', type: 'number', hint: '例如：5.8' },
  { value: 'ph1982', label: '1982年pH', type: 'number', hint: '例如：6.0' },
  { value: 'pa2016', label: '2016年酸度', type: 'number', hint: '例如：0' },
  { value: 'pa2008', label: '2008年酸度', type: 'number', hint: '例如：0' },
  { value: 'pa1982', label: '1982年酸度', type: 'number', hint: '例如：0' },
  { value: 'slope', label: '坡度(°)', type: 'number', hint: '例如：10' },
  { value: 'aspect', label: '坡向', type: 'text', hint: '例如：南' },
  { value: 'elevation', label: '海拔(m)', type: 'number', hint: '例如：500' },
  { value: 'landform', label: '地貌', type: 'text', hint: '例如：山地丘陵' },
  { value: 'annualTemp', label: '年均温(℃)', type: 'number', hint: '例如：18.5' },
  { value: 'annualPrecipitation', label: '年降水量(mm)', type: 'number', hint: '例如：1600' },
  { value: 'climateZone', label: '气候带', type: 'text', hint: '例如：南亚热带' },
  { value: 'irrigation', label: '灌溉条件', type: 'text', hint: '例如：可灌溉' },
  { value: 'fArea', label: '面积', type: 'number', hint: '例如：100' },
]
const textOperators = [
  { value: 'eq', label: '等于' },
  { value: 'ne', label: '不等于' },
  { value: 'like', label: '包含' },
]
const numberOperators = [
  { value: 'eq', label: '等于' },
  { value: 'ne', label: '不等于' },
  { value: 'gt', label: '大于' },
  { value: 'gte', label: '大于等于' },
  { value: 'lt', label: '小于' },
  { value: 'lte', label: '小于等于' },
]
function getFieldType(field) {
  const opt = queryFieldOptions.find(o => o.value === field)
  return opt ? opt.type : 'text'
}
function getPlaceholder(field) {
  const opt = queryFieldOptions.find(o => o.value === field)
  return opt ? (opt.hint || '请输入') : '值'
}
function getOperators(field) {
  return getFieldType(field) === 'number' ? numberOperators : textOperators
}
function onCondFieldChange(idx) {
  const cond = queryConditions.value[idx]
  cond.value = ''
  cond.operator = getOperators(cond.field)[0].value
}
function addCondition() {
  queryConditions.value.push({ field: '', operator: 'eq', value: '' })
}
function removeCondition(idx) {
  queryConditions.value.splice(idx, 1)
}

const soilDataForm = reactive({
  plotCode: '', plotName: '', adminName: '', soilType: '',
  phMin: null, phMax: null
})
const queryLoading = ref(false)
const queryResult = ref(null)
const queryTotalArea = ref(null)
const queryResultModal = ref(false)

async function doQuery(page = 1) {
  queryLoading.value = true
  try {
    let params = { page: page, size: 15 }
    let apiCall = null

    if (querySource.value === 'trsh_part') {
      params = { ...params, ...queryForm }
      Object.keys(params).forEach(k => { if (params[k] === '' || params[k] == null) delete params[k] })
      const validConditions = queryConditions.value.filter(c => c.field && c.value !== '')
      if (validConditions.length) {
        params.conditions = validConditions
      }
      apiCall = surveyApi.query(params)
    } else {
      params = { ...params, ...soilDataForm }
      Object.keys(params).forEach(k => { if (params[k] === '' || params[k] == null) delete params[k] })
      apiCall = soilDataApi.query(params)
    }

    const res = await apiCall
    // 拦截器已解包 Result，res.data 即后端 data（{ page, totalArea }）
    queryResult.value = res.data.page || res.data
    queryTotalArea.value = res.data.totalArea ?? null
    queryResultModal.value = true
    if (!queryResult.value.records.length) showToast('未查到数据', 'info')
  } catch (e) {
    console.error('查询失败:', e)
    showToast(e.message || '查询失败', 'error')
  } finally { queryLoading.value = false }
}

// 生成查询条件描述作为记录名称
function generateQueryRecordName() {
  const parts = []
  const sourceLabel = querySource.value === 'trsh_part' ? '土壤普查' : '土壤样点'
  parts.push(sourceLabel + '查询')

  if (querySource.value === 'trsh_part') {
    // 土类
    if (queryForm.soilGroup) parts.push(queryForm.soilGroup)
    // 亚类
    if (queryForm.soilSubgroup) parts.push(queryForm.soilSubgroup)
    // pH范围
    if (queryForm.phMin != null && queryForm.phMax != null) {
      parts.push(`pH${queryForm.phMin}-${queryForm.phMax}`)
    } else if (queryForm.phMin != null) {
      parts.push(`pH≥${queryForm.phMin}`)
    } else if (queryForm.phMax != null) {
      parts.push(`pH≤${queryForm.phMax}`)
    }
    // 动态条件
    const validConditions = queryConditions.value.filter((c) => c.field && c.value !== '')
    validConditions.forEach(cond => {
      const fieldOpt = queryFieldOptions.find(f => f.value === cond.field)
      const fieldLabel = fieldOpt ? fieldOpt.label : cond.field
      const opMap = { eq: '=', gt: '>', gte: '>=', lt: '<', lte: '<=', like: '包含' }
      const opLabel = opMap[cond.operator] || cond.operator
      parts.push(`${fieldLabel}${opLabel}${cond.value}`)
    })
  } else {
    // soil_data 查询条件
    if (soilDataForm.plotCode) parts.push(soilDataForm.plotCode)
    if (soilDataForm.plotName) parts.push(soilDataForm.plotName)
    if (soilDataForm.adminName) parts.push(soilDataForm.adminName)
    if (soilDataForm.soilType) parts.push(soilDataForm.soilType)
    // pH范围
    if (soilDataForm.phMin != null && soilDataForm.phMax != null) {
      parts.push(`pH${soilDataForm.phMin}-${soilDataForm.phMax}`)
    } else if (soilDataForm.phMin != null) {
      parts.push(`pH≥${soilDataForm.phMin}`)
    } else if (soilDataForm.phMax != null) {
      parts.push(`pH≤${soilDataForm.phMax}`)
    }
  }

  // 如果没有任何具体条件，添加时间戳
  if (parts.length <= 1) {
    const now = new Date()
    const timeStr = `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}:${now.getSeconds().toString().padStart(2, '0')}`
    parts.push(timeStr)
  }

  return parts.join(' ')
}

async function saveQuery() {
  if (!queryResult.value || queryResult.value.total == null) {
    showToast('请先执行一次查询', 'info')
    return
  }

  // 自动生成基于查询条件的名称
  const name = generateQueryRecordName()

  let params = {}
  if (querySource.value === 'trsh_part') {
    params = { ...queryForm }
    Object.keys(params).forEach((k) => { if (params[k] === '' || params[k] == null) delete params[k] })
    const validConditions = queryConditions.value.filter((c) => c.field && c.value !== '')
    if (validConditions.length) params.conditions = validConditions
  } else {
    params = { ...soilDataForm }
    Object.keys(params).forEach((k) => { if (params[k] === '' || params[k] == null) delete params[k] })
  }

  try {
    await queryRecordApi.save({
      recordName: name,
      source: querySource.value,
      queryParams: JSON.stringify(params),
      resultCount: queryResult.value.total || 0,
      totalArea: queryTotalArea.value,
    })
    showToast('查询记录已保存', 'success')
  } catch (e) {
    showToast(e.message || '保存失败', 'error')
  }
}

function resetQuery() {
  if (querySource.value === 'trsh_part') {
    Object.assign(queryForm, { soilGroup: '', soilSubgroup: '', phMin: null, phMax: null })
    queryConditions.value = []
  } else {
    Object.assign(soilDataForm, { plotCode: '', plotName: '', adminName: '', soilType: '', phMin: null, phMax: null })
  }
  queryResult.value = null
  queryTotalArea.value = null
  queryResultModal.value = false
}

// ===== 统计 =====
const statSource = ref('trsh_part')
const statType = ref('')
const statLoading = ref(false)
const statData = ref([])

const statOptions = computed(() => {
  if (statSource.value === 'soil_data') {
    return [
      { value: 'soil-type', label: '按土壤类型' },
      { value: 'admin', label: '按行政区' },
      { value: 'ph', label: 'pH分布' },
      { value: 'organic-matter', label: '有机质分布' },
      { value: 'acid', label: '酸化统计' },
    ]
  }
  return [
    { value: 'soil-group', label: '按土类' },
    { value: 'soil-subgroup', label: '按亚类' },
    { value: 'land-type', label: '按地类' },
    { value: 'province', label: '按省份' },
    { value: 'city', label: '按城市' },
    { value: 'ph', label: 'pH分布' },
    { value: 'organic-matter', label: '有机质分布' },
    { value: 'total-nitrogen', label: '全氮分布' },
    { value: 'ph-change', label: 'pH变化趋势' },
    { value: 'climate-zone', label: '气候带' },
    { value: 'landform', label: '地貌' },
    { value: 'slope', label: '坡度' },
    { value: 'irrigation', label: '灌溉条件' },
  ]
})

const statApiMapTrshPart = {
  'soil-group': surveyApi.statBySoilGroup,
  'soil-subgroup': surveyApi.statBySoilSubgroup,
  'land-type': surveyApi.statByLandType,
  'province': surveyApi.statByProvince,
  'city': surveyApi.statByCity,
  'ph': surveyApi.statPh,
  'organic-matter': surveyApi.statOrganicMatter,
  'total-nitrogen': surveyApi.statTotalNitrogen,
  'ph-change': surveyApi.statPhChange,
  'climate-zone': surveyApi.statClimateZone,
  'landform': surveyApi.statLandform,
  'slope': surveyApi.statSlope,
  'irrigation': surveyApi.statByIrrigation,
}

const statApiMapSoilData = {
  'soil-type': soilDataApi.statBySoilType,
  'admin': soilDataApi.statByAdmin,
  'ph': soilDataApi.statPh,
  'organic-matter': soilDataApi.statOrganicMatter,
  'acid': soilDataApi.statAcid,
}
// ===== 空间分析工具 =====
const analysisDialogVisible = ref(false)
const analysisDistance = ref(500)
const analysisLoading = ref(false)
let analysisLayer = null
let selectedAnalysisPoint = null
// 记录用户最近一次地图点击的坐标（用于传给 Agent）
const lastClickedCoord = reactive({ lng: null, lat: null })
// 聊天面板底部提示文字：告知用户已选中的地图对象
const mapContextHint = computed(() => {
  if (featurePopup.plotId && featurePopup.plotName) {
    const lng = lastClickedCoord.lng?.toFixed(6) ?? ''
    const lat = lastClickedCoord.lat?.toFixed(6) ?? ''
    return `📍 已选中地块：${featurePopup.plotName}（${lng}, ${lat}）`
  }
  if (lastClickedCoord.lng != null) {
    return `📍 已选中坐标：${lastClickedCoord.lng.toFixed(6)}, ${lastClickedCoord.lat.toFixed(6)}`
  }
  return ''
})

// 缓冲区分析结果
const bufferResultVisible = ref(false)
const bufferResultData = ref({
  bufferArea: 0,
  totalIntersectionArea: 0,
  plotCount: 0,
  plots: []
})

// 计算覆盖率（相交面积 / 缓冲区面积 * 100）
const coveragePercentage = computed(() => {
  if (!bufferResultData.value.bufferArea || bufferResultData.value.bufferArea === 0) {
    return 0
  }
  const percentage = (bufferResultData.value.totalIntersectionArea / bufferResultData.value.bufferArea) * 100
  return Math.min(percentage, 100).toFixed(1) // 最大不超过100%
})

// 选择分析工具
function selectAnalysisTool(mode) {
  menuOpen.value = false
  showToast('请在地图上点击选择位置进行缓冲区分析', 'info')
}

// 地图点击处理 - 分析模式
function onAnalysisMapClick(evt) {
  evt.stopPropagation()
  
  // 将地图坐标转换为 WGS84 经纬度
  const view = map.getView()
  const projection = view.getProjection()
  const wgs84Coord = transform(evt.coordinate, projection, 'EPSG:4326')
  
  selectedAnalysisPoint = {
    mapCoord: evt.coordinate,
    lng: wgs84Coord[0],
    lat: wgs84Coord[1]
  }
  
  // 显示临时标记点
  showAnalysisMarker(selectedAnalysisPoint.mapCoord)
  
  // 打开参数对话框
  openAnalysisDialog()
}

// 显示分析标记点
function showAnalysisMarker(coord) {
  removeAnalysisLayer()
  
  const marker = new Feature({
    geometry: new Point(coord)
  })
  marker.setStyle(new Style({
    image: new Circle({
      radius: 8,
      fill: new Fill({ color: '#ff6b35' }),
      stroke: new Stroke({ color: '#fff', width: 2 })
    })
  }))
  
  const source = new VectorSource({ features: [marker] })
  analysisLayer = new VectorLayer({
    source,
    zIndex: 999
  })
  
  map.addLayer(analysisLayer)
}

// 清除分析图层
function removeAnalysisLayer() {
  if (analysisLayer) {
    map.removeLayer(analysisLayer)
    analysisLayer = null
  }
}

// 打开分析对话框
function openAnalysisDialog() {
  analysisDistance.value = 500
  analysisDialogVisible.value = true
}

// 关闭分析对话框
function closeAnalysisDialog() {
  analysisDialogVisible.value = false
  // 注意：不移除analysisLayer，因为它是分析结果，需要保留在地图上
  // removeAnalysisLayer()
  selectedAnalysisPoint = null
  // 退出分析工具模式，恢复正常的地图点击行为
  activeTool.value = null
}

// 关闭缓冲区结果面板
function closeBufferResult() {
  bufferResultVisible.value = false
  // 清除地图上的缓冲区图层
  removeAnalysisLayer()
}

// 清除缓冲区（保留面板）
function clearBufferOnMap() {
  removeAnalysisLayer()
  showToast('已清除地图上的缓冲区', 'info')
}

// 缩放到指定地块
function zoomToPlot(plot) {
  if (!plot.geometry) return
  
  try {
    const geojson = typeof plot.geometry === 'string' ? JSON.parse(plot.geometry) : plot.geometry
    // ST_AsGeoJSON 返回的是裸几何，用 readGeometry 解析后包成 Feature
    const geom = new GeoJSON().readGeometry(geojson, {
      featureProjection: 'EPSG:3857',
      dataProjection: 'EPSG:4326'
    })
    const feature = new Feature({ geometry: geom })
    const features = [feature]

    if (features.length > 0) {
      const extent = features[0].getGeometry().getExtent()
      map.getView().fit(extent, { padding: [50, 50, 50, 50], duration: 500 })
      showToast(`已定位到: ${plot.plotName || '未命名地块'}`, 'info')
    }
  } catch (error) {
    console.error('缩放到地块失败:', error)
  }
}

// 执行分析
async function executeAnalysis() {
  if (!selectedAnalysisPoint) {
    showToast('请先在地图上选择位置', 'error')
    return
  }
  
  if (!analysisDistance.value || analysisDistance.value <= 0) {
    showToast('请输入有效的距离', 'error')
    return
  }
  
  analysisLoading.value = true
  
  try {
    // 1. 创建缓冲区
    console.log('开始缓冲区分析:', selectedAnalysisPoint, '距离:', analysisDistance.value)
    const bufferRes = await surveyApi.createBufferByCoord(
      selectedAnalysisPoint.lng,
      selectedAnalysisPoint.lat,
      analysisDistance.value
    )
    
    console.log('缓冲区API响应:', bufferRes)
    
    if (bufferRes.code === 200 && bufferRes.data) {
      // 清除旧图层
      if (analysisLayer) {
        map.removeLayer(analysisLayer)
      }
      
      // 解析 GeoJSON 并添加到地图
      const geojson = JSON.parse(bufferRes.data.geometry)
      addAnalysisResultToMap(geojson)
      
      // 2. 查询相交地块
      const plotsRes = await surveyApi.findPlotsInBuffer(
        selectedAnalysisPoint.lng,
        selectedAnalysisPoint.lat,
        analysisDistance.value
      )
      
      if (plotsRes.code === 200 && plotsRes.data) {
        bufferResultData.value = plotsRes.data
        bufferResultVisible.value = true
        console.log('相交地块数据:', plotsRes.data)
      }
      
      showToast('缓冲区分析成功', 'success')
      closeAnalysisDialog()
    }
  } catch (error) {
    console.error('缓冲区分析失败:', error)
    showToast('分析失败: ' + error.message, 'error')
  } finally {
    analysisLoading.value = false
  }
}

// 添加分析结果到地图
function addAnalysisResultToMap(geojson) {
  console.log('添加分析结果到地图，GeoJSON类型:', geojson.type)
  // ST_AsGeoJSON 返回的是裸几何（非 Feature），必须用 readGeometry 解析后包成 Feature
  const geom = new GeoJSON().readGeometry(geojson, {
    dataProjection: 'EPSG:3857',
    featureProjection: 'EPSG:3857'
  })
  const feature = new Feature({ geometry: geom })
  feature.setStyle(new Style({
    stroke: new Stroke({ color: '#ff0000', width: 3 }),
    fill: new Fill({ color: 'rgba(255, 0, 0, 0.4)' })
  }))
  const features = [feature]

  console.log('解析出的features数量:', features.length)
  if (features.length === 0) {
    console.error('没有解析出任何features！')
    return
  }

  const source = new VectorSource({ features })
  
  // 缓冲区分析使用红色
  analysisLayer = new VectorLayer({
    source,
    style: new Style({
      stroke: new Stroke({ color: '#ff0000', width: 3 }),
      fill: new Fill({ color: 'rgba(255, 0, 0, 0.4)' })
    }),
    zIndex: 1000
  })
  
  console.log('准备添加图层到地图...')
  map.addLayer(analysisLayer)
  console.log('图层已添加到地图')
  
  // 缩放到分析结果范围
  if (features.length > 0) {
    const extent = source.getExtent()
    console.log('extent:', extent)
    map.getView().fit(extent, { padding: [50, 50, 50, 50], duration: 500 })
    console.log('地图已缩放到extent')
  }
}

// ===== 缓冲区分析（保留旧版本兼容） =====
const bufferDialogVisible = ref(false)
const bufferDistance = ref(500)
const bufferLoading = ref(false)
let bufferLayer = null

function showBufferDialog() {
  bufferDialogVisible.value = true
}

function closeBufferDialog() {
  bufferDialogVisible.value = false
}

async function executeBuffer() {
  if (!featurePopup.plotId) {
    showToast('请先选择地块', 'error')
    return
  }

  if (!bufferDistance.value || bufferDistance.value <= 0) {
    showToast('请输入有效的缓冲距离', 'error')
    return
  }

  bufferLoading.value = true

  try {
    const res = await surveyApi.createBuffer(featurePopup.plotId, bufferDistance.value)

    if (res.code === 200 && res.data) {
      // 清除旧图层
      if (bufferLayer) {
        map.removeLayer(bufferLayer)
      }

      // 解析 GeoJSON 并添加到地图
      const geojson = JSON.parse(res.data.geometry)
      addBufferLayerToMap(geojson)

      showToast('缓冲区分析成功', 'success')
      closeBufferDialog()
    }
  } catch (error) {
    showToast('缓冲区分析失败: ' + error.message, 'error')
  } finally {
    bufferLoading.value = false
  }
}

function addBufferLayerToMap(geojson) {
  // ST_AsGeoJSON 返回的是裸几何（非 Feature），必须用 readGeometry 解析后包成 Feature
  const geom = new GeoJSON().readGeometry(geojson, {
    dataProjection: 'EPSG:3857',
    featureProjection: 'EPSG:3857'
  })
  const feature = new Feature({ geometry: geom })
  feature.setStyle(new Style({
    stroke: new Stroke({ color: '#ff0000', width: 2 }),
    fill: new Fill({ color: 'rgba(255, 0, 0, 0.2)' })
  }))
  const features = [feature]

  const source = new VectorSource({ features })

  bufferLayer = new VectorLayer({
    source,
    zIndex: 1000
  })

  map.addLayer(bufferLayer)

  // 缩放到缓冲区范围
  if (features.length > 0) {
    const extent = source.getExtent()
    map.getView().fit(extent, { padding: [50, 50, 50, 50], duration: 500 })
  }
}


async function loadStats() {
  if (!statType.value) return showToast('请选择统计维度', 'info')
  statLoading.value = true
  try {
    const fn = statSource.value === 'soil_data'
      ? statApiMapSoilData[statType.value]
      : statApiMapTrshPart[statType.value]
    if (!fn) return showToast('暂不支持', 'info')
    const res = await fn()
    statData.value = res.data
  } catch { showToast('加载失败', 'error') }
  finally { statLoading.value = false }
}

// ===== 统一地图点击处理 =====
function onMapSingleClick(evt) {
  // 优先处理测量模式
  if (measureMode.value) {
    onMeasureMapClick(evt)
    return
  }

  // 叠加分析绘制模式
  if (overlayDrawing.value) {
    onOverlayMapClick(evt)
    return
  }

  // 优先处理酸化分析模式
  if (acidDrawing.value) {
    onAcidMapClick(evt)
    return
  }

  // 土壤适宜性评价：点击分级点查看详情
  if (suitabilityLayer) {
    let hit = null
    map.forEachFeatureAtPixel(evt.pixel, (f) => {
      if (f.get('suit')) { hit = f; return true }
      return false
    }, { hitTolerance: 5, layerFilter: (l) => l === suitabilityLayer })
    if (hit) {
      const p = hit.get('suit')
      const name = p.soilGroup || p.countyName || '图斑'
      showToast(
        `🌱 ${name} ｜ 茶树适宜性：${p.gradeLabel}（${p.score}分）`,
        'info'
      )
      return
    }
  }
  
  // 其次处理分析工具模式
  if (activeTool.value === 'analysis' && selectedAnalysisPoint === null) {
    onAnalysisMapClick(evt)
    return
  }
  
  // 普通模式：查询土壤属性
  onMapClick(evt)
}

// ===== 酸化分析（多边形绘制） =====
const acidPhThreshold = ref(5.5)
const acidDrawing = ref(false)
const acidLoading = ref(false)
const acidResult = ref(null)
const acidCountyStats = ref([])
const acidSoilGroupStats = ref([])
const acidPoints = ref([])
let acidDrawLayer = null

function toggleAcidDraw() {
  if (acidDrawing.value) {
    acidDrawing.value = false
    acidPoints.value = []
    removeAcidDrawLayer()
  } else {
    acidDrawing.value = true
    acidPoints.value = []
    removeAcidDrawLayer()
    showToast('点击地图添加顶点，至少3个点后点击"完成绘制"', 'info')
  }
}

function removeAcidDrawLayer() {
  if (acidDrawLayer) {
    map.removeLayer(acidDrawLayer)
    acidDrawLayer = null
  }
}

function onAcidMapClick(evt) {
  if (!acidDrawing.value) return
  evt.stopPropagation()

  console.log('[AcidMapClick] 点击坐标:', evt.coordinate)

  // 将地图坐标转换为 WGS84 经纬度
  const view = map.getView()
  const projection = view.getProjection()
  const wgs84Coord = transform(evt.coordinate, projection, 'EPSG:4326')

  // 添加新点
  acidPoints.value.push({
    mapCoord: evt.coordinate,
    lng: wgs84Coord[0],
    lat: wgs84Coord[1]
  })

  console.log('[AcidMapClick] 当前顶点数:', acidPoints.value.length)

  // 更新绘制图层
  updateAcidDrawLayer(projection)

  if (acidPoints.value.length >= 3) {
    showToast(`已添加 ${acidPoints.value.length} 个顶点，可点击"完成绘制"`, 'info')
  }
}

function updateAcidDrawLayer(projection) {
  removeAcidDrawLayer()

  if (acidPoints.value.length === 0) return

  const features = []

  // 绘制顶点标记
  for (const pt of acidPoints.value) {
    const marker = new Feature({
      geometry: new Point(pt.mapCoord)
    })
    marker.setStyle(new Style({
      image: new Circle({
        radius: 5,
        fill: new Fill({ color: '#e74c3c' }),
        stroke: new Stroke({ color: '#fff', width: 2 })
      })
    }))
    features.push(marker)
  }

  // 如果至少2个点，绘制连线
  if (acidPoints.value.length >= 2) {
    const lineCoords = acidPoints.value.map(p => p.mapCoord)
    const lineFeature = new Feature({
      geometry: new LineString(lineCoords)
    })
    lineFeature.setStyle(new Style({
      stroke: new Stroke({ color: '#e74c3c', width: 2, lineDash: [5, 5] })
    }))
    features.push(lineFeature)
  }

  // 如果至少3个点，绘制多边形预览
  if (acidPoints.value.length >= 3) {
    const polyCoords = acidPoints.value.map(p => p.mapCoord)
    const polyFeature = new Feature({
      geometry: new Polygon([polyCoords])
    })
    polyFeature.setStyle(new Style({
      stroke: new Stroke({ color: '#e74c3c', width: 2 }),
      fill: new Fill({ color: 'rgba(231,76,60,0.1)' })
    }))
    features.push(polyFeature)
  }

  acidDrawLayer = new VectorLayer({
    source: new VectorSource({ features }),
    zIndex: 999
  })
  map.addLayer(acidDrawLayer)
}

function finishAcidDraw() {
  if (acidPoints.value.length < 3) {
    showToast('至少需要3个顶点', 'info')
    return
  }

  // 计算多边形的包围盒
  const lngs = acidPoints.value.map(p => p.lng)
  const lats = acidPoints.value.map(p => p.lat)
  const minLng = Math.min(...lngs)
  const maxLng = Math.max(...lngs)
  const minLat = Math.min(...lats)
  const maxLat = Math.max(...lats)

  console.log('[AcidDraw] 完成绘制，包围盒:', { minLng, minLat, maxLng, maxLat })

  // 绘制最终多边形
  const projection = map.getView().getProjection()
  const polyCoords = acidPoints.value.map(p => p.mapCoord)
  const polyFeature = new Feature({
    geometry: new Polygon([polyCoords])
  })
  polyFeature.setStyle(new Style({
    stroke: new Stroke({ color: '#e74c3c', width: 2 }),
    fill: new Fill({ color: 'rgba(231,76,60,0.2)' })
  }))
  removeAcidDrawLayer()
  acidDrawLayer = new VectorLayer({
    source: new VectorSource({ features: [polyFeature] }),
    zIndex: 999
  })
  map.addLayer(acidDrawLayer)

  // 执行查询
  loadAcidResult(minLng, minLat, maxLng, maxLat)

  // 重置状态
  acidDrawing.value = false
  acidPoints.value = []
}

async function loadAcidResult(minLng, minLat, maxLng, maxLat) {
  acidLoading.value = true
  try {
    const ph = acidPhThreshold.value
    const params = new URLSearchParams({
      minLng: minLng.toFixed(6),
      minLat: minLat.toFixed(6),
      maxLng: maxLng.toFixed(6),
      maxLat: maxLat.toFixed(6),
      phThreshold: ph.toString()
    })

    console.log('酸化查询参数:', params.toString())

    // 查询酸化地块
    const res = await fetch(`/api/soil/survey/acid/bbox?${params}`)
    const json = await res.json()
    console.log('酸化地块查询结果:', json)

    if (json.code === 200) {
      // 查询面积
      const areaRes = await fetch(`/api/soil/survey/acid/area?${params}`)
      const areaJson = await areaRes.json()
      console.log('酸化面积查询结果:', areaJson)

      acidResult.value = {
        count: json.data?.length ?? 0,
        totalArea: areaJson.code === 200 ? areaJson.data : 0
      }
      // 按区县统计
      const countyRes = await fetch(`/api/soil/survey/acid/county?phThreshold=${ph}`)
      const countyJson = await countyRes.json()
      if (countyJson.code === 200) acidCountyStats.value = countyJson.data || []
      // 按土类统计
      const sgRes = await fetch(`/api/soil/survey/acid/soil-group?phThreshold=${ph}`)
      const sgJson = await sgRes.json()
      if (sgJson.code === 200) acidSoilGroupStats.value = sgJson.data || []
    } else {
      showToast(json.message || '查询失败', 'error')
    }
  } catch (e) {
    console.error('酸化查询异常:', e)
    showToast('网络异常', 'error')
  } finally {
    acidLoading.value = false
  }
}

async function loadAcidStats() {
  // 全省统计：使用极大 bbox 覆盖全国
  await loadAcidResult(-180, -90, 180, 90)
  removeAcidDrawLayer()
  acidDrawing.value = false
  acidPoints.value = []
}

// ===== 测量工具（距离 / 面积，基于 ol/sphere 测地计算） =====
const measureMode = ref(null)     // null | 'distance' | 'area'
const measureActive = ref(false)
const measurePoints = ref([])     // [{ mapCoord:[x,y], lng, lat }]
const measureResult = ref({ distance: 0, area: 0 })
let measureLayer = null

// 开始测量（先清空上一笔）
function startMeasure(mode) {
  clearMeasure()
  measureMode.value = mode
  measureActive.value = true
  menuOpen.value = false
  showToast(
    mode === 'distance' ? '距离测量：点击地图添加顶点' : '面积量算：点击地图添加顶点（≥3 个）',
    'info'
  )
}

// 结束打点（保留结果）
function stopMeasure() {
  measureMode.value = null
}

// 地图点击：添加顶点并实时计算
function onMeasureMapClick(evt) {
  evt.stopPropagation()
  const projection = map.getView().getProjection()
  const wgs84Coord = transform(evt.coordinate, projection, 'EPSG:4326')
  measurePoints.value.push({
    mapCoord: evt.coordinate,
    lng: wgs84Coord[0],
    lat: wgs84Coord[1],
  })
  updateMeasureLayer()
}

// 重绘测量图层并计算长度/面积
function updateMeasureLayer() {
  removeMeasureLayer()
  const pts = measurePoints.value
  if (pts.length === 0) {
    measureResult.value = { distance: 0, area: 0 }
    return
  }

  const projection = map.getView().getProjection()
  const features = []

  // 顶点标记
  for (const pt of pts) {
    const marker = new Feature({ geometry: new Point(pt.mapCoord) })
    marker.setStyle(new Style({
      image: new Circle({ radius: 5, fill: new Fill({ color: '#1e90ff' }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
    }))
    features.push(marker)
  }

  // 折线 + 长度
  if (pts.length >= 2) {
    const line = new LineString(pts.map((p) => p.mapCoord))
    const lineFeature = new Feature({ geometry: line })
    lineFeature.setStyle(new Style({ stroke: new Stroke({ color: '#1e90ff', width: 2 }) }))
    features.push(lineFeature)
    measureResult.value.distance = getLength(line, { projection })
  } else {
    measureResult.value.distance = 0
  }

  // 多边形 + 面积
  if (measureMode.value === 'area' && pts.length >= 3) {
    const poly = new Polygon([pts.map((p) => p.mapCoord)])
    const polyFeature = new Feature({ geometry: poly })
    polyFeature.setStyle(new Style({
      stroke: new Stroke({ color: '#1e90ff', width: 2 }),
      fill: new Fill({ color: 'rgba(30,144,255,0.15)' }),
    }))
    features.push(polyFeature)
    measureResult.value.area = getArea(poly, { projection })
  } else {
    measureResult.value.area = 0
  }

  measureLayer = new VectorLayer({ source: new VectorSource({ features }), zIndex: 1001 })
  map.addLayer(measureLayer)
}

function removeMeasureLayer() {
  if (measureLayer) {
    map.removeLayer(measureLayer)
    measureLayer = null
  }
}

// 清空并关闭测量
function clearMeasure() {
  removeMeasureLayer()
  measurePoints.value = []
  measureMode.value = null
  measureActive.value = false
  measureResult.value = { distance: 0, area: 0 }
}

// 格式化显示：长度→km/m；面积→km²/公顷/m²
function formatMeasure() {
  if (measureMode.value === 'distance') {
    const d = measureResult.value.distance
    return d >= 1000 ? (d / 1000).toFixed(2) + ' km' : d.toFixed(1) + ' m'
  }
  const a = measureResult.value.area
  if (a >= 1e6) return (a / 1e6).toFixed(2) + ' km²'
  if (a >= 1e4) return (a / 1e4).toFixed(2) + ' 公顷'
  return a.toFixed(1) + ' m²'
}

// ===== 多边形叠加分析（相交裁剪 / 合并，PostGIS 实现，等价于 GeoServer WPS） =====
const overlayMode = ref(null)      // null | 'intersect' | 'union'
const overlayDrawing = ref(false)
const overlayLoading = ref(false)
const overlayResult = ref(null)
const overlayPoints = ref([])
let overlayDrawLayer = null
let overlayResultLayer = null

function startOverlayDraw(mode) {
  clearOverlay()
  overlayMode.value = mode
  overlayDrawing.value = true
  overlayPoints.value = []
  menuOpen.value = false
  showToast('点击地图添加顶点，至少 3 个点后点"完成绘制"', 'info')
}

function onOverlayMapClick(evt) {
  if (!overlayDrawing.value) return
  evt.stopPropagation()
  const projection = map.getView().getProjection()
  const wgs84Coord = transform(evt.coordinate, projection, 'EPSG:4326')
  overlayPoints.value.push({
    mapCoord: evt.coordinate,
    lng: wgs84Coord[0],
    lat: wgs84Coord[1],
  })
  updateOverlayDrawLayer()
}

function updateOverlayDrawLayer() {
  removeOverlayDrawLayer()
  const pts = overlayPoints.value
  if (pts.length === 0) return
  const features = []
  for (const pt of pts) {
    const marker = new Feature({ geometry: new Point(pt.mapCoord) })
    marker.setStyle(new Style({
      image: new Circle({ radius: 5, fill: new Fill({ color: '#8e44ad' }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
    }))
    features.push(marker)
  }
  if (pts.length >= 2) {
    const line = new Feature({ geometry: new LineString(pts.map((p) => p.mapCoord)) })
    line.setStyle(new Style({ stroke: new Stroke({ color: '#8e44ad', width: 2, lineDash: [5, 5] }) }))
    features.push(line)
  }
  if (pts.length >= 3) {
    const poly = new Feature({ geometry: new Polygon([pts.map((p) => p.mapCoord)]) })
    poly.setStyle(new Style({
      stroke: new Stroke({ color: '#8e44ad', width: 2 }),
      fill: new Fill({ color: 'rgba(142,68,173,0.12)' }),
    }))
    features.push(poly)
  }
  overlayDrawLayer = new VectorLayer({ source: new VectorSource({ features }), zIndex: 1002 })
  map.addLayer(overlayDrawLayer)
}

function removeOverlayDrawLayer() {
  if (overlayDrawLayer) {
    map.removeLayer(overlayDrawLayer)
    overlayDrawLayer = null
  }
}

function buildPolygonWKT() {
  const ring = overlayPoints.value.map((p) => `${p.lng} ${p.lat}`).join(', ')
  const first = overlayPoints.value[0]
  return `POLYGON((${ring}, ${first.lng} ${first.lat}))`
}

async function finishOverlayDraw() {
  if (overlayPoints.value.length < 3) {
    showToast('至少需要 3 个顶点', 'info')
    return
  }
  overlayLoading.value = true
  const wkt = buildPolygonWKT()
  try {
    const res = await surveyApi.overlayAnalysis(wkt, overlayMode.value)
    if (res.code === 200 && res.data) {
      overlayResult.value = res.data
      drawOverlayResult(res.data)
      showToast('叠加分析完成', 'success')
    } else {
      showToast(res.message || '分析失败', 'error')
    }
  } catch (e) {
    showToast('分析失败: ' + (e.message || ''), 'error')
  } finally {
    overlayLoading.value = false
    overlayDrawing.value = false
    removeOverlayDrawLayer()
  }
}

function drawOverlayResult(data) {
  removeOverlayResultLayer()
  const geoms = []
  if (data.features && data.features.length) {
    for (const f of data.features) {
      if (f.geometry) geoms.push(f.geometry)
    }
  } else if (data.geometry) {
    geoms.push(data.geometry)
  }
  if (!geoms.length) {
    showToast('该范围内没有相交的土壤图斑', 'info')
    return
  }
  const features = geoms.map((g) => {
    const geojson = typeof g === 'string' ? JSON.parse(g) : g
    // ST_AsGeoJSON 返回的是裸几何，必须用 readGeometry 解析后再包成 Feature
    const geom = new GeoJSON().readGeometry(geojson, {
      dataProjection: 'EPSG:4326',
      featureProjection: 'EPSG:3857',
    })
    const f = new Feature({ geometry: geom })
    f.setStyle(new Style({
      stroke: new Stroke({ color: '#8e44ad', width: 3 }),
      fill: new Fill({ color: 'rgba(142,68,173,0.45)' }),
    }))
    return f
  })
  overlayResultLayer = new VectorLayer({ source: new VectorSource({ features }), zIndex: 1003 })
  map.addLayer(overlayResultLayer)
  const extent = overlayResultLayer.getSource().getExtent()
  map.getView().fit(extent, { padding: [60, 60, 60, 60], duration: 500 })
}

function removeOverlayResultLayer() {
  if (overlayResultLayer) {
    map.removeLayer(overlayResultLayer)
    overlayResultLayer = null
  }
}

function clearOverlay() {
  removeOverlayDrawLayer()
  removeOverlayResultLayer()
  overlayPoints.value = []
  overlayDrawing.value = false
  overlayMode.value = null
  overlayResult.value = null
}

// ===== 土壤适宜性评价 =====
const suitabilityResult = ref(null)
const suitLoading = ref(false)
let suitabilityLayer = null

async function runSuitability() {
  suitLoading.value = true
  try {
    const res = await surveyApi.suitability()
    if (res.code === 200 && res.data) {
      suitabilityResult.value = res.data
      drawSuitabilityLayer(res.data.polygons || [])
      showToast('适宜性评价完成，图斑已按质量等级着色', 'success')
    } else {
      showToast(res.message || '评价失败', 'error')
    }
  } catch (e) {
    showToast('评价失败: ' + (e.message || ''), 'error')
  } finally {
    suitLoading.value = false
  }
}

function drawSuitabilityLayer(polygons) {
  removeSuitabilityLayer()
  if (!polygons.length) {
    showToast('没有可绘制的图斑', 'info')
    return
  }
  const features = polygons.map((p) => {
    const geojson = typeof p.geometry === 'string' ? JSON.parse(p.geometry) : p.geometry
    // ST_AsGeoJSON 返回裸几何（WGS84），与 GeoServer WMS 图层同为真实坐标，直接解析对齐
    const geom = new GeoJSON().readGeometry(geojson, {
      dataProjection: 'EPSG:4326',
      featureProjection: 'EPSG:3857'
    })
    const f = new Feature({ geometry: geom })
    f.setStyle(new Style({
      stroke: new Stroke({ color: p.color || '#888', width: 1.2 }),
      fill: new Fill({ color: (p.color || '#888') + '66' })
    }))
    f.set('suit', p)
    return f
  })
  suitabilityLayer = new VectorLayer({ source: new VectorSource({ features }), zIndex: 1004 })
  map.addLayer(suitabilityLayer)
  const extent = suitabilityLayer.getSource().getExtent()
  map.getView().fit(extent, { padding: [60, 60, 60, 60], duration: 600, maxZoom: 12 })
}

function removeSuitabilityLayer() {
  if (suitabilityLayer) {
    map.removeLayer(suitabilityLayer)
    suitabilityLayer = null
  }
}

function clearSuitability() {
  removeSuitabilityLayer()
  suitabilityResult.value = null
}

function formatArea(m2) {
  const a = Number(m2) || 0
  if (a >= 1e6) return (a / 1e6).toFixed(2) + ' km²'
  if (a >= 1e4) return (a / 1e4).toFixed(2) + ' 公顷'
  return a.toFixed(1) + ' m²'
}

// ===== 高级统计 =====
const advLoading = ref(false)
const nutrientLevelData = ref([])
const soilTextureData = ref([])
const phTrendData = ref([])
const acidRiskData = ref([])

async function loadNutrientLevel() {
  advLoading.value = true
  nutrientLevelData.value = []
  try {
    const res = await fetch('/api/soil/survey/stat/nutrient-level?field=有机质')
    const json = await res.json()
    if (json.code === 200) nutrientLevelData.value = json.data || []
    else showToast(json.message || '查询失败', 'error')
  } catch { showToast('网络异常', 'error') }
  finally { advLoading.value = false }
}

async function loadSoilTexture() {
  advLoading.value = true
  soilTextureData.value = []
  try {
    const res = await fetch('/api/soil/survey/stat/texture')
    const json = await res.json()
    if (json.code === 200) soilTextureData.value = json.data || []
    else showToast(json.message || '查询失败', 'error')
  } catch { showToast('网络异常', 'error') }
  finally { advLoading.value = false }
}

async function loadPhTrend() {
  advLoading.value = true
  phTrendData.value = []
  try {
    const res = await fetch('/api/soil/survey/stat/ph-trend')
    const json = await res.json()
    if (json.code === 200) phTrendData.value = json.data || []
    else showToast(json.message || '查询失败', 'error')
  } catch { showToast('网络异常', 'error') }
  finally { advLoading.value = false }
}

async function loadAcidRisk() {
  advLoading.value = true
  acidRiskData.value = []
  try {
    const res = await fetch('/api/soil/survey/stat/acid-risk')
    const json = await res.json()
    if (json.code === 200) acidRiskData.value = json.data || []
    else showToast(json.message || '查询失败', 'error')
  } catch { showToast('网络异常', 'error') }
  finally { advLoading.value = false }
}

// ===== 地图点击属性弹窗 =====
const featurePopup = reactive({
  visible: false,
  x: 0,
  y: 0,
  attrs: {},
  groups: [],
  plotId: null,
  plotName: '', // 地块名称
})

// 高亮图层
let highlightLayer = null

/** 创建高亮图层 */
function createHighlightLayer() {
  if (highlightLayer) return
  
  const source = new VectorSource()
  highlightLayer = new VectorLayer({
    source: source,
    style: new Style({
      stroke: new Stroke({
        color: '#ff6b6b',
        width: 3,
      }),
      fill: new Fill({
        color: 'rgba(255, 107, 107, 0.3)',
      }),
    }),
    zIndex: 10,
  })
  map.addLayer(highlightLayer)
}

/** 在地图上高亮显示地块 */
function highlightPlotOnMap(geometry) {
  if (!geometry || !highlightLayer) return
  
  try {
    const source = highlightLayer.getSource()
    source.clear()
    
    // 解析 GeoJSON 几何体
    const format = new GeoJSON()
    const feature = format.readFeature({
      type: 'Feature',
      geometry: geometry,
    }, {
      dataProjection: 'EPSG:4326',
      featureProjection: map.getView().getProjection(),
    })
    
    source.addFeature(feature)
  } catch (e) {
    console.error('高亮地块失败:', e)
  }
}

/** 清除高亮 */
function clearHighlight() {
  if (highlightLayer) {
    highlightLayer.getSource().clear()
  }
}

function closeFeaturePopup() {
  featurePopup.visible = false
  featurePopup.attrs = {}
  featurePopup.groups = []
  featurePopup.plotId = null
  featurePopup.plotName = ''
  clearHighlight() // 关闭弹窗时清除高亮
}

function showFeaturePopup(pixel, attrs, soilData) {
  featurePopup.attrs = attrs
  featurePopup.groups = groupAndSortAttrs(attrs)
  featurePopup.plotId = soilData.gid
  // 设置地块名称（优先使用行政区+土类）
  featurePopup.plotName = `${soilData.provinceName || ''}${soilData.cityName || ''}${soilData.countyName || ''} - ${soilData.provinceSoilGroup || '未知土类'}`
  featurePopup.visible = true
  fdCollapse()
  
  // 高亮显示地块
  if (soilData.geometry) {
    highlightPlotOnMap(soilData.geometry)
  }
}

function onMapClick(evt) {
  const pixel = evt.pixel
  const coord = evt.coordinate
  const view = map.getView()
  const projection = view.getProjection()

  // 将地图坐标转换为 WGS84 经纬度
  const wgs84Coord = transform(coord, projection, 'EPSG:4326')
  const lng = wgs84Coord[0]
  const lat = wgs84Coord[1]

  console.log('[MapClick] 原始坐标:', coord, 'WGS84:', lng, lat)
  // 记录坐标，供 Agent 对话时使用
  lastClickedCoord.lng = lng
  lastClickedCoord.lat = lat

  // 从数据库查询该坐标的土壤数据
  fetch(`/api/soil/survey/by-coord?lng=${lng}&lat=${lat}`)
    .then(r => r.json())
    .then(res => {
      console.log('[MapClick] soil data:', res)
      if (res.code === 200 && res.data && res.data.length > 0) {
        // 取第一条记录展示
        const soilData = res.data[0]
        const attrs = {}
        // 只显示关键土壤属性
        const showFields = ['provinceSoilGroup', 'provinceSoilSubgroup', 'textureIntl',
          'ph2016', 'organicMatter', 'totalNitrogen', 'alkaliNitrogen',
          'availablePhosphorus', 'availablePotassium', 'slowPotassium', 'cec',
          'topsoilThickness', 'bulkDensity', 'silt', 'clay', 'gravel',
          'elevation', 'slope', 'landform', 'climateZone', 'annualTemp',
          'irrigation', 'croppingSystem', 'fArea']
        for (const [k, v] of Object.entries(soilData)) {
          if (showFields.includes(k) && v !== null && v !== undefined && v !== '') {
            const label = formatFieldLabel(k)
            attrs[label] = v
          }
        }
        // 加上坐标信息
        attrs['经度'] = lng.toFixed(6)
        attrs['纬度'] = lat.toFixed(6)
        
        // 创建高亮图层（首次点击时）
        createHighlightLayer()
        
        // 显示弹窗（传入完整soilData）
        showFeaturePopup(pixel, attrs, soilData)
      } else {
        console.log('[MapClick] 该坐标无土壤数据')
        showToast('该位置无土壤数据', 'info')
      }
    })
    .catch(err => {
      console.error('[MapClick] error:', err)
      showToast('查询失败', 'error')
    })
}

function projectionCode(view) {
  try { return view.getProjection().getCode() }
  catch { return 'EPSG:3857' }
}

/** 字段名 → 中文显示标签（完整版） */
function formatFieldLabel(field) {
  const labelMap = {
    // 行政区划
    gid: '编号', provinceName: '省份', cityName: '城市', countyName: '区县',
    townName: '乡镇', xiang: '乡代码',
    // 土壤分类
    landTypeName: '地类', provinceSoilCode: '省土壤代码', provinceSoilName: '省土壤名称',
    provinceSoilGroup: '土类', provinceSoilSubgroup: '亚类', provinceSoilGenus: '土属',
    provinceSoilSpecies: '土种', countySoilCode: '县土壤代码', textureIntl: '质地(国际制)',
    // pH 酸化
    ph1982: 'pH值(1982)', ph2008: 'pH值(2008)', ph2016: 'pH值(2016)',
    pa1982: '交换性铝(1982)', pa2008: '交换性铝(2008)', pa2016: '交换性铝(2016)',
    phChange8216: 'pH变化(82-16)', paChange8216: '铝变化(82-16)',
    phChange8208: 'pH变化(82-08)', phChange0816: 'pH变化(08-16)',
    acidZone: '酸化分区', paZone8208: '铝分区(82-08)', paZone0816: '铝分区(08-16)',
    rainfallPh: '降雨pH', precipitationPh: '降水pH',
    // 养分指标
    organicMatter: '有机质(g/kg)', totalNitrogen: '全氮(g/kg)',
    alkaliNitrogen: '碱解氮(mg/kg)', availablePhosphorus: '有效磷(mg/kg)',
    availablePotassium: '速效钾(mg/kg)', slowPotassium: '缓效钾(mg/kg)',
    cec: 'CEC(cmol/kg)', exchangeableCalcium: '交换性钙(cmol/kg)',
    exchangeableMagnesium: '交换性镁(cmol/kg)',
    nitrogenFertilizer: '氮肥施用量(kg/亩)', phosphorusFertilizer: '磷肥施用量(kg/亩)',
    // 物理性质
    topsoilThickness: '耕层厚度(cm)', topsoilThickness1: '耕层厚度1(cm)',
    topsoilThickness2: '耕层厚度2(cm)', obstacleLayerThickness: '障碍层厚度(cm)',
    bulkDensity: '容重(g/cm³)', soilBulkDensity: '土壤容重(g/cm³)',
    density: '密度', silt: '粉粒含量(%)', clay: '粘粒含量(%)',
    gravel: '砂砾含量(%)', topsoilSalt: '耕层含盐量(g/kg)',
    // 地形地貌
    slope: '坡度(°)', aspect: '坡向', elevation: '海拔(m)',
    elevationZone: '海拔分区', elevationAbnormal: '海拔异常', landform: '地貌',
    slope2016: '坡度(2016)', aspect2016: '坡向(2016)', gt10Degree: '>10°占比(%)',
    // 气候
    annualTemp: '年均温(℃)', annualPrecipitation: '年降水量(mm)',
    extremeLowTemp: '极端低温(℃)', climateZone: '气候带',
    // 生产条件
    irrigation: '灌溉条件', drainage: '排涝能力', croppingSystem: '熟制',
    roadSpacing: '道路间距', roadZone: '道路分区',
    // 施肥改良
    limeAmount: '石灰用量(kg/亩)', lime: '石灰类型',
    limeZone: '石灰分区', limeZone1: '石灰分区1', limeZone12: '石灰分区12',
    lime23: '石灰23',
    // 面积
    fArea: '图斑面积(km²)', adjustedArea2016: '平差面积(km²)', unitArea: '单位面积',
    // 其他
    bsm: '标识码', bsm1113: '标识码1113', hb: 'HB值', xm: 'XM值',
  }
  return labelMap[field] || field
}

/** 字段分组定义 */
const FIELD_GROUPS = [
  { key: 'admin', label: '📍 行政区划', fields: ['provinceName','cityName','countyName','townName'] },
  { key: 'soil_class', label: '🌱 土壤分类', fields: ['provinceSoilGroup','provinceSoilSubgroup','landTypeName','textureIntl','provinceSoilGenus','provinceSoilSpecies'] },
  { key: 'ph', label: '⚗️ pH酸化', fields: ['ph2016','ph2008','ph1982','phChange0816','acidZone','pa2016','rainfallPh','precipitationPh'] },
  { key: 'nutrient', label: '🧪 养分指标', fields: ['organicMatter','totalNitrogen','availablePhosphorus','availablePotassium','alkaliNitrogen','cec','exchangeableCalcium','exchangeableMagnesium'] },
  { key: 'physical', label: '🔬 物理性质', fields: ['topsoilThickness','bulkDensity','silt','clay','gravel','obstacleLayerThickness'] },
  { key: 'terrain', label: '⛰️ 地形地貌', fields: ['elevation','slope','aspect','landform','climateZone','annualTemp'] },
  { key: 'production', label: '🌾 生产条件', fields: ['irrigation','croppingSystem','roadSpacing','drainage','limeAmount','fArea'] },
]

/** 将属性分组排序 */
function groupAndSortAttrs(attrs) {
  const result = []
  for (const g of FIELD_GROUPS) {
    const items = {}
    for (const f of g.fields) {
      if (attrs[f] !== undefined && attrs[f] !== null && attrs[f] !== '') {
        items[f] = attrs[f]
      }
    }
    if (Object.keys(items).length > 0) {
      result.push({ group: g.label, items })
    }
  }
  // 未归类的字段放最后
  const groupedKeys = new Set(FIELD_GROUPS.flatMap(g => g.fields))
  const others = {}
  for (const [k, v] of Object.entries(attrs)) {
    if (!groupedKeys.has(k)) others[k] = v
  }
  if (Object.keys(others).length > 0) result.push({ group: '📋 其他信息', items: others })
  return result
}

// ===== GeoServer WMS 配置 =====
const GEOSERVER_URL = 'http://localhost:8080/geoserver'
const WORKSPACE = 'soil_data'
const FJ_CENTER = [118.19, 26.07]
const FJ_ZOOM = 8

// 专题图配置
const themes = ref([])
const legends = ref({})
const layerGroups = ref({})

async function loadLayerGroups() {
  // 默认值：保证即使后端未启动或表未建，也有数据可用（不阻塞地图渲染）
  const fallback = [
    { key: 'soil_type', label: '土壤分类图', color: '#8B4513', layerName: 'fujian_soli_classify', workspace: 'soil_data', legend: [] },
    { key: 'rain',      label: '年降雨图',   color: '#1E90FF', layerName: 'fujian_soli_rain',      workspace: 'soil_data', legend: [] },
    { key: 'slope',     label: '坡度图',     color: '#FF8C00', layerName: 'fujian_soli_soil',      workspace: 'soil_data', legend: [] },
    { key: 'organic',   label: '有机质含量', color: '#228B22', layerName: 'fujian_soli_youzhiji',  workspace: 'soil_data', legend: [] },
    { key: 'acid',      label: '酸性分布',   color: '#DC143C', layerName: 'xianqu_youji_acid',     workspace: 'soil_data', legend: [] },
  ]
  themes.value = fallback.map((g) => ({ key: g.key, label: g.label, color: g.color }))
  layerGroups.value = fallback.reduce((acc, g) => {
    acc[g.key] = g.layerName
    return acc
  }, { _workspace: 'soil_data' })

  try {
    const res = await layerGroupApi.listActive()
    const list = res.data || []
    if (list.length === 0) return  // 后端没数据，保留默认
    themes.value = list.map((g) => ({
      key: g.code,
      label: g.name,
      color: g.color || '#2d8a45',
    }))
    layerGroups.value = list.reduce((acc, g) => {
      acc[g.code] = g.layerName
      acc._workspace = acc._workspace || g.workspace
      return acc
    }, {})
    legends.value = list.reduce((acc, g) => {
      acc[g.code] = g.legend || []
      return acc
    }, {})
  } catch (e) {
    console.warn('加载图层组失败，使用默认配置:', e?.message)
  }
}

// ===== 地图 =====
const mapRef = ref(null)
let map = null
let wmsThemeLayer = null
let countyLayer = null
const showLayers = ref(false) // 保留字段兼容旧引用
const currentTheme = ref('soil_type')
const currentLegend = computed(() => legends.value[currentTheme.value] || [])

function createWMS(layerName) {
  const workspace = layerGroups.value._workspace || WORKSPACE
  return new TileLayer({
    source: new TileWMS({
      url: `${GEOSERVER_URL}/wms`,
      params: {
        LAYERS: `${workspace}:${layerName}`,
        FORMAT: 'image/png',
        TRANSPARENT: true,
        VERSION: '1.1.1',
      },
      serverType: 'geoserver',
      transition: 0,
    }),
  })
}

function gaodeTileUrl(tileCoord) {
  const z = tileCoord[0]
  const x = tileCoord[1]
  const y = tileCoord[2]
  const sub = (Math.abs(x + y) % 4) + 1
  return `https://webrd0${sub}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x=${x}&y=${y}&z=${z}`
}

function initMap() {
  const gaode = new TileLayer({
    source: new XYZ({ tileUrlFunction: gaodeTileUrl }),
  })

  const center = fromLonLat(FJ_CENTER)

  map = new Map({
    target: 'map',
    layers: [gaode],
    view: new View({
      center: center,
      zoom: FJ_ZOOM, minZoom: 5, maxZoom: 18,
    }),
    controls: defaultControls({ zoom: true, attribution: false }).extend([
      new ScaleLine({
        units: 'metric',
        bar: true,
        minWidth: 60,
      }),
    ]),
  })

  // 注册地图点击事件（统一处理）
  map.on('singleclick', onMapSingleClick)

  loadThemeLayers('soil_type')
}

function loadThemeLayers(theme) {
  if (wmsThemeLayer) { map.removeLayer(wmsThemeLayer); wmsThemeLayer = null }
  if (countyLayer) { map.removeLayer(countyLayer); countyLayer = null }

  const groupName = layerGroups.value[theme]
  if (!groupName) return

  wmsThemeLayer = createWMS(groupName)
  wmsThemeLayer.setZIndex(2)
  map.addLayer(wmsThemeLayer)

  try {
    countyLayer = createWMS('xianqu')
    countyLayer.setOpacity(0.5)
    countyLayer.setZIndex(3)
    map.addLayer(countyLayer)
  } catch { /* 县区边界可无 */ }
}

function switchTheme(theme) {
  if (!map) return
  currentTheme.value = theme
  loadThemeLayers(theme)
}

// ===== AI 对话 =====
const chatOpen = ref(false)
const chatInput = ref('')
const chatHistory = ref([])
const chatThinking = ref(false)
const agentCalling = ref('')   // 临时提示：当前正在调用的分析工具（用于截图演示）
const chatBodyRef = ref(null)
const userStore = useUserStore()
// 当前对话轮次 id：每轮独立，点击「结束本轮」后重置，用于后端长期记忆提交
const sessionId = ref('')
const committing = ref(false)
function newSession() {
  sessionId.value = 'sess-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8)
}
newSession()

// 结束本轮对话：把当前 session 沉淀到长期记忆，并开启新一轮
async function endConversation() {
  if (chatThinking.value) {
    showToast('请等待当前回答完成后再结束', 'warning')
    return
  }
  if (!sessionId.value) return
  committing.value = true
  try {
    const res = await agentApi.commit(sessionId.value, userStore.id || 'anonymous')
    const n = res?.data?.committed ?? 0
    chatHistory.value = []        // 清空当前面板，开启新一轮
    newSession()
    showToast(n > 0 ? `本轮对话已存档（${n} 条）` : '本轮对话已结束', 'success')
  } catch (e) {
    showToast('存档失败：' + (e.message || ''), 'error')
  } finally {
    committing.value = false
  }
}
// 聊天面板尺寸（桌面端可拖拽缩放，像素值）
const chatWidth = ref(520)
const chatHeight = ref(480)
const isChatResizing = ref(false)
const chatStyle = computed(() => ({
  '--chat-width': chatWidth.value + 'px',
  '--chat-height': chatHeight.value + 'px'
}))

function scrollChat() {
  nextTick(() => {
    const el = chatBodyRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

const chatSuggestions = [
  '茶树适宜性评价',
  '某坐标附近有哪些地块？',
  '土壤酸化情况如何？',
  '帮我做个缓冲区分析',
]

function renderMarkdown(text) {
  if (!text) return ''
  const html = marked.parse(text, { breaks: true, gfm: true })
  return DOMPurify.sanitize(html)
}

// Agent 触发的地图绘制动作注册表
const mapActions = {
  drawSuitability: () => runSuitability(),
  drawBufferByCoord: ({ lng, lat, distance }) => runBufferByCoord(lng, lat, distance),
  drawBufferByPlot: ({ plotId, distance }) => runBufferByPlot(plotId, distance),
  drawOverlay: ({ wkt, operation }) => runOverlay(wkt, operation),
}

// 从 AI 回复中提取 MAP_ACTION 标记
function extractMapActions(text) {
  const actions = []
  const regex = /\[MAP_ACTION\](.*?)\[\/MAP_ACTION\]/gs
  let match
  while ((match = regex.exec(text)) !== null) {
    try {
      actions.push(JSON.parse(match[1]))
    } catch (e) {
      console.error('解析 MAP_ACTION 失败:', match[1], e)
    }
  }
  const cleaned = text.replace(/\[MAP_ACTION\].*?\[\/MAP_ACTION\]/gs, '').trim()
  return { actions, cleaned }
}

// 执行地图绘制动作
function executeMapActions(actions) {
  for (const action of actions) {
    if (action.type !== 'call') continue
    const fn = mapActions[action.function]
    if (fn && typeof fn === 'function') {
      try {
        fn(action.args || {})
      } catch (e) {
        console.error('执行 MAP_ACTION 失败:', action, e)
      }
    } else {
      console.warn('未知 MAP_ACTION 函数:', action.function)
    }
  }
}

// Agent 触发：按坐标做缓冲区分析并绘制
async function runBufferByCoord(lng, lat, distance) {
  if (!lng || !lat || !distance) {
    showToast('缺少坐标或距离，无法绘制缓冲区', 'error')
    return
  }
  try {
    const bufferRes = await surveyApi.createBufferByCoord(lng, lat, distance)
    if (bufferRes.code === 200 && bufferRes.data) {
      if (analysisLayer) map.removeLayer(analysisLayer)
      const geojson = JSON.parse(bufferRes.data.geometry)
      addAnalysisResultToMap(geojson)
      const plotsRes = await surveyApi.findPlotsInBuffer(lng, lat, distance)
      if (plotsRes.code === 200 && plotsRes.data) {
        bufferResultData.value = plotsRes.data
        bufferResultVisible.value = true
      }
      showToast('缓冲区分析完成，已在地图高亮', 'success')
    }
  } catch (e) {
    console.error('缓冲区绘制失败:', e)
    showToast('缓冲区绘制失败: ' + (e.message || ''), 'error')
  }
}

// Agent 触发：按地块ID做缓冲区分析并绘制
async function runBufferByPlot(plotId, distance) {
  if (!plotId || !distance) {
    showToast('缺少地块ID或距离，无法绘制缓冲区', 'error')
    return
  }
  try {
    const res = await surveyApi.createBuffer(plotId, distance)
    if (res.code === 200 && res.data) {
      if (bufferLayer) map.removeLayer(bufferLayer)
      const geojson = JSON.parse(res.data.geometry)
      addBufferLayerToMap(geojson)
      showToast('地块缓冲区分析完成，已在地图高亮', 'success')
    }
  } catch (e) {
    console.error('地块缓冲区绘制失败:', e)
    showToast('地块缓冲区绘制失败: ' + (e.message || ''), 'error')
  }
}

// Agent 触发：叠加分析并绘制
async function runOverlay(wkt, operation) {
  if (!wkt || !operation) {
    showToast('缺少 WKT 或操作类型，无法绘制叠加结果', 'error')
    return
  }
  try {
    const res = await surveyApi.overlayAnalysis(wkt, operation)
    if (res.code === 200 && res.data) {
      overlayResult.value = res.data
      drawOverlayResult(res.data)
      showToast('叠加分析完成，已在地图高亮', 'success')
    }
  } catch (e) {
    console.error('叠加绘制失败:', e)
    showToast('叠加绘制失败: ' + (e.message || ''), 'error')
  }
}

// 根据提问关键词识别正在调用的分析工具（仅用于界面临时提示/截图）
function detectTool(query) {
  if (/适宜/.test(query)) return 'suitability_analysis（适宜性评价）'
  if (/缓冲/.test(query)) return 'buffer_analysis（缓冲区分析）'
  if (/叠加/.test(query)) return 'overlay_analysis（叠加分析）'
  if (/分析|评价/.test(query)) return 'GIS 空间分析接口'
  return ''
}

// 拖拽缩放 AI 聊天面板（仅桌面端生效）
function startChatResize(e) {
  if (window.innerWidth <= 768) return
  isChatResizing.value = true
  const startX = e.clientX
  const startY = e.clientY
  const startW = chatWidth.value
  const startH = chatHeight.value

  function onMove(ev) {
    const dx = startX - ev.clientX
    const dy = startY - ev.clientY
    chatWidth.value = Math.min(900, Math.max(320, startW + dx))
    chatHeight.value = Math.min(800, Math.max(240, startH + dy))
  }
  function onUp() {
    isChatResizing.value = false
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', onUp)
  }
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
  e.preventDefault()
}

async function sendChat(preset) {
  const q = (typeof preset === 'string' ? preset : chatInput.value).trim()
  if (!q || chatThinking.value) return

  // 构造带地图上下文的 query，让 Agent 精确知道操作对象
  let ctx = q
  if (featurePopup.plotId && featurePopup.plotName) {
    ctx = `${q} [地块ID:${featurePopup.plotId}, 名称:${featurePopup.plotName}]`
  } else if (selectedAnalysisPoint) {
    ctx = `${q} [坐标:${selectedAnalysisPoint.lng},${selectedAnalysisPoint.lat}]`
  } else if (lastClickedCoord.lng != null) {
    ctx = `${q} [坐标:${lastClickedCoord.lng.toFixed(6)},${lastClickedCoord.lat.toFixed(6)}]`
  }

  chatHistory.value.push({ role: 'user', content: q })   // 对话框只展示原始文本
  chatHistory.value.push({ role: 'assistant', content: '' })
  if (typeof preset !== 'string') chatInput.value = ''
  chatThinking.value = true
  agentCalling.value = detectTool(q)
  scrollChat()

  try {
    const res = await agentApi.chatStream(ctx, sessionId.value, userStore.id || 'anonymous')   // Agent 拿到的是带上下文的完整消息
    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let idx = chatHistory.value.length - 1

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const json = JSON.parse(line.slice(6))
            if (json.data?.content) {
              chatHistory.value[idx].content += json.data.content
            }
          } catch { /* skip parse errors */ }
        }
      }
      scrollChat()
    }

    const fullText = chatHistory.value[idx].content
    const { actions, cleaned } = extractMapActions(fullText)
    chatHistory.value[idx].content = cleaned
    executeMapActions(actions)
  } catch {
    chatHistory.value[chatHistory.value.length - 1].content = '抱歉，AI服务暂时不可用。'
  } finally {
    chatThinking.value = false
    agentCalling.value = ''
  }
}

// ===== 生命周期 =====
onMounted(async () => {
  await nextTick()
  // 先加载图层组，再初始化地图（依赖 layerGroups）
  await loadLayerGroups()
  try {
    initMap()
  } catch (e) {
    console.error('地图初始化失败:', e)
    showToast('地图加载失败，请刷新重试', 'error')
  }
  loadDashboard()
  loadAllFieldValues()
  window.addEventListener('resize', handleResize)
})

// 监听全局事件：MainLayout 添加图层组对话框保存成功后刷新列表
function onLayerGroupCreated() {
  loadLayerGroups()
}
window.addEventListener('layer-group-created', onLayerGroupCreated)
onUnmounted(() => {
  window.removeEventListener('layer-group-created', onLayerGroupCreated)
  window.removeEventListener('resize', handleResize)
  if (chartInstance) chartInstance.dispose()
})

watch([activeTab, querySource], ([tab, source]) => {
  if (tab === 'query' && source === 'trsh_part') {
    loadAllFieldValues()
  }
})
</script>

<style scoped>
.map-tab { width: 100%; height: 100%; position: relative; overflow: hidden; }

/* ===== 地图 ===== */
#map { width: 100%; height: 100%; position: relative; z-index: 1; }

/* 顶部栏 */
.top-bar {
  position: absolute; top: 0; left: 0; right: 0; z-index: 10;
  display: flex; align-items: center;
  padding: 8px 14px 8px 48px;
  background: linear-gradient(180deg, rgba(0,0,0,0.35) 0%, transparent 100%);
}
.top-title { color: #fff; font-size: 16px; font-weight: 600; text-shadow: 0 1px 3px rgba(0,0,0,0.5); }

/* 指北针 */
.compass {
  position: absolute;
  top: 10px;
  right: 14px;
  z-index: 11;
  width: 44px;
  height: 44px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 50%;
  box-shadow: 0 2px 8px rgba(0,0,0,0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: transform 0.3s;
}
.compass:hover {
  transform: scale(1.05);
}
.compass-arrow {
  position: relative;
  width: 20px;
  height: 20px;
}
.compass-arrow::before {
  content: '';
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 0;
  height: 0;
  border-left: 5px solid transparent;
  border-right: 5px solid transparent;
  border-bottom: 10px solid #e74c3c;
}
.compass-arrow::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 0;
  height: 0;
  border-left: 5px solid transparent;
  border-right: 5px solid transparent;
  border-top: 10px solid #bdc3c7;
}
.compass-n {
  position: absolute;
  top: -14px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 9px;
  font-weight: 700;
  color: #e74c3c;
}

/* 比例尺 */
:deep(.ol-scale-line) {
  position: absolute;
  bottom: 70px;
  left: 12px;
  z-index: 11;
  background: rgba(255, 255, 255, 0.85);
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 11px;
  color: #333;
}
:deep(.ol-scale-line-inner) {
  border-color: #333;
  border-width: 2px 2px 0 0;
}

/* 地图点击属性弹窗 - 安卓风格底部抽屉（可拖拽伸缩/折叠，默认收起） */
.feature-drawer {
  position: absolute;
  bottom: 0; left: 0; right: 0; top: auto;
  z-index: 35;
  max-height: none;
  background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  border-radius: 24px 24px 0 0;
  box-shadow: 0 -8px 32px rgba(0,0,0,0.15), 0 -4px 12px rgba(0,0,0,0.1);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  backdrop-filter: blur(10px);
  border-top: 1px solid rgba(255,255,255,0.8);
}

.drawer-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: linear-gradient(90deg, #e8f5e9 0%, transparent 100%);
  border-bottom: 2px solid #2d8a45;
  flex-shrink: 0;
}

.drawer-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 700;
  color: #2d8a45;
}

.title-icon {
  font-size: 20px;
}

.drawer-close {
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  font-size: 16px; color: #94a3b8;
  cursor: pointer; border-radius: 50%;
  transition: all 0.2s ease;
  background: rgba(241, 245, 249, 0.8);
}

.drawer-close:hover { 
  background: rgba(220, 38, 38, 0.1); 
  color: #dc2626;
  transform: rotate(90deg);
}

.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px 20px;
}

.drawer-group-title {
  font-size: 14px;
  font-weight: 700;
  color: #2d8a45;
  background: linear-gradient(90deg, rgba(45, 138, 69, 0.1) 0%, transparent 100%);
  padding: 12px 16px;
  margin-top: 20px;
  margin-bottom: 12px;
  border-left: 4px solid #2d8a45;
  border-radius: 0 10px 10px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.drawer-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 12px 16px;
  margin-bottom: 10px;
  border-radius: 12px;
  background: white;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  font-size: 14px; line-height: 1.6;
  transition: all 0.2s ease;
}

.drawer-row:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 16px rgba(0,0,0,0.08);
  background: #fefefe;
}

.drawer-row:last-child { margin-bottom: 0; }

.drawer-label {
  color: #64748b;
  flex-shrink: 0;
  margin-right: 16px;
  white-space: nowrap;
  font-weight: 500;
}

.drawer-value {
  color: #1e293b;
  font-weight: 600;
  text-align: right;
  word-break: break-all;
  font-size: 14.5px;
}

.popup-empty {
  text-align: center;
  color: #94a3b8;
  font-size: 14px;
  padding: 32px 0;
}

/* 抽屉动画 */
.drawer-enter-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.drawer-leave-active {
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.drawer-enter-from {
  transform: translateY(100%);
  opacity: 0;
}

.drawer-leave-to {
  transform: translateY(100%);
  opacity: 0;
}

/* 右下角工具栏（展开后整体出现） */
.fab-menu {
  position: absolute;
  bottom: 32px;  /* 位于 tabbar 上方，避开中间 + 按钮突起 */
  right: 14px;
  z-index: 25;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
}

/* 收起态：单图标入口 */
.fab-entry {
  position: absolute;
  bottom: 32px;
  right: 14px;
  z-index: 25;
  width: 48px;
  height: 48px;
  border: none;
  border-radius: 50%;
  background: linear-gradient(135deg, #4caf50, #2e7d32);
  color: #fff;
  font-size: 22px;
  cursor: pointer;
  box-shadow: 0 4px 14px rgba(0,0,0,0.25);
  display: flex;
  align-items: center;
  justify-content: center;
}
.fab-entry:hover { transform: scale(1.05); }

/* 工具栏展开/收起动画 */
.fab-enter-active, .fab-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.fab-enter-from, .fab-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

/* 二级面板从工具栏上方弹出 */
.fab-panel { order: -1; }

/* 二级内容面板（在上方弹出） */
.fab-panel {
  background: rgba(255,255,255,0.98);
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.2);
  padding: 8px;
  min-width: 220px;
  max-width: 280px;
  max-height: 60vh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.fab-panel-header {
  font-size: 12px;
  font-weight: 600;
  color: #888;
  padding: 6px 10px 4px;
}
.fab-panel-sub {
  font-size: 12px;
  font-weight: 600;
  color: #888;
  padding: 6px 10px 2px;
}
.fab-divider {
  height: 1px;
  background: #f0f0f0;
  margin: 4px 0;
}
.fab-panel button {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 10px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #333;
  font-size: 13px;
  cursor: pointer;
  white-space: nowrap;
  width: 100%;
  text-align: left;
}
.fab-panel button:hover { background: #f5f5f5; }
.fab-panel button.active {
  background: #e8f5e9;
  color: #2d8a45;
  font-weight: 600;
}
.fab-check {
  margin-left: auto;
  color: #2d8a45;
  font-weight: 700;
}
.fab-add {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 9px 10px;
  border: 1px dashed #2d8a45;
  border-radius: 8px;
  background: transparent;
  color: #2d8a45;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  width: 100%;
  justify-content: center;
  margin-top: 4px;
}
.fab-add:hover { background: #e8f5e9; }
.fab-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}
.fab-legend {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 4px 10px 8px;
}
.fab-legend .legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #555;
  margin-bottom: 0;
}
.fab-legend .legend-color {
  width: 14px;
  height: 10px;
  border-radius: 2px;
  flex-shrink: 0;
}

/* 一级工具按钮：3 分类 + 1 关闭 */
.fab-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  background: rgba(255,255,255,0.98);
  border-radius: 28px;
  box-shadow: 0 4px 14px rgba(0,0,0,0.18);
}
.fab-bar button {
  width: 40px;
  height: 40px;
  border: none;
  border-radius: 50%;
  background: #f5f5f5;
  color: #555;
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s, color 0.15s, transform 0.1s;
}
.fab-bar button:hover { background: #e8f5e9; color: #2d8a45; }
.fab-bar button.active {
  background: linear-gradient(135deg, #4caf50, #2e7d32);
  color: #fff;
  box-shadow: 0 2px 8px rgba(76,175,80,0.4);
}
.fab-bar .fab-close {
  background: #f5f5f5;
  font-size: 20px;
}
.fab-bar .fab-close.active {
  background: linear-gradient(135deg, #e74c3c, #c0392b);
  color: #fff;
}

/* 第一个图标：工具栏开关（开/合） */
.fab-bar .fab-toggle {
  font-size: 20px;
}
.fab-bar .fab-toggle.active {
  background: linear-gradient(135deg, #4caf50, #2e7d32);
  color: #fff;
  box-shadow: 0 2px 8px rgba(76,175,80,0.4);
}

/* 底部面板 - 安卓风格底部抽屉（可拖拽伸缩/折叠，默认收起） */
.bottom-panel {
  position: absolute;
  bottom: 0; left: 0; right: 0; top: auto;
  z-index: 35;
  background: #fff;
  border-radius: 16px 16px 0 0;
  box-shadow: 0 -4px 20px rgba(0,0,0,0.1);
  overflow: hidden;
  max-height: none;
  display: flex;
  flex-direction: column;
}
.bottom-panel .panel-body {
  flex: 1 1 auto;
  min-height: 0;
  max-height: none;
  overflow-y: auto;
  padding: 0 16px 16px;
  -webkit-overflow-scrolling: touch;
  box-sizing: border-box;
}
.panel-handle {
  display: flex; justify-content: center; padding: 8px; cursor: ns-resize; flex-shrink: 0;
  touch-action: none;
}
.handle-bar { width: 40px; height: 4px; background: #d0d0d0; border-radius: 2px; }
.panel-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 18px 8px; font-size: 16px; font-weight: 700; flex-shrink: 0;
}
.panel-close { background: none; border: none; font-size: 18px; color: #999; cursor: pointer; padding: 4px; }

/* 仪表盘 */
.dash-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.dash-item {
  background: linear-gradient(135deg, #e8f5e9, #c8e6c9);
  border-radius: 10px; padding: 12px 8px; text-align: center;
}
.dash-item.sm { padding: 8px; }
.di-val { font-size: 20px; font-weight: 700; color: #2e7d32; }
.dash-item.sm .di-val { font-size: 15px; }
.di-label { font-size: 11px; color: #888; margin-top: 3px; }

.section-title {
  font-size: 13px;
  font-weight: 600;
  margin: 16px 0 10px;
  color: #2d8a45;
  display: flex;
  align-items: center;
  gap: 6px;
}
.section-title::before {
  content: '';
  width: 3px;
  height: 12px;
  background: linear-gradient(180deg, #4caf50, #2e7d32);
  border-radius: 2px;
}

/* 统计图表 */
.chart-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.chart-tab-btn {
  padding: 6px 14px;
  border: 1px solid #d0d0d0;
  border-radius: 16px;
  background: #fff;
  color: #555;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}
.chart-tab-btn:hover {
  border-color: #2d8a45;
  color: #2d8a45;
}
.chart-tab-btn.active {
  background: #2d8a45;
  border-color: #2d8a45;
  color: #fff;
}
.chart-container {
  width: 100%;
  height: 280px;
  background: #fafafa;
  border-radius: 8px;
  margin-top: 8px;
}

/* 查询 */
.form-item { margin-bottom: 10px; }
.form-item input, .form-item select {
  width: 100%;
  height: 38px;
  padding: 0 12px;
  border: 1.5px solid #e8f0e8;
  border-radius: 10px;
  font-size: 14px;
  background: #f7faf6;
  box-sizing: border-box;
  color: #2c3e2d;
  transition: all 0.2s;
  -webkit-appearance: none;
  appearance: none;
}
.form-item input::placeholder { color: #a8b5a8; }
.form-item input:hover, .form-item select:hover {
  border-color: #b5d6b5;
  background: #fff;
}
.form-item input:focus, .form-item select:focus {
  outline: none;
  border-color: #4caf50;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(76, 175, 80, 0.12);
}
/* select 自定义箭头 */
.form-item select {
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 12'><path fill='%232d8a45' d='M2 4l4 4 4-4z'/></svg>");
  background-repeat: no-repeat;
  background-position: right 10px center;
  background-size: 12px;
  padding-right: 30px;
}

.form-row { display: flex; gap: 8px; margin-bottom: 10px; }
.form-row input {
  flex: 1;
  height: 38px;
  padding: 0 12px;
  border: 1.5px solid #e8f0e8;
  border-radius: 10px;
  font-size: 14px;
  background: #f7faf6;
  box-sizing: border-box;
  color: #2c3e2d;
  transition: all 0.2s;
}
.form-row input::placeholder { color: #a8b5a8; }
.form-row input:hover { border-color: #b5d6b5; background: #fff; }
.form-row input:focus {
  outline: none;
  border-color: #4caf50;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(76, 175, 80, 0.12);
}

.btn {
  height: 40px;
  border: none;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-primary {
  background: linear-gradient(135deg, #4caf50, #2e7d32);
  color: #fff;
  box-shadow: 0 2px 8px rgba(76, 175, 80, 0.25);
}
.btn-primary:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(76, 175, 80, 0.35);
}
.btn-outline {
  background: #fff;
  color: #2d8a45;
  border: 1.5px solid #c8e0c8;
}
.btn-outline:hover:not(:disabled) {
  background: #e8f5e9;
  border-color: #2d8a45;
}
.flex-1 { flex: 1; }
.w-full { width: 100%; margin-top: 4px; }

/* 动态条件行 - chip 风格 */
.cond-row {
  align-items: center;
  background: #f7faf6;
  padding: 8px;
  border-radius: 10px;
  border: 1.5px dashed #c8e0c8;
}
.cond-row select, .cond-row input {
  height: 34px !important;
  font-size: 13px !important;
  background: #fff !important;
}
.cond-row button {
  height: 34px;
  width: 34px;
  border: none;
  border-radius: 8px;
  background: #ffe8e8;
  color: #e74c3c;
  font-size: 14px;
  cursor: pointer;
  flex-shrink: 0;
}
.cond-row button:hover { background: #ffcccc; }

.query-list { margin-top: 12px; }
.result-summary { font-size: 12px; color: #888; margin-bottom: 8px; }
.query-card {
  padding: 12px;
  border: 1.5px solid #e8f0e8;
  border-radius: 10px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.2s;
  background: #fff;
}
.query-card:hover {
  border-color: #4caf50;
  box-shadow: 0 2px 8px rgba(76, 175, 80, 0.1);
}
.query-card:active { background: #e8f5e9; }
.qc-title { font-size: 14px; font-weight: 600; color: #2c3e2d; }
.qc-info { font-size: 12px; color: #888; margin-top: 4px; }
.pager-row { display: flex; justify-content: space-between; margin-top: 12px; gap: 8px; }
.pager-row button {
  flex: 1;
  padding: 8px 16px;
  border: 1.5px solid #c8e0c8;
  border-radius: 8px;
  background: #fff;
  font-size: 13px;
  color: #2d8a45;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s;
}
.pager-row button:hover:not(:disabled) {
  background: #e8f5e9;
  border-color: #2d8a45;
}
.pager-row button:disabled { opacity: 0.3; cursor: not-allowed; }
.pager-row button:disabled { opacity: 0.3; }

/* 统计 */
.stat-list { margin-top: 12px; }
.stat-row {
  display: flex; align-items: center; padding: 10px 0;
  border-bottom: 1px solid #f5f5f5; font-size: 13px;
}
.sr-name { flex: 1; }
.sr-count { width: 50px; text-align: right; color: #2d8a45; font-weight: 600; }
.sr-area { width: 70px; text-align: right; color: #999; font-size: 12px; }

/* 酸化分析 */
.acid-tip { font-size: 13px; color: #666; margin-bottom: 12px; }
.acid-actions { display: flex; gap: 8px; margin: 12px 0; }
.acid-actions .btn { flex: 1; }
.acid-actions .btn.active { background: #e74c3c; color: #fff; }
.acid-result { margin-top: 16px; }
.acid-summary { display: flex; gap: 12px; margin-bottom: 16px; }
.as-item { flex: 1; background: #fff5f5; border-radius: 8px; padding: 12px; text-align: center; }
.as-val { font-size: 20px; font-weight: 700; color: #e74c3c; }
.as-label { font-size: 12px; color: #999; margin-top: 4px; }
.acid-sub-title { font-size: 14px; font-weight: 600; color: #333; margin: 16px 0 8px; }

/* 高级统计 */
.adv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 16px; }
.adv-card {
  background: #fff; border: 1.5px solid #e8f0e8; border-radius: 12px;
  padding: 14px 10px; cursor: pointer; text-align: center;
  transition: all 0.2s;
}
.adv-card:hover { border-color: #4caf50; box-shadow: 0 2px 8px rgba(76,175,80,0.15); }
.adv-card:active { transform: scale(0.98); }
.adv-card:disabled { opacity: 0.5; cursor: not-allowed; }
.adv-icon { font-size: 24px; margin-bottom: 6px; }
.adv-title { font-size: 14px; font-weight: 600; color: #2c3e2d; }
.adv-desc { font-size: 11px; color: #999; margin-top: 2px; }
.adv-result { margin-top: 12px; }
.adv-sub-title { font-size: 14px; font-weight: 600; color: #333; margin-bottom: 8px; }

/* pH趋势列表 */
.ph-trend-list { max-height: 300px; overflow-y: auto; }
.ph-trend-item { display: flex; align-items: center; padding: 8px 0; border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.pt-name { flex: 1; }
.pt-ph { color: #666; }
.pt-change { font-weight: 600; }
.pt-change.down { color: #e74c3c; }
.pt-change.up { color: #2d8a45; }

/* 酸化风险列表 */
.acid-risk-list { max-height: 300px; overflow-y: auto; }
.risk-item { display: flex; align-items: center; padding: 10px 0; border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.ri-name { flex: 1; font-weight: 500; }
.ri-risk { font-weight: 700; color: #e74c3c; margin: 0 12px; }
.ri-detail { font-size: 11px; color: #999; }

/* 过渡动画 */
.slide-enter-active, .slide-leave-active { transition: transform 0.3s ease; }
.slide-enter-from, .slide-leave-to { transform: translateY(100%); }
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
/* 结果面板从顶部淡入 */
.result-pop-enter-active, .result-pop-leave-active { transition: all 0.25s ease; }
.result-pop-enter-from, .result-pop-leave-to { opacity: 0; transform: translateY(-20px); }

/* ===== AI 对话 ===== */
.ai-fab { display: none; /* 已合并到 fab-bar，不再独立渲染 */ }
.ai-fab-active {
  background: linear-gradient(135deg, #6c5ce7, #a29bfe) !important;
  color: #fff !important;
  box-shadow: 0 2px 8px rgba(108,92,231,0.4) !important;
}
@keyframes pulse {
  0%,100% { box-shadow: 0 4px 16px rgba(108,92,231,0.35); }
  50% { box-shadow: 0 4px 24px rgba(108,92,231,0.55); }
}

.ai-chat {
  position: absolute; bottom: 130px; right: 14px; z-index: 22;
  width: calc(100% - 28px); max-width: 420px; height: 60vh; max-height: 560px;
  background: #fff; border-radius: 14px;
  box-shadow: 0 8px 28px rgba(0,0,0,0.18);
  display: flex; flex-direction: column;
  overflow: hidden;
}
.ac-resize {
  display: none;
  position: absolute;
  top: 0; left: 0;
  width: 18px; height: 18px;
  cursor: nwse-resize;
  z-index: 5;
}
.ac-resize::before {
  content: '';
  position: absolute;
  top: 4px; left: 4px;
  width: 10px; height: 10px;
  border-left: 2px solid #c0c0c0;
  border-top: 2px solid #c0c0c0;
  border-radius: 2px;
}
.ac-resize:hover::before { border-color: #6c5ce7; }
.ac-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 14px; border-bottom: 1px solid #eee;
  font-size: 14px; font-weight: 600; color: #6c5ce7;
  background: #fafafa;
}
.ac-close { background: none; border: none; font-size: 18px; color: #999; cursor: pointer; padding: 4px; }
.ac-header-actions { display: flex; align-items: center; gap: 8px; }
.ac-end {
  font-size: 12px; font-weight: 600; color: #6c5ce7;
  background: rgba(108, 92, 231, 0.1); border: 1px solid rgba(108, 92, 231, 0.3);
  border-radius: 12px; padding: 3px 10px; cursor: pointer; transition: all 0.2s;
}
.ac-end:hover:not(:disabled) { background: rgba(108, 92, 231, 0.18); }
.ac-end:disabled { opacity: 0.5; cursor: not-allowed; }
.ac-body {
  flex: 1; overflow-y: auto; padding: 12px;
  display: flex; flex-direction: column; gap: 10px;
}
.ac-body::-webkit-scrollbar { width: 6px; }
.ac-body::-webkit-scrollbar-thumb { background: #d0d0d8; border-radius: 3px; }
.ac-msg { display: flex; max-width: 92%; gap: 8px; align-items: flex-end; }
.ac-msg.user { align-self: flex-end; flex-direction: row-reverse; }
.ac-msg.assistant { align-self: flex-start; }
.ac-avatar {
  flex-shrink: 0; width: 28px; height: 28px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center; font-size: 15px;
  background: #efeafc;
}
.ac-bubble {
  padding: 10px 14px; border-radius: 14px; font-size: 14px;
  line-height: 1.6; white-space: pre-wrap; word-break: break-word;
}
.ac-msg.user .ac-bubble { background: linear-gradient(135deg, #6c5ce7, #a29bfe); color: #fff; border-bottom-right-radius: 4px; }
.ac-msg.assistant .ac-bubble { background: #f5f3ff; color: #333; border-bottom-left-radius: 4px; border: 1px solid #ece8fb; }
.ac-bubble.thinking { padding: 14px 20px; }
.dot-pulse { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #999; animation: dotAnim 1.2s infinite; }
.calling-text { margin-left: 8px; font-size: 13px; color: #6c5ce7; }
@keyframes dotAnim {
  0%,80%,100% { opacity: 0.3; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1.2); }
}
/* Markdown 渲染样式 */
.markdown-body { word-break: break-word; }
.markdown-body > *:first-child { margin-top: 0; }
.markdown-body > *:last-child { margin-bottom: 0; }
.markdown-body h1, .markdown-body h2, .markdown-body h3, .markdown-body h4 { margin: 12px 0 6px; font-weight: 700; line-height: 1.3; }
.markdown-body h1 { font-size: 18px; }
.markdown-body h2 { font-size: 16px; }
.markdown-body h3 { font-size: 15px; }
.markdown-body h4 { font-size: 14px; }
.markdown-body p { margin: 6px 0; }
.markdown-body ul, .markdown-body ol { margin: 6px 0; padding-left: 22px; }
.markdown-body li { margin: 3px 0; }
.markdown-body a { color: #6c5ce7; text-decoration: underline; }
.markdown-body strong { font-weight: 700; color: #2d2d2d; }
.markdown-body blockquote { margin: 8px 0; padding: 6px 12px; border-left: 3px solid #6c5ce7; background: rgba(108,92,231,0.06); color: #555; border-radius: 0 6px 6px 0; }
.markdown-body code { background: #eceafc; padding: 1px 5px; border-radius: 4px; font-family: Consolas, monospace; font-size: 12.5px; color: #c026d3; }
.markdown-body pre { background: #1e1e2e; color: #e4e4e7; padding: 12px 14px; border-radius: 10px; overflow-x: auto; margin: 8px 0; }
.markdown-body pre code { background: none; color: inherit; padding: 0; }
.markdown-body table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 13px; }
.markdown-body th, .markdown-body td { border: 1px solid #d9d9e3; padding: 6px 8px; text-align: left; }
.markdown-body th { background: #f3f0ff; font-weight: 600; }
.markdown-body tr:nth-child(even) td { background: #faf9ff; }
.markdown-body hr { border: none; border-top: 1px solid #e0e0e0; margin: 10px 0; }
/* 欢迎语与建议 */
.ac-welcome { text-align: center; color: #888; padding: 18px 8px; }
.ac-welcome-title { font-size: 15px; font-weight: 600; color: #6c5ce7; margin-bottom: 6px; }
.ac-welcome-sub { font-size: 12px; margin-bottom: 12px; }
.ac-suggest { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; }
.ac-chip { border: 1px solid #d9d2f7; background: #f7f5ff; color: #6c5ce7; padding: 6px 12px; border-radius: 16px; font-size: 12.5px; cursor: pointer; transition: all 0.15s; }
.ac-chip:hover { background: #6c5ce7; color: #fff; }
/* 地图选中上下文提示 */
.ac-context-hint {
  margin: 0 12px; padding: 5px 10px;
  background: #eef5ff; border-left: 3px solid #6c5ce7;
  border-radius: 4px; font-size: 11.5px; color: #555;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
/* 输入区 */
.ac-footer {
  display: flex; gap: 8px; padding: 10px 12px; border-top: 1px solid #eee;
}
.ac-footer input {
  flex: 1; height: 40px; padding: 0 12px; border: 1.5px solid #e0e0e0;
  border-radius: 20px; font-size: 14px; background: #f5f5f5; outline: none;
}
.ac-footer input:focus { border-color: #6c5ce7; }
.ac-footer button {
  height: 40px; padding: 0 18px; border: none; border-radius: 20px;
  background: linear-gradient(135deg, #6c5ce7, #a29bfe); color: #fff;
  font-size: 14px; font-weight: 600; cursor: pointer;
}
.ac-footer button:disabled { opacity: 0.5; }

/* 弹窗 */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 30;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.modal-content {
  width: 100%;
  max-height: 80vh;
  background: #fff;
  border-radius: 16px 16px 0 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid #eee;
  font-weight: 600;
}
.modal-close {
  background: none;
  border: none;
  font-size: 18px;
  color: #999;
  cursor: pointer;
  padding: 4px;
}
.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px 16px;
}
.modal-list .query-card {
  margin-bottom: 8px;
}

/* Toast */
.toast {
  position: absolute;
  top: 60px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  padding: 10px 20px;
  border-radius: 8px;
  font-size: 13px;
  z-index: 25;
  white-space: nowrap;
}
.toast.error { background: rgba(231, 76, 60, 0.9); }
.toast.info { background: rgba(52, 152, 219, 0.9); }

/* 绘制工具条（叠加分析 / 多边形绘制时） */
.draw-toolbar {
  position: absolute;
  top: 56px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 30;
  display: flex;
  align-items: center;
  gap: 10px;
  background: #fff;
  padding: 8px 12px;
  border-radius: 24px;
  box-shadow: 0 4px 18px rgba(0, 0, 0, 0.15);
}
.draw-hint {
  font-size: 13px;
  color: var(--text-secondary, #666);
}

@media (min-width: 769px) {
  .top-bar { padding: 10px 20px; }
  .top-title { font-size: 18px; }
  .bottom-panel {
    left: 50%; transform: translateX(-50%);
    width: 440px; border-radius: 16px 16px 0 0;
  }
  .slide-enter-active, .slide-leave-active { transition: transform 0.3s ease; }
  .slide-enter-from, .slide-leave-to { transform: translateY(100%); }
  .bottom-tabs {
    left: 50%; transform: translateX(-50%);
    width: 440px; border-radius: 14px 14px 0 0;
  }
  .theme-panel { right: 20px; }
  .fab-menu { bottom: 40px; right: 24px; }
  .ai-fab { bottom: 80px; right: 24px; }
  .ai-chat {
    bottom: 100px; right: 24px;
    width: var(--chat-width, 520px);
    max-width: var(--chat-width, 520px);
    height: var(--chat-height, 60vh);
    max-height: 800px;
  }
  .ac-resize { display: block; }
  .ai-fab { bottom: 40px; left: 24px; }
  .modal-overlay { align-items: center; }
  .modal-content {
    width: 520px;
    max-height: 70vh;
    border-radius: 16px;
  }
}
/* 缓冲区分析按钮 */
.buffer-actions {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #eee;
}

.buffer-btn {
  width: 100%;
  padding: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: transform 0.2s;
}

.buffer-btn:hover {
  transform: scale(1.02);
}

/* 缓冲区对话框 */
.buffer-dialog {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.buffer-dialog-content {
  background: white;
  padding: 24px;
  border-radius: 12px;
  min-width: 320px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.buffer-dialog-content h3 {
  margin: 0 0 16px 0;
  color: #333;
}

.buffer-dialog-content .form-item {
  margin-bottom: 16px;
}

.buffer-dialog-content label {
  display: block;
  margin-bottom: 8px;
  color: #666;
}

.buffer-dialog-content input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
}

/* 分析信息说明 */
.analysis-info {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 6px;
  margin-bottom: 16px;
}

.analysis-info p {
  margin: 0;
  font-size: 13px;
  color: #666;
  line-height: 1.6;
}

.analysis-info strong {
  color: #333;
}

.buffer-dialog-content .buffer-actions {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.buffer-dialog-content button {
  flex: 1;
  padding: 10px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
}

.btn-primary {
  background: #667eea;
  color: white;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-cancel {
  background: #f0f0f0;
  color: #666;
}

/* 缓冲区/测量/叠加/适宜性 结果面板（左上角卡片，不与右侧聊天重叠） */
.buffer-result-panel {
  position: absolute;
  top: 60px; left: 14px;
  width: 340px;
  max-height: 40vh;
  background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  border-radius: 14px;
  box-shadow: 0 8px 28px rgba(0,0,0,0.14), 0 2px 8px rgba(0,0,0,0.08);
  z-index: 35;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  backdrop-filter: blur(10px);
}
.buffer-result-panel .panel-handle { display: none; }
.buffer-result-panel .panel-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  padding: 0 16px 16px;
  -webkit-overflow-scrolling: touch;
}

.panel-header {
  padding: 16px 20px;
  font-size: 16px;
  font-weight: 700;
  color: #1a1a1a;
  background: linear-gradient(90deg, #f0f9ff 0%, #e0f2fe 100%);
  border-bottom: 2px solid #bae6fd;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.btn-clear-buffer {
  padding: 6px 12px;
  background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
  border: 1px solid #fca5a5;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  color: #dc2626;
  cursor: pointer;
  transition: all 0.2s ease;
  box-shadow: 0 2px 4px rgba(220, 38, 38, 0.1);
}

.btn-clear-buffer:hover {
  background: linear-gradient(135deg, #fecaca 0%, #fda4af 100%);
  border-color: #f87171;
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(220, 38, 38, 0.2);
}

.btn-clear-buffer:active {
  transform: translateY(0);
}

.panel-body {
  padding: 20px;
  overflow-y: auto;
}

.result-summary-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.summary-card {
  position: relative;
  border-radius: 14px;
  padding: 16px 12px;
  text-align: center;
  transition: all 0.3s ease;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
  overflow: hidden;
}

.summary-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
}

.summary-card.primary {
  background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
}

.summary-card.primary::before {
  background: linear-gradient(90deg, #3b82f6 0%, #60a5fa 100%);
}

.summary-card.secondary {
  background: linear-gradient(135deg, #dcfce7 0%, #bbf7d0 100%);
}

.summary-card.secondary::before {
  background: linear-gradient(90deg, #22c55e 0%, #4ade80 100%);
}

.summary-card.tertiary {
  background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
}

.summary-card.tertiary::before {
  background: linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%);
}

.summary-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 6px 16px rgba(0,0,0,0.12);
}

.card-icon {
  font-size: 24px;
  margin-bottom: 8px;
  opacity: 0.8;
}

.card-value {
  font-size: 26px;
  font-weight: 800;
  margin-bottom: 6px;
  line-height: 1;
}

.summary-card.primary .card-value {
  color: #1e40af;
}

.summary-card.secondary .card-value {
  color: #15803d;
}

.summary-card.tertiary .card-value {
  color: #b45309;
}

.card-label {
  font-size: 11px;
  color: #64748b;
  font-weight: 500;
  line-height: 1.3;
}

/* 适宜性评价面板：缩小三个统计卡片 */
.compact-cards {
  gap: 8px;
  margin-bottom: 12px;
}
.compact-cards .summary-card {
  padding: 10px 8px;
  border-radius: 10px;
}
.compact-cards .card-value {
  font-size: 18px;
  margin-bottom: 4px;
}
.compact-cards .card-label {
  font-size: 11px;
}

/* 覆盖率可视化 */
.coverage-visualization {
  background: white;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

.coverage-title {
  font-size: 13px;
  font-weight: 600;
  color: #475569;
  margin-bottom: 12px;
}

.coverage-bar-container {
  height: 24px;
  background: #f1f5f9;
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  box-shadow: inset 0 2px 4px rgba(0,0,0,0.06);
}

.coverage-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #3b82f6 0%, #60a5fa 50%, #93c5fd 100%);
  border-radius: 12px;
  transition: width 0.6s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  box-shadow: 0 2px 8px rgba(59, 130, 246, 0.3);
}

.coverage-bar-fill::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.3) 50%, transparent 100%);
  animation: shimmer 2s infinite;
}

@keyframes shimmer {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

.coverage-percentage {
  text-align: right;
  font-size: 20px;
  font-weight: 700;
  color: #3b82f6;
  margin-top: 8px;
}

/* 提示信息 */
.info-tip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: linear-gradient(90deg, #fef3c7 0%, #fde68a 100%);
  border-radius: 10px;
  border-left: 4px solid #f59e0b;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

.tip-icon {
  font-size: 18px;
  flex-shrink: 0;
}

.tip-text {
  font-size: 13px;
  color: #92400e;
  line-height: 1.5;
}

@media (max-width: 768px) {
  .buffer-result-panel {
    top: 60px; left: 14px; right: auto; bottom: auto;
    width: calc(100% - 28px);
    max-width: 340px;
    max-height: 35vh;
    border-radius: 14px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.14);
  }
  .buffer-result-panel .panel-handle { display: none; }
}

.grade-legend {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 12px 0 4px;
}

.grade-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  padding: 8px 10px;
  background: rgba(255,255,255,0.95);
  border-radius: 8px;
  border: 1px solid #eef0f3;
}

.grade-item .legend-color {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  flex-shrink: 0;
}

.grade-item .grade-label {
  font-weight: 600;
  color: #1f2937;
  min-width: 78px;
}

.grade-item .grade-count {
  color: #2563eb;
  font-weight: 600;
  min-width: 48px;
}

.grade-item .grade-crops {
  color: #6b7280;
  font-size: 12px;
}

</style>
