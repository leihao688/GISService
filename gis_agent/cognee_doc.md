# GIS 知识图谱（cognee）技术文档

> 本文档聚焦本项目中 **cognee 知识图谱** 相关部分：配置、构建、查询、可视化与踩坑记录。
> 涉及文件：`yamlConfig/cognee.yaml`、`kg/cognee_config.py`、`kg/knowledge_graph.py`、`init_kg.py`、`check_kg.py`，以及 `.env` 中的相关变量。

---

## 1. 概述

本项目用 [cognee](https://github.com/topoteretes/cognee) 把 `data/` 目录下的 Markdown 知识文档构建成 **「实体 + 关系」知识图谱**，并存入 **Neo4j** 图数据库。

与现有的 ChromaDB 向量库（RAG）的分工：

| 能力 | ChromaDB（RAG） | cognee 知识图谱 |
|------|----------------|----------------|
| 检索方式 | 语义相似块（哪段文字最相关） | 实体关系图（A 和 B 有什么关系） |
| 适合问题 | 「哪段资料讲了 X」 | 「X 与 Y 的因果/上下游关系是什么」 |
| 存储 | 向量 + 文档分块 | 图谱（节点 + 关系）+ 向量 |

两者互补，cognee 作为 Agent 的另一种检索能力暴露（`kg_search` 工具）。

### 核心链路

```
data/*.md
   │  init_kg.py
   ▼
KnowledgeGraphService.build_from_directory()
   │  逐个文件读取文本 → cognee.add() → cognee.cognify()
   │  （cognify 阶段：LLM 抽实体/关系 + Embedding 向量化 + 写入 Neo4j）
   ▼
Neo4j (bolt://localhost:7687)  ← 252 节点 / 559 关系（实测）
   │
   ▼
KnowledgeGraphService.search_graph()  ← 图补全问答
```

---

## 2. 目录结构（仅 cognee 相关）

```
gis_agent/
├── yamlConfig/
│   └── cognee.yaml            # cognee 全部运行配置（LLM / Embedding / Neo4j）
├── kg/
│   ├── __init__.py
│   ├── cognee_config.py       # 加载 cognee.yaml → 注入环境变量 → 配置 cognee
│   └── knowledge_graph.py     # 知识图谱服务：构建 / 查询 / 维护
├── init_kg.py                 # 构建图谱的命令行入口（支持 --reset）
├── check_kg.py                # 图谱查询测试脚本
├── .env                       # ZHIPU_API_KEY / LLM_API_KEY / NEO4J_PASSWORD 等
├── .cognee_system/            # 构建产物（cognee 系统目录）
└── .data_storage/             # 构建产物（cognee 数据/文本副本）
```

> `.cognee_system/` 与 `.data_storage/` 是运行 `init_kg.py` 时自动生成的，**重建图谱前可手动删除**（见下文 `--reset`）。

---

## 3. 环境准备

### 3.1 依赖

`requirements.txt` 中与知识图谱相关的依赖：

```text
# 知识图谱（基于 cognee：向量 + 实体关系图）
# Neo4j 图库需本机自起 Neo4j 服务（bolt://localhost:7687），cognee[neo4j] 含 neo4j 驱动
cognee[neo4j]
```

> 其它依赖（fastapi、langchain、chromadb 等）属于 RAG / API 部分，此处略。
> 建议用项目自带的 WSL 虚拟环境 `.venv_wsl` 安装。

### 3.2 环境变量（`.env`）

cognee 通过 `kg/cognee_config.py` 读取 `.env` 中的以下变量（文档中以占位符表示真实密钥）：

```bash
# 智谱 GLM / BigModel API Key —— cognee 的 LLM（GLM-5.2）使用
# 注意：与下面 RAG 用的 DASHSCOPE_API_KEY 是不同服务商
ZHIPU_API_KEY=<你的智谱API Key>

# Embedding 模型 Key —— cognee 的向量化走 DashScope text-embedding-v3
# cognee.yaml 里用 ${LLM_API_KEY} 引用本变量
LLM_API_KEY=<你的 DashScope API Key>

# Neo4j 图库登录密码
NEO4J_PASSWORD=<你的 Neo4j 密码>
```

> 其它如 `TELEMETRY_DISABLED` 会在 `cognee_config.py` 里自动设置，无需在 `.env` 里写。

### 3.3 Neo4j 与 APOC 插件

- 本机需自起 Neo4j 服务，监听 `bolt://localhost:7687`，HTTP 控制台 `http://localhost:7474`。
- **必须安装 APOC 插件**（cognee 1.x 用 `apoc.create.addLabels` 打实体标签）。
  - 若是 WSL 里 `apt` 安装的 Neo4j（非 Docker），需手动下载与本机版本匹配的 `apoc-<version>-core.jar` 放到 `plugins/`，并在 `neo4j.conf` 放开：
    ```properties
    dbms.security.procedures.unrestricted=apoc.*
    ```
  - 重启 Neo4j：`sudo service neo4j restart`。

---

## 4. 配置文件：`yamlConfig/cognee.yaml`

```yaml
# ============================================================
# Cognee 知识图谱配置
# 当前：LLM 走智谱 GLM-5.2（编码套餐，必须用 /api/coding/paas/v4 端点才扣套餐额度）；
#      Embedding 走 DashScope text-embedding-v3（编码套餐一般不含 embedding 额度，
#      且智谱账号通用余额不足，故向量化复用 DashScope 余额）。
# 密钥见 .env：ZHIPU_API_KEY（智谱）、LLM_API_KEY（DashScope）、NEO4J_PASSWORD
# ============================================================

# ---- 大模型：智谱 GLM-5.2（编码套餐，custom 工具必须用 coding 端点）----
# 注意：必须用 llm_provider: custom（而非 openai）。cognee 所有 LLM 都走 litellm；
# 若用 openai/glm-5.2 且 provider=openai，litellm 会把 glm-5.2 识别成原生 ZhipuAI 模型，
# 改走 ZhipuAI 的 JWT 签名鉴权，而 coding 端点只认原始 API Key 的 Bearer 鉴权 → 报
# "令牌已过期或验证不正确"。custom + openai/ 前缀强制 litellm 用 openai 适配器，
# 按 LLM_ENDPOINT + LLM_API_KEY 直连 coding 端点（与 _diag_glm.py 成功路径一致）。
llm_provider: custom
llm_model: openai/glm-5.2
llm_api_key: ${ZHIPU_API_KEY}
llm_endpoint: https://open.bigmodel.cn/api/coding/paas/v4

# 若 cognify 抽实体报 thinking/tool_choice 冲突，取消下一行注释（智谱 GLM 支持 enable_thinking）
# llm_args: '{"enable_thinking": false}'
# 速率限制应对：开启重试退避，避免智谱 coding 端点 RPM 触发 429 时整次 cognify 失败
llm_args: '{"num_retries": 5, "request_timeout": 120}'

# ---- Embedding：DashScope text-embedding-v3（openai_compatible 引擎，直连 OpenAI SDK 避免 litellm 卡死）----
embedding_provider: openai_compatible
embedding_model: text-embedding-v3
embedding_api_key: ${LLM_API_KEY}
embedding_endpoint: https://dashscope.aliyuncs.com/compatible-mode/v1
embedding_dimensions: 1024
# DashScope text-embedding-v3 单次批量上限为 10（>10 报 batch size invalid）。
# cognee 上层按 embedding_batch_size 分批后再调用 embed_text，故必须 ≤10。
embedding_batch_size: 10

# ---- 图库 / 向量库 ----
graph_database_provider: neo4j
vector_db_provider: lancedb

# Neo4j 连接信息（本地自起的服务）
graph_database_url: bolt://localhost:7687
graph_database_username: neo4j
graph_database_password: ${NEO4J_PASSWORD}
graph_database_name: neo4j

# ---- 访问控制（重要，Neo4j Community 必看）----
# cognee 1.x 默认开启「多用户/多租户模式」，会为每个 dataset 在 Neo4j 里 CREATE 独立数据库；
# 但 Neo4j Community Edition 不支持建库。关掉退回单库全局模式。
enable_backend_access_control: "false"
require_authentication: "false"

# ---- 数据集名 ----
dataset_name: gis_knowledge

# ---- 持久化目录 ----
system_root_directory: .cognee_system
data_root_directory: .data_storage
```

---

## 5. 核心代码

### 5.1 `kg/__init__.py`

```python
"""知识图谱子包：基于 cognee 构建与查询实体关系图谱"""
```

### 5.2 `kg/cognee_config.py`

加载 `cognee.yaml`，把配置（含 `${ENV}` 展开）注入为环境变量，**再** `import cognee`，并对 litellm / tiktoken 做兼容性兜底。

```python
"""加载 cognee.yaml 并把配置写入 cognee 运行环境。

关键点（练手项目必看）：
- cognee 的配置最稳妥的方式是「在 import cognee 之前设置好环境变量」，
  因为 cognee 在初始化时会读取这些环境变量。所以我们在这里统一通过
  os.environ 注入，再 import cognee，避免不同版本 config API 差异。
- 配置项的对应关系见 yamlConfig/cognee.yaml 的注释。
"""
import os
from dotenv import load_dotenv
import yaml

from utils.logger_tool import get_logger
from utils.path_handle import get_project_root

logger = get_logger(__name__)

# 避免 cognee 启动时的遥测上报，减少练手时的网络噪音
os.environ.setdefault("TELEMETRY_DISABLED", "true")


def _expand(value):
    """支持 ${ENV_VAR} 写法，从环境变量解析（解析失败保留原值）"""
    if isinstance(value, str):
        return os.path.expandvars(value)
    return value


def load_cognee_yaml() -> dict:
    """读取 cognee.yaml，并把 ${ENV} 展开为真实值"""
    from dotenv import dotenv_values

    dotenv_path = os.path.join(get_project_root(), ".env")
    # 1) 直接读取 .env 文件的真实内容（不依赖 shell 变量，绕过 load_dotenv 覆盖坑）
    file_vals = dotenv_values(dotenv_path)
    # 2) 标准 load_dotenv（顺手执行）
    load_dotenv(dotenv_path, override=True)
    # 3) 双保险：把 .env 里读到的真实值强制写回 os.environ，确保 shell 残留的旧
    #    export（如 sk-779）被 .env 的真实值（如 f625f）覆盖。
    for k, v in file_vals.items():
        if v is not None:
            os.environ[k] = v

    cfg_path = os.path.join(get_project_root(), "yamlConfig", "cognee.yaml")
    with open(cfg_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    cfg = {k: _expand(v) for k, v in raw.items()}
    return cfg


_CONFIG = None  # 模块级缓存，保证只配置一次


def configure_cognee() -> dict:
    """把 yaml 配置注入环境变量，再 import cognee，返回本项目关心的运行参数。

    返回 dict 包含：dataset_name / system_root_directory / data_root_directory
    """
    global _CONFIG
    if _CONFIG is not None:
        return _CONFIG

    cfg = load_cognee_yaml()

    # 把相对路径解析为项目根目录下的绝对路径（cognee 必须绝对路径）
    system_root = os.path.abspath(
        cfg.get("system_root_directory") or os.path.join(get_project_root(), ".cognee_system")
    )
    data_root = os.path.abspath(
        cfg.get("data_root_directory") or os.path.join(get_project_root(), ".data_storage")
    )
    os.makedirs(system_root, exist_ok=True)
    os.makedirs(data_root, exist_ok=True)

    # 在 import cognee 之前写入环境变量（最兼容的方式）
    os.environ["LLM_PROVIDER"] = cfg["llm_provider"]
    os.environ["LLM_MODEL"] = cfg["llm_model"]
    os.environ["LLM_API_KEY"] = cfg["llm_api_key"]
    os.environ["LLM_ENDPOINT"] = cfg["llm_endpoint"]

    # ---- 关键兜底：litellm 的 openai 适配器实际读 OPENAI_API_KEY / OPENAI_API_BASE，
    # 而 cognee 的 custom provider 未必把 LLM_API_KEY 透传过去（实测会导致 401 令牌错误）。
    # 这里把智谱 key / coding 端点同步写入 litellm 真正读取的变量，确保 litellm 拿到正确鉴权。
    os.environ["OPENAI_API_KEY"] = cfg["llm_api_key"]
    os.environ["OPENAI_API_BASE"] = cfg["llm_endpoint"]

    # ---- 额外 LLM 参数（JSON 字符串，可选）----
    # 仅当 cognee.yaml 里显式写了 llm_args 才注入。例如 GLM-5.2 默认 thinking 模式
    # 与 cognee 抽实体用的 tool_choice=required 冲突时，在 yaml 里加：
    #   llm_args: '{"enable_thinking": false}'
    # 让 LiteLLM 转发给智谱以关闭思考模式。
    _la = cfg.get("llm_args")
    if _la:
        import json
        if isinstance(_la, (dict, list)):
            _la = json.dumps(_la)
        os.environ["LLM_ARGS"] = str(_la)

    os.environ["EMBEDDING_PROVIDER"] = cfg["embedding_provider"]
    os.environ["EMBEDDING_MODEL"] = cfg["embedding_model"]
    os.environ["EMBEDDING_API_KEY"] = cfg["embedding_api_key"]
    os.environ["EMBEDDING_ENDPOINT"] = cfg["embedding_endpoint"]
    os.environ["EMBEDDING_DIMENSIONS"] = str(cfg["embedding_dimensions"])
    # DashScope text-embedding-v3 单次批量上限为 10（>10 报 batch size invalid）。
    # cognee 上层按 get_batch_size() 分批后再调用 embed_text，故必须 ≤10。
    os.environ["EMBEDDING_BATCH_SIZE"] = str(cfg.get("embedding_batch_size", 10))

    os.environ["GRAPH_DATABASE_PROVIDER"] = cfg["graph_database_provider"]
    os.environ["VECTOR_DB_PROVIDER"] = cfg["vector_db_provider"]
    # Neo4j 连接信息（旧版 cognee 在 import 时读取这些环境变量；新版用下方 set_graph_db_config）
    os.environ["GRAPH_DATABASE_URL"] = cfg["graph_database_url"]
    os.environ["GRAPH_DATABASE_USERNAME"] = cfg["graph_database_username"]
    os.environ["GRAPH_DATABASE_PASSWORD"] = cfg["graph_database_password"]
    os.environ["GRAPH_DATABASE_NAME"] = cfg.get("graph_database_name", "neo4j")
    os.environ["SYSTEM_ROOT_DIRECTORY"] = system_root
    os.environ["DATA_ROOT_DIRECTORY"] = data_root

    # ---- 访问控制：关掉多用户/多租户模式，适配 Neo4j Community ----
    # cognee 1.x 默认 ENABLE_BACKEND_ACCESS_CONTROL=true，会为每个 dataset 在 Neo4j
    # 里 CREATE 独立数据库；Community 版不支持建库会直接报错。设为 false 退回单库全局模式。
    os.environ["ENABLE_BACKEND_ACCESS_CONTROL"] = cfg.get("enable_backend_access_control", "false")
    os.environ["REQUIRE_AUTHENTICATION"] = cfg.get("require_authentication", "false")

    # 真正 import cognee（此时配置已就绪）
    import cognee  # noqa: F401  确保后续模块能直接 import

    # ---- 再次兜底 litellm：直接设全局 api_key / api_base ----
    # 实测 cognee 的 custom provider 走 litellm 时，可能不把 LLM_API_KEY 透传给
    # litellm 的 openai 适配器，导致智谱返回 401「令牌已过期或验证不正确」。
    # 这里强制把智谱 key + coding 端点写入 litellm 全局，确保任何未显式传 key 的调用都拿到正确鉴权。
    try:
        import litellm as _litellm
        _litellm.api_key = cfg["llm_api_key"]
        _litellm.api_base = cfg["llm_endpoint"]

        # ---- 速率限制应对：智谱 coding 端点有 RPM 限制，cognify 并发抽实体易触发 429 ----
        # 1) 开启重试退避（litellm 默认可能不重试 429，导致一次限流就整个 cognify 失败）；
        # 2) 降低全局异步并发，避免瞬时把端点打满。
        _litellm.num_retries = 5
        _litellm.request_timeout = 120
        try:
            _litellm.max_async_requests = 3
        except Exception:
            pass

        # ---- 兜底：cognee 可能把 stale 的旧 key（如 sk-779）显式传入 litellm 的
        # acompletion/completion，导致 401 令牌错误。这里拦截调用，对本文配置的 GLM
        # 模型强制用 .env 里的真实 key / coding 端点，确保打到智谱的是正确鉴权。
        _orig_acomp = _litellm.acompletion
        _orig_comp = _litellm.completion

        async def _dbg_acomp(*a, **kw):
            if kw.get("model") == cfg["llm_model"]:
                kw["api_key"] = cfg["llm_api_key"]
                kw["api_base"] = cfg["llm_endpoint"]
            return await _orig_acomp(*a, **kw)

        def _dbg_comp(*a, **kw):
            if kw.get("model") == cfg["llm_model"]:
                kw["api_key"] = cfg["llm_api_key"]
                kw["api_base"] = cfg["llm_endpoint"]
            return _orig_comp(*a, **kw)

        _litellm.acompletion = _dbg_acomp
        _litellm.completion = _dbg_comp
        try:
            import litellm.main as _lm
            _lm.acompletion = _dbg_acomp
            _lm.completion = _dbg_comp
        except Exception:
            pass
    except Exception:  # pragma: no cover
        pass

    # ---- 修补 tiktoken：兼容 DashScope 等非 OpenAI 模型名 ----
    # cognee 初始化时会用 tiktoken.encoding_for_model(model) 给 embedding 模型找分词器；
    # DashScope 的 text-embedding-v3 不在 tiktoken 内置映射里，会抛 KeyError 导致整个初始化失败。
    # 这里兜底：找不到就退回 cl100k_base（只影响分块尺寸估算，无功能影响）。
    try:
        import tiktoken as _tiktoken
        _orig_encoding_for_model = _tiktoken.encoding_for_model

        def _safe_encoding_for_model(model_name):
            try:
                return _orig_encoding_for_model(model_name)
            except (KeyError, ValueError):
                return _tiktoken.get_encoding("cl100k_base")

        _tiktoken.encoding_for_model = _safe_encoding_for_model
    except Exception:  # pragma: no cover - 补丁失败不应阻断主流程
        pass

    # Neo4j 图库配置：新版用 config.set_graph_db_config；旧版已通过上面环境变量生效
    _graph_cfg = {
        "graph_database_provider": cfg["graph_database_provider"],
        "graph_database_url": cfg["graph_database_url"],
        "graph_database_username": cfg["graph_database_username"],
        "graph_database_password": cfg["graph_database_password"],
        "graph_database_name": cfg.get("graph_database_name", "neo4j"),
    }
    try:
        cognee.config.set_graph_db_config(_graph_cfg)
    except AttributeError:
        logger.warning("[cognee] 当前版本无 set_graph_db_config，已退回环境变量方式配置 Neo4j")

    _CONFIG = {
        "dataset_name": cfg.get("dataset_name", "gis_knowledge"),
        "system_root_directory": system_root,
        "data_root_directory": data_root,
    }
    logger.info(
        f"[cognee] 配置完成 | dataset={_CONFIG['dataset_name']} "
        f"| 图库={cfg['graph_database_provider']} | 系统目录={system_root}"
    )
    return _CONFIG
```

### 5.3 `kg/knowledge_graph.py`

知识图谱服务类：构建（`build_from_directory`）、增量追加（`add_text`）、三类查询（`search_graph` / `search_chunks` / `search_insights`）、清空（`reset`），并对 cognee 新旧两套 API 做了兼容兜底。

```python
"""知识图谱服务：基于 cognee 构建与查询实体关系图谱。

与现有 ChromaDB 向量库的关系（很重要）：
- ChromaDB（rag/Vector_Store.py）：做「语义相似块」检索，适合「哪段文字最相关」。
- cognee 知识图谱：把文档抽成「实体 + 关系」存成图，适合
    「A 和 B 有什么关系？」「某实体的上下游/成因/影响是什么？」这类跨文档推理。
两者互补，本服务把 cognee 作为一种新的检索能力暴露给 Agent。

cognee 新旧两套 API 兼容说明：
- 旧（教程文档常用）：cognee.add / cognee.cognify / cognee.search(SearchType.*)
- 新（v1+）：cognee.remember / cognee.recall
下方方法做了兼容兜底，安装到哪个版本都能跑。
"""
import asyncio
import os
from typing import Optional

from utils.logger_tool import get_logger
from kg.cognee_config import configure_cognee
from utils.path_handle import get_project_root

logger = get_logger(__name__)


class KnowledgeGraphService:
    def __init__(self):
        self._cfg = configure_cognee()
        self.dataset_name = self._cfg["dataset_name"]

    # ---------------- 构建 ----------------
    async def build_from_directory(self, directory: str) -> str:
        """把目录下所有知识文件加入图谱并 cognify（首次建图用这个）。

        注意：cognee 会递归扫描整个目录，直接喂目录会把 ChromaDB 的
        data/chroma_db/chroma.sqlite3（.sqlite3 无加载器）也拖进来导致报错。
        这里改为：只收集受支持的文档类型，并跳过 chroma_db 内部存储目录
        与 md5_store.txt 等辅助文件，再逐个文件加入。
        """
        import cognee

        dir_path = self._resolve(directory)
        files = self._collect_documents(dir_path)
        if not files:
            logger.warning(f"[kg] 在 {dir_path} 下未找到可入库的知识文件")
            return "未找到可入库的知识文件。"
        logger.info(f"[kg] 开始构建知识图谱: {dir_path}，共 {len(files)} 个文件")
        # 重建数据目录：reset() 的 prune_data() 会删掉 .data_storage，而 cognee.add()
        # 不会自动重建，导致后续读取副本时 FileNotFoundError。这里先确保目录存在。
        os.makedirs(self._cfg["data_root_directory"], exist_ok=True)
        # 以「文本字符串」方式加入：cognee.add(文件路径) 在 1.4 下未能把内容落盘到
        # .data_storage（导致 cognify 读 text_<hash>.txt 时报 FileNotFoundError），
        # 改为读取文本直接传字符串，cognee 会可靠地存成 text_<hash>.txt。
        text_exts = {".md", ".txt", ".csv", ".json", ".yaml", ".yml",
                     ".log", ".html", ".xml"}
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in text_exts:
                with open(f, "r", encoding="utf-8") as fh:
                    await self._add(fh.read())
            else:
                await self._add(f)
        await self._cognify()
        logger.info("[kg] 知识图谱构建完成")
        return f"知识图谱构建完成（数据集: {self.dataset_name}，共 {len(files)} 个文件）"

    def _collect_documents(self, directory: str) -> list:
        """递归收集可入库的文档路径，跳过内部存储目录与辅助文件。"""
        # cognee 支持的文档扩展名（取自其加载器白名单）
        supported = {
            ".md", ".txt", ".pdf", ".csv", ".json", ".html", ".xml",
            ".yaml", ".yml", ".log",
        }
        skip_dirs = {"chroma_db"}          # ChromaDB 持久化目录，不是知识
        skip_files = {"md5_store.txt"}      # 哈希记录，不是知识
        files = []
        for root, dirs, names in os.walk(directory):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for n in names:
                if n in skip_files:
                    continue
                if os.path.splitext(n)[1].lower() in supported:
                    files.append(os.path.join(root, n))
        return sorted(files)

    async def add_text(self, text: str, dataset_name: Optional[str] = None) -> str:
        """追加一段文本并增量 cognify（适合运行时动态补充知识）"""
        import cognee

        ds = dataset_name or self.dataset_name
        await self._add(text, ds)
        await self._cognify(ds)
        return f"已向数据集 {ds} 增量添加文本并完成 cognify"

    # ---------------- 查询 ----------------
    async def search_graph(self, query: str, top_k: int = 15) -> str:
        """图补全问答（默认、最强）：基于实体关系图推理后返回答案片段"""
        st = self._search_type("GRAPH_COMPLETION")
        results = await self._search(query, st, top_k)
        return self._format(results, query)

    async def search_chunks(self, query: str, top_k: int = 5) -> str:
        """仅返回最相关的原文分块（不依赖图推理）"""
        st = self._search_type("CHUNKS")
        results = await self._search(query, st, top_k)
        return self._format(results, query)

    async def search_insights(self, query: str, top_k: int = 5) -> str:
        """返回从图谱中提炼的洞察/总结"""
        st = self._search_type("INSIGHTS")
        results = await self._search(query, st, top_k)
        return self._format(results, query)

    # ---------------- 维护 ----------------
    async def reset(self) -> str:
        """清空知识图谱（谨慎使用，会删除图与向量数据）"""
        import cognee

        try:
            await cognee.prune.prune_data()
            await cognee.prune.prune_system()
        except Exception as e:  # 不同版本 prune 接口略有差异，best-effort
            logger.warning(f"[kg] prune 接口异常（可忽略）: {e}")
        # prune_data() 会删掉 .data_storage 目录，但 cognee.add() 不会自动重建；
        # 这里立即重建，保证紧随其后的 build_from_directory / add_text 能正常写入。
        os.makedirs(self._cfg["data_root_directory"], exist_ok=True)
        return "知识图谱已请求清空（若未生效可手动删除 .cognee_system / .data_storage 目录）"

    # ============== 内部辅助 ==============
    async def _add(self, data, dataset_name: Optional[str] = None):
        import cognee

        ds = dataset_name or self.dataset_name
        try:
            await cognee.add(data, dataset_name=ds)
        except TypeError:
            # 新 API：remember(data, dataset_name=...)
            await cognee.remember(data, dataset_name=ds)

    async def _cognify(self, dataset_name: Optional[str] = None):
        import cognee

        ds = dataset_name or self.dataset_name
        try:
            await cognee.cognify(datasets=[ds])
        except (TypeError, AttributeError):
            # 新 API 的 remember 已内含处理，无需再 cognify
            pass

    def _search_type(self, name: str):
        from cognee import SearchType

        return getattr(SearchType, name)

    async def _search(self, query: str, search_type, top_k: int):
        import cognee

        try:
            return await cognee.search(query_text=query, query_type=search_type, top_k=top_k)
        except TypeError:
            # 兼容旧版位置参数写法
            return await cognee.search(query, query_type=search_type)

    def _format(self, results, query: str) -> str:
        if results is None:
            return "知识图谱未检索到相关内容。"
        if isinstance(results, list):
            parts = []
            for r in results:
                if isinstance(r, str):
                    parts.append(r)
                else:
                    # SearchResult 对象通常带 .text / .payload
                    text = getattr(r, "text", None)
                    if text:
                        parts.append(text)
                    else:
                        parts.append(str(r))
            if not parts:
                return "知识图谱未检索到相关内容。"
            return "\n\n".join(parts)
        return str(results)

    def _resolve(self, p: str) -> str:
        if os.path.isabs(p):
            return p
        return os.path.join(get_project_root(), p)


# 给 Agent 工具用的同步便捷入口（在同步函数里跑异步）
def run_search(query: str, mode: str = "graph", top_k: int = 15) -> str:
    svc = KnowledgeGraphService()
    if mode == "chunks":
        coro = svc.search_chunks(query, top_k)
    elif mode == "insights":
        coro = svc.search_insights(query, top_k)
    else:
        coro = svc.search_graph(query, top_k)
    try:
        return asyncio.run(coro)
    except RuntimeError:
        # 已处于事件循环中（如 FastMCP 异步工具），用 to_thread 兜住
        return asyncio.get_event_loop().run_until_complete(coro)
```

### 5.4 `init_kg.py`

构建图谱的命令行入口。带 `--reset` 时先硬删 `.cognee_system` / `.data_storage` 再重建。

```python
"""初始化知识图谱：将 data/ 目录下的 Markdown 文件构建成 cognee 知识图谱。

用法（在项目根目录执行）：
    python init_kg.py            # 构建 data/ 下的全部知识
    python init_kg.py --reset    # 先清空旧图再重建

说明：
- 首次构建会调用大模型做实体/关系抽取，耗时取决于文档量与模型速度，请耐心等待。
- 构建产物默认落在 .cognee_system / .data_storage（见 yamlConfig/cognee.yaml）。
"""
import argparse
import asyncio
import os
import shutil
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from kg.knowledge_graph import KnowledgeGraphService


async def main(reset: bool):
    if reset:
        print(">> 清空旧知识图谱 ...")
        # 硬清理：直接删除 cognee 的数据/系统目录。cognee 1.4 的 prune_data() 未能清除
        # 上一次以「文件路径」注册、但 .data_storage 已被删的 Data item 元数据，导致
        # cognify 仍去读取缺失的 text_<hash>.txt 而 FileNotFoundError。
        # 必须在 import cognee 之前执行（此时无打开的 DB 句柄），让 cognee 从头重建。
        for d in (".cognee_system", ".data_storage"):
            p = os.path.join(PROJECT_ROOT, d)
            if os.path.isdir(p):
                shutil.rmtree(p)
                print(f"   已删除: {p}")
    svc = KnowledgeGraphService()
    print(">> 开始从 data/ 构建知识图谱（首次构建会调用大模型抽取实体关系，请稍候）...")
    msg = await svc.build_from_directory("data")
    print(f">> {msg}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="构建 cognee 知识图谱")
    parser.add_argument("--reset", action="store_true", help="先清空旧图再重建")
    args = parser.parse_args()
    asyncio.run(main(args.reset))
```

### 5.5 `check_kg.py`

图谱查询测试脚本，验证图推理问答是否可用。

```python
"""知识图谱测试脚本（需先运行 python init_kg.py 构建图谱）

用法：
    python check_kg.py
"""
import asyncio
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from kg.knowledge_graph import KnowledgeGraphService


async def main():
    svc = KnowledgeGraphService()

    test_questions = [
        "土壤酸化与有机质之间有什么关系？",
        "高标准农田建设与土壤改良的因果链条是什么？",
        "长汀水土流失治理模式涉及哪些关键措施？",
    ]

    for q in test_questions:
        print(f"\n{'=' * 60}")
        print(f"问题: {q}")
        print(f"{'-' * 60}")
        try:
            answer = await svc.search_graph(q)
            print(f"图谱回答:\n{answer}")
        except Exception as e:
            print(f"错误: {e}")


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 6. 使用流程

### 6.1 构建图谱

在已激活 `.venv_wsl` 的 **WSL 终端**里执行：

```bash
cd /mnt/c/Users/雷豪/PycharmProjects/gis_agent
source .venv_wsl/bin/activate
python init_kg.py --reset
```

- `--reset`：先清空旧图再重建（改了 `data/` 文档后建议加）。
- 不加 `--reset`：仅增量添加新文件。
- 首次构建会调用 GLM-5.2 抽实体/关系，耗时取决于文档量，请耐心等待。
- 成功标志：`[kg] 知识图谱构建完成` 与 `知识图谱构建完成（数据集: gis_knowledge，共 N 个文件）`。

### 6.2 查询图谱

```bash
python check_kg.py
```

或直接调用服务：

```python
from kg.knowledge_graph import KnowledgeGraphService
import asyncio

svc = KnowledgeGraphService()
ans = asyncio.run(svc.search_graph("土壤酸化与有机质之间有什么关系？"))
print(ans)
```

三种查询模式：

| 方法 | 用途 |
|------|------|
| `search_graph(query)` | 图补全问答（默认、最强），基于实体关系图推理 |
| `search_chunks(query)` | 仅返回最相关的原文分块（不依赖图推理） |
| `search_insights(query)` | 从图谱中提炼的洞察/总结 |

### 6.3 在 Neo4j Browser 中查看

1. 浏览器打开 **http://localhost:7474**，用 `neo4j` / 你的 `NEO4J_PASSWORD` 登录。
2. 清空顶部的 `:welcome`，粘贴 Cypher 运行（`Ctrl+Enter`）：

```cypher
// 节点总数 / 关系总数
MATCH (n) RETURN count(n) AS 节点数;
MATCH ()-[r]->() RETURN count(r) AS 关系数;

// 可视化全貌（限制 50，防过密）
MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 50;

// 实体类型分布
MATCH (n) RETURN labels(n) AS 类型, count(*) AS 数量 ORDER BY 数量 DESC;

// 关系类型分布
MATCH ()-[r]->() RETURN type(r) AS 关系, count(*) AS 数量 ORDER BY 数量 DESC;

// 按关键词搜实体
MATCH (n) WHERE n.name CONTAINS '土壤' RETURN n LIMIT 25;
```

3. 结果区切到 **Graph** 标签看可视化；点节点可在右侧看属性（`name`、cognee 自动打的标签）。

---

## 7. 常见问题与踩坑记录

### 7.1 `batch size is invalid` 报错（embedding 批量超限）

```
Error code: 400 - InvalidParameter: batch size is invalid, it should not be larger than 10
```

**根因**：DashScope `text-embedding-v3` 单次批量上限为 10，但 cognee 默认 `embedding_batch_size=36`。

**修复**（两处，缺一不可——因为项目是通过环境变量把 yaml 字段注入 cognee 的）：
1. `yamlConfig/cognee.yaml` 加 `embedding_batch_size: 10`；
2. `kg/cognee_config.py` 中把该值注入 `EMBEDDING_BATCH_SIZE` 环境变量。

```python
os.environ["EMBEDDING_BATCH_SIZE"] = str(cfg.get("embedding_batch_size", 10))
```

> 若恰好 10 也偶发被拒，可降到 5。

### 7.2 `401 令牌已过期或验证不正确`（LLM 鉴权）

**根因**：cognee 的 `custom` provider 走 litellm 时，可能不把 `LLM_API_KEY` 透传给 litellm 的 openai 适配器；或把 shell 残留的旧 key（`sk-779...`）显式传入，导致打到智谱 coding 端点的 key 不对。

**修复**（已在 `cognee_config.py` 中保留）：
- 把 `ZHIPU_API_KEY` 同步写入 `OPENAI_API_KEY` / `OPENAI_API_BASE`；
- 拦截 `litellm.acompletion/completion`，对配置的 GLM 模型强制换回 `.env` 真实 key / coding 端点。
- `llm_provider` 必须为 `custom`，`llm_model: openai/glm-5.2`，`llm_endpoint` 为 `coding` 端点（原生 JWT 路径会失败）。

### 7.3 Neo4j `apoc.create.addLabels` 报错（缺 APOC 插件）

**根因**：WSL 里 `apt` 安装的 Neo4j 不含 APOC，cognee 1.x 打实体标签时用到 `apoc.create.addLabels`。

**修复**：
- 下载与本机 Neo4j 版本匹配的 `apoc-<version>-core.jar` 到 `plugins/`；
- 在 `neo4j.conf` 放开 `dbms.security.procedures.unrestricted=apoc.*`；
- 重启 `sudo service neo4j restart`。

### 7.4 Neo4j Community 建库报错

**根因**：cognee 1.x 默认多租户模式会为每个 dataset `CREATE DATABASE`，Community 版不支持。

**修复**：`cognee.yaml` 中设 `enable_backend_access_control: "false"` 与 `require_authentication: "false"`，退回单库全局模式。

### 7.5 `tiktoken` 找不到 `text-embedding-v3`

cognee 初始化时给 embedding 模型找分词器，DashScope 模型不在 tiktoken 内置映射里会抛 `KeyError`。`cognee_config.py` 已打补丁：找不到时退回 `cl100k_base`（仅影响分块尺寸估算，无功能影响）。

---

## 8. cognee 新旧 API 兼容说明

cognee 在 1.x 经历了 API 变更，本项目做了兼容兜底，安装任意版本都能跑：

| 能力 | 旧 API（教程常见） | 新 API（v1+） | 本项目的兜底 |
|------|-------------------|--------------|--------------|
| 加入数据 | `cognee.add(data, dataset_name=)` | `cognee.remember(data, dataset_name=)` | `try add except TypeError → remember` |
| 处理 | `cognee.cognify(datasets=[ds])` | remember 已内含 | `try cognify except (TypeError, AttributeError) → pass` |
| 搜索 | `cognee.search(query, query_type=)` | `cognee.search(query_text=, query_type=, top_k=)` | `try 新写法 except TypeError → 旧写法` |

`SearchType` 的取值（`GRAPH_COMPLETION` / `CHUNKS` / `INSIGHTS`）通过 `getattr(SearchType, name)` 取，避免不同版本枚举名差异。
