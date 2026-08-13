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
