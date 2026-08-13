"""Prompt 加载工具"""

from utils.config_load import prompts_config
from utils.logger_tool import get_logger
from utils.path_handle import get_absolute_path_with_base, get_project_root
from datetime import datetime

logger = get_logger(__name__)


def load_prompt(config_key: str) -> str:
    if config_key not in prompts_config:
        raise KeyError(f"yaml 未配置 '{config_key}'")

    prompt_path = get_absolute_path_with_base(
        get_project_root(), prompts_config[config_key]
    )

    with open(prompt_path, 'r', encoding='utf-8') as f:
        return f.read()


def main_prompts_load():
    return load_prompt('rag_main_path')


def rag_prompts_load():
    return load_prompt('rag_summarize_path')


def rag_rewrite_prompts_load():
    return load_prompt('rag_rewrite_path')


def rag_correct_prompts_load():
    return load_prompt('rag_correct_path')


def intend_prompts_load():
    return load_prompt('intend_path')
