# GISService — 数字土壤 WebGIS 平台 + AI 智能体

一个"**数据后端 + Web 前端 + AI 智能体 + 实时监控**"四层一体的数字土壤 GIS 系统。用户既能通过地图界面查询、分析土壤数据，也能用**中文自然语言**指挥 AI 智能体完成土壤分析与空间分析，并且每一步智能体行为都有 RisingWave 实时监控指标可观测。

---

## ✨ 功能亮点

### 🧠 AI 智能体（核心亮点）

- **多智能体编排**：Supervisor + 3 个专家 worker（`data` 土壤数据 / `knowledge` 土壤学知识 / `spatial` 空间分析）+ 通用兜底，基于 LangGraph 图编排。
- **Skills 技能系统（Single Source of Truth）**：每个专家的 prompt 与工具从 `skill_registry` 统一注册，单 Agent 与多 Agent 模式共用同一份定义；还带 `skill_optimizer` / `skill_initializer` 的技能自动进化机制。
- **安全护栏**：领域相关性检测 + 可拦截，护栏走 **GLM-4-Flash 免费档**，与主链路 Qwen 不同模型家族，构成**模型多样性防御**。
- **双层记忆**：Redis 会话记忆 + **mem0 长期语义记忆**（跨会话抽取/检索用户事实），并提供独立 MCP Server。
- **RAG + 知识图谱融合检索**：Chroma 向量库（BM25 + 向量 **RRF 混合检索**）叠加 cognee 知识图谱（Neo4j + 向量），`knowledge` 专家做融合问答。
- **MCP 工具生态**：GIS 工具通过 MCP 协议暴露（端口 9000），另有 mem0 记忆 MCP（端口 9001），可插拔扩展。

### 📊 实时监控（RisingWave · 智能体可观测）

系统用 **RisingWave 物化视图**对流式指标做实时聚合，前端大屏直接查：

| 物化视图 | 指标 |
|---|---|
| `mv_chat_qpm` | 每分钟对话量、活跃会话/用户、平均耗时、成功率 |
| `mv_tool_performance` | 工具调用次数、平均 / **P99** / 最大耗时、成功率 |
| `mv_skill_stats` | 技能/模式使用次数、成功率、平均耗时 |
| `mv_rag_quality` | RAG 检索质量 |
| `mv_slow_tools` | 最近 1 小时慢调用 Top |
| `mv_session_trace` | 会话链路追踪 |

> 简单说：**AI 智能体的每一句话、每一次工具调用，都有实时大盘在盯着。**

### 🗺️ GeoServer 集成

- **反向代理**：`/api/geoserver/**` 透明转发 WMS / WFS 请求到 GeoServer，前端无需直连。
- **图层自动同步**：通过 GeoServer **REST API** 拉取所有图层 → 下载 SLD 样式 → 解析出**图例** → 组装入库（`POST /api/geo/layer-groups/sync-from-geoserver`）。
- **SLD 图例解析器**：`SldLegendParser` 自动解析 SLD 规则生成图例，无样式的图层用 `DefaultLegends` 兜底。

### 🌍 WebGIS 前端

- **OpenLayers 地图**：多图层叠加、图例、酸化风险分析、自定义地图、省域地图、离线地图。
- **ECharts 统计**：土壤类型 / 行政区 / pH 分布 / 有机质分布等图表统计。
- **数据能力**：土壤数据多条件分页查询、采集、导出、数据权限管理。
- **业务模块**：知识库、社区、新闻/公告、客服、个人中心（含头像裁剪）。

### 🔐 安全与工程

- JWT 无状态认证 + Spring Security + Redis 会话（TTL 滑动续期）。
- BCrypt 密码加密、逻辑删除、MyBatis-Plus 多数据源（业务库 + 监控库）。

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                          Vue3 前端 (5174)                        │
│   OpenLayers 地图 · ECharts 图表 · 社区/知识库 · 监控大屏         │
└───────┬────────────────────────────┬─────────────────────────────┘
        │ /api · /user · /uploads      │ 聊天对话
        ▼                              ▼
┌─────────────────────┐   ┌────────────────────────────────────────┐
│  Java 后端 (8081)   │   │      AI 智能体 · FastAPI (8001)        │
│  Spring Boot        │   │  Supervisor → data/knowledge/spatial   │
│  JWT · Security     │   │  Skills 系统 · 护栏 · mem0 记忆        │
│  MyBatis-Plus       │   │  RAG(Chroma+BM25) + 知识图谱(cognee)   │
└────┬───────────┬─────┘   └──────┬────────────┬───────────────────┘
     │           │                │ MCP(9000/9001)
     ▼           ▼                ▼
┌────────┐  ┌────────┐      ┌──────────┐
│PostGIS │  │ Redis  │      │ GeoServer│  ── 图层/图例 REST 同步
└────────┘  └────────┘      └──────────┘
     │
     ▼
