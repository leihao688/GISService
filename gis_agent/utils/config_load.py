"""通用工具"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

# 加载项目根目录 .env，确保 yaml 里的 ${ENV} 引用可被替换
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env", override=True)


def _expand(value):
    """递归替换字符串中的 ${ENV} / $ENV 为环境变量值（与 kg/cognee_config.py 的 _expand 一致）。"""
    if isinstance(value, str):
        return os.path.expandvars(value)
    if isinstance(value, dict):
        return {k: _expand(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand(v) for v in value]
    return value


def load_config(config_path: str, encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return _expand(yaml.load(f, Loader=yaml.FullLoader))


config_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "yamlConfig")
rag_config = load_config(os.path.join(config_dir, "rag.yaml"))
chorma_config = load_config(os.path.join(config_dir, "chorma.yaml"))
prompts_config = load_config(os.path.join(config_dir, "prompt.yaml"))
redis_config = load_config(os.path.join(config_dir, "redis.yaml"))
