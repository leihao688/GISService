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

**1. 初始化数据库**

按顺序执行 `src/main/resources/db/` 下的 SQL 脚本，以及可选的 `sql/sys_content.sql`（系统内容数据）。

> ⚠️ 首次登录后请**修改默认管理员密码**。

**2. 后端**

```bash
./mvnw spring-boot:run
```

默认端口 `8081`。数据源、JWT secret 均支持环境变量覆盖，见下表。

**3. 前端**

```bash
cd prac-five-vue
npm install
npm run dev
```

## 环境变量

以下配置在 `application.yml` 中均有默认值（与本地开发一致），生产环境建议通过环境变量覆盖：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `DB_HOST` / `DB_PORT` / `DB_NAME` | `localhost` / `5432` / `gis_db` | 数据库连接 |
| `DB_USERNAME` / `DB_PASSWORD` | `postgres` / `123` | 数据库账号 |
| `JWT_SECRET` | 内置默认值 | JWT 签名密钥，生产必须修改 |

## License

本仓库为学习/演示项目，未指定开源协议。