┌──────────────┐  RisingWave 物化视图(4566)  →  监控大屏
│ Neo4j(KG)    │
└──────────────┘
```

---

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Spring Boot 3.1.5 · Java 17 · Spring Security · MyBatis-Plus 3.5.5 · JWT (jjwt) · Hutool |
| 数据库 | PostgreSQL + PostGIS（空间数据）· Redis（会话/缓存） |
| 地图服务 | GeoServer（WMS / WFS，workspace `digital_soil`，REST + SLD 图例同步） |
| 实时监控 | RisingWave（流式物化视图）+ PostgreSQL 监控数据源 |
| 前端 | Vue 3 · Vite · Pinia · Vue Router · OpenLayers · ECharts · Axios |
| AI 智能体 | LangChain / LangGraph · Qwen(阿里云百炼) · GLM(智谱) · mem0 · cognee(Neo4j) · Chroma · MCP · FastAPI |

---

## 目录结构

```
GISService/
├── src/main/java/org/example/gisservice/
│   ├── config/          # Security、JWT、MyBatis-Plus、Web、监控数据源
│   ├── controller/      # 用户/土壤/图层/GeoServer代理/监控/内容管理
│   ├── entity/ dto/ vo/ service/ mapper/   # 分层业务代码
│   └── util/            # JWT、SLD 图例解析、正则等工具
├── src/main/resources/
│   ├── application.yml
│   ├── db/              # 数据库初始化脚本（init/migrate/图层/查询记录）
│   ├── mapper/          # MyBatis-Plus XML
│   └── static/          # 内置静态页
├── sql/sys_content.sql  # 系统内容数据
├── prac-five-vue/       # Vue3 前端（地图/图表/社区/监控大屏）
└── gis_agent/           # AI 智能体（Python，详见 gis_agent/README.md）
```

---

## 快速开始

### 0. 环境准备

| 依赖 | 版本 / 说明 |
|---|---|
| JDK | 17 |
| PostgreSQL | 需启用 PostGIS 扩展 |
| Redis | 默认 `localhost:6379` |
| Node.js | 22+ / 24+（前端） |
| Python | 3.10+（仅智能体需要） |
| GeoServer | 可选，默认 `localhost:8080` |
| RisingWave | 可选，仅监控大屏需要，默认 `localhost:4566` |
| Neo4j | 可选，仅智能体知识图谱需要，`bolt://localhost:7687` |

### 1. 初始化数据库

```bash
psql -U postgres
CREATE DATABASE gis_db;
\c gis_db
CREATE EXTENSION IF NOT EXISTS postgis;
```

按顺序执行 `src/main/resources/db/` 下脚本：`init.sql`（建表）→ `migrate.sql`（数据/账号）→ `geo_layer_group.sql`（图层分组）→ `query_record.sql`（查询记录）；可选导入 `sql/sys_content.sql`（系统内容）。

> ⚠️ 首次登录后请**修改默认管理员密码**。

### 2. GeoServer 配置（可选但推荐）

1. 安装 GeoServer（或 `docker run -p 8080:8080 kartoza/geoserver`）。
2. 新建 workspace **`digital_soil`**，新建 PostGIS 数据源指向 `gis_db`，发布图层。
3. 可为图层配置 **SLD 样式**（系统会自动解析生成图例）。
4. 修改 `application.yml` 中的 `geoserver.url` / `wms-url` / `wfs-url`。
5. 启动后端后调用一次接口同步图层与图例：

```bash
curl -X POST "http://localhost:8081/api/geo/layer-groups/sync-from-geoserver?overwrite=true"
```

### 3. 启动后端（Spring Boot · 端口 8081）

```bash
./mvnw spring-boot:run
```

### 4. 启动前端（Vue3 + Vite · 端口 5174）

```bash
cd prac-five-vue
npm install
npm run dev
```

浏览器打开 `http://localhost:5174`。Vite 已配置代理：`/api`、`/user`、`/uploads` → 后端 8081，`/geoserver` → GeoServer 8080。

### 5. 启动智能体（Python · 可选）

```bash
cd gis_agent
cp .env.example .env     # 填入 QWEN_API_KEY / ZHIPU_API_KEY 等
pip install -r requirements.txt
```

三个进程分别在不同终端启动：

```bash
python start_mcp.py        # ① GIS 工具 MCP Server（9000）
python start_mem0_mcp.py   # ② mem0 记忆 MCP Server（9001）
python -m API.main         # ③ FastAPI 服务（8001）
```

> 智能体通过 `GIS_API_BASE`（默认 `http://localhost:8081`）调用 Java 后端。详见 [`gis_agent/README.md`](gis_agent/README.md)。

---

## 环境变量

后端 `application.yml` 与智能体 `.env.example` 均支持环境变量覆盖：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `DB_HOST` / `DB_PORT` / `DB_NAME` | `localhost` / `5432` / `gis_db` | PostgreSQL 连接 |
| `DB_USERNAME` / `DB_PASSWORD` | `postgres` / `123` | 数据库账号 |
| `JWT_SECRET` | 内置默认值 | JWT 签名密钥，生产必须修改 |
| `QWEN_API_KEY` / `QWEN_BASE_URL` | — | 智能体主链路大模型（阿里云百炼） |
| `ZHIPU_API_KEY` | — | 护栏 + cognee 知识图谱 |
| `GIS_API_BASE` | `http://localhost:8081` | 智能体 → Java 后端地址 |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_DB` | `localhost` / `6379` / `2` | Redis（会话 + mem0） |

---

## 数据模型（核心表）

| 表 | 说明 |
|---|---|
| `sys_user` | 用户（手机号登录，BCrypt 密码，角色 ADMIN/USER） |
| `soil_data` | 土壤样点（pH、有机质、全氮、有效磷、速效钾 + 经纬度/地块面积，PostGIS 空间数据） |
| `geo_layer_group` | 图层分组（由 GeoServer REST 同步，含图例） |
| `query_record` | 查询记录 |
| `sys_news` / `sys_announcement` / `sys_community_post` | 内容与社区模块 |
| `trsh_part` | 配套业务数据 |

---

## License

本仓库为学习/演示项目，未指定开源协议。
