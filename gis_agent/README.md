# gis_agent — 土壤学 GIS 智能体

面向数字土壤领域的自然语言 AI Agent：用户用中文提问（如"某区域土壤酸化最严重的 5 个样点"），智能体自动完成意图识别、技能调度、工具调用与检索增强回答。

基于 LangChain / LangGraph 的多智能体架构，叠加技能系统（Single Source of Truth）、安全护栏、长期记忆与知识图谱。

## 架构

```
用户输入
  └─ MainAgent（入口）
       └─ Guardrail（安全护栏 · GLM-4-Flash 免费档，模型多样性防御）
            └─ Supervisor（LangGraph 编排）
                 ├─ data       土壤数据专家（查询/统计/酸化/对比 → GIS Java 后端）
                 ├─ knowledge  土壤学知识专家（RAG + 知识图谱融合检索）
                 ├─ spatial    空间分析专家（适宜性/缓冲/叠加，带地图副作用）
                 └─ general    通用闲聊 / 兜底
```

- **Skills 技能系统**（`agent/skills/`）：每个专家角色的 prompt 与工具从 `skill_registry` 统一读取，单 Agent 与多 Agent 模式共用同一份定义；`skill_optimizer` / `skill_initializer` 负责技能的自动进化与初始化。
- **记忆**（`agent/memory/`）：`SessionMemory`（Redis 会话）+ mem0 长期语义记忆（跨会话抽取/检索用户事实，含 MCP server）。
- **检索**（`rag/` + `kg/`）：Chroma 向量库 RAG + cognee 知识图谱（Neo4j + 向量），`knowledge` 专家做融合检索。
- **工具**（`agent/tools/`）：GIS 工具集、MCP client、调用链路监控中间件。
- **护栏**（`agent/guardrails/`）：领域相关性检测与拦截，默认开启。

## 目录结构

```
agent/        # 智能体核心（main_agent / multi_agent / skills / tools / guardrails / memory）
rag/          # 向量检索（Chroma + 文档切分）
kg/           # 知识图谱（cognee 配置与图谱构建）
models/       # LLM 模型工厂（Qwen / GLM / OpenAI）
prompts/      # prompt 模板
utils/        # 通用工具（日志等）
API/          # FastAPI 服务层
yamlConfig/   # cognee 等配置
sql/          # 相关 SQL
data/         # 土壤知识库文档（Markdown）
config.py     # 配置（env 注入）
```

## 环境变量

复制 `.env.example` 为 `.env` 并填写真实 Key。核心项：

| 变量 | 说明 |
|---|---|
| `QWEN_API_KEY` / `QWEN_BASE_URL` | 主链路大模型（阿里云百炼，推荐） |
| `ZHIPU_API_KEY` | 护栏（GLM-4-Flash）+ cognee 知识图谱共用 |
| `GIS_API_BASE` | GIS Java 后端地址（默认 `http://localhost:8081`） |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_DB` | Redis（会话 + mem0 记忆） |

## 依赖服务

- PostgreSQL + PostGIS（GIS 数据，由 Java 后端 `GISService` 提供）
- Redis
- Neo4j（知识图谱，`bolt://localhost:7687`，需本机启动）
- （可选）GIS Java 后端与 GeoServer

## 启动

```bash
pip install -r requirements.txt
cp .env.example .env   # 填写 Key
python start_mcp.py    # 启动 MCP 服务
python start_mem0_mcp.py
uvicorn API.<服务模块>:app --port <端口>
```

> 提示：依赖较重（langchain / chromadb / cognee），建议使用虚拟环境安装。
