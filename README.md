# GISService — 数字土壤 WebGIS 应用

基于 Spring Boot + Vue 3 的数字土壤 WebGIS 平台，提供土壤数据查询统计、图层管理、GeoServer 地图服务代理、实时数据监控与社区内容管理等功能；并内置一套基于 LangGraph 的自然语言 GIS 智能体（`gis_agent/`），支持用中文对话完成土壤数据分析与空间分析。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Spring Boot 3.1.5 · Java 17 · Spring Security · MyBatis-Plus 3.5.5 · JWT (jjwt) · Hutool · Lombok |
| 数据 | PostgreSQL + PostGIS · Redis · RisingWave（监控数据源，物化视图） |
| 地图服务 | GeoServer（WMS / WFS，workspace: `digital_soil`） |
| 前端 | Vue 3 · Vite · Pinia · Vue Router · OpenLayers · ECharts · Axios |
| AI 智能体 | LangChain / LangGraph 多智能体 · Qwen / GLM · RAG + cognee 知识图谱 · mem0 记忆（见 `gis_agent/`） |

## 目录结构

```
GISService/
├── src/main/java/org/example/gisservice/
│   ├── config/        # Security、JWT、MyBatis-Plus、Web、监控数据源配置
│   ├── controller/    # 用户、土壤数据、图层、GeoServer 代理、监控、内容管理等接口
│   ├── dto/           # 请求/响应对象
│   ├── vo/            # 视图对象
│   └── ...
├── src/main/resources/
│   ├── application.yml
│   ├── db/            # 数据库初始化脚本（init.sql / migrate.sql 等）
│   ├── mapper/        # MyBatis-Plus XML
│   └── static/        # 内置静态页
├── sql/sys_content.sql    # 系统内容数据
├── prac-five-vue/         # Vue 3 前端
└── gis_agent/             # 土壤学 GIS 智能体（Python，见 gis_agent/README.md）
```

## 环境依赖

- JDK 17
- PostgreSQL（启用 PostGIS 扩展）+ 数据库 `gis_db`
- Redis
- GeoServer（配置 workspace `digital_soil`）
- （可选）RisingWave，用于监控物化视图查询
- Node.js 22+ / 24+（前端）

## 启动

项目由三部分组成：**Java 后端**（数据服务）、**Vue 前端**（Web 界面）、**Python 智能体**（自然语言 GIS 助手，可选）。最小可用组合为「后端 + 前端」。

### 0. 环境准备

| 依赖 | 版本 / 说明 |
|---|---|
| JDK | 17 |
| PostgreSQL | 需启用 PostGIS，创建数据库 `gis_db` |
| Redis | 默认 `localhost:6379` |
| Node.js | 22+ / 24+（前端） |
| Python | 3.10+（仅智能体需要） |
| GeoServer | 可选，地图服务，默认 `localhost:8080` |
| Neo4j | 可选，仅智能体知识图谱需要，`bolt://localhost:7687` |

### 1. 初始化数据库

```bash
psql -U postgres
CREATE DATABASE gis_db;
\c gis_db
CREATE EXTENSION IF NOT EXISTS postgis;
```

按顺序执行 `src/main/resources/db/` 下的脚本：`init.sql`（建表）→ `migrate.sql`（数据/账号）→ `geo_layer_group.sql`（图层分组）→ `query_record.sql`（查询记录）；可选再导入 `sql/sys_content.sql`（系统内容/新闻等）。

> ⚠️ 首次登录后请**修改默认管理员密码**。

### 2. 启动后端（Spring Boot · 端口 8081）

```bash
./mvnw spring-boot:run
```

数据源与 JWT secret 支持环境变量覆盖，见下表。

### 3. 启动前端（Vue3 + Vite · 端口 5174）

```bash
cd prac-five-vue
npm install
npm run dev
```

浏览器打开 `http://localhost:5174`。Vite 已配置代理：`/api`、`/user`、`/uploads` → 后端 8081，`/geoserver` → GeoServer 8080。

### 4. 启动智能体（Python · 可选）

先准备环境变量：

```bash
cd gis_agent
cp .env.example .env     # 填入 QWEN_API_KEY / ZHIPU_API_KEY 等
pip install -r requirements.txt
```

再按顺序启动三个进程（分别在不同终端）：

```bash
# ① GIS 工具 MCP Server（端口 9000）
python start_mcp.py

# ② mem0 记忆 MCP Server（端口 9001）
python start_mem0_mcp.py

# ③ FastAPI 服务（端口 8001）
python -m API.main
```

> 智能体通过 `GIS_API_BASE`（默认 `http://localhost:8081`）调用 Java 后端；依赖 Redis 与 Neo4j。详见 [`gis_agent/README.md`](gis_agent/README.md)。

## 环境变量

以下配置在 `application.yml` 中均有默认值（与本地开发一致），生产环境建议通过环境变量覆盖：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `DB_HOST` / `DB_PORT` / `DB_NAME` | `localhost` / `5432` / `gis_db` | 数据库连接 |
| `DB_USERNAME` / `DB_PASSWORD` | `postgres` / `123` | 数据库账号 |
| `JWT_SECRET` | 内置默认值 | JWT 签名密钥，生产必须修改 |

## License

本仓库为学习/演示项目，未指定开源协议。
