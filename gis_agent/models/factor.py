"""模型工厂：从 rag.yaml 读取配置创建 LLM 和 Embedding 模型"""
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from utils.config_load import rag_config


def create_chat_model() -> ChatOpenAI:
    """创建 LLM 模型"""
    model_name = rag_config["chat_model_name"]
    extra = {}
    # 仅对明确的 thinking 模型开启 thinking 模式
    if "thinking" in model_name.lower() or "-a3b" in model_name.lower():
        extra = {"extra_body": {"enable_thinking": True}}
    return ChatOpenAI(
        api_key=rag_config["dashscope_api_key"],
        base_url=rag_config.get("dashscope_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        model=model_name,
        temperature=0.3,
        max_retries=2,
        timeout=60,
        **extra
    )


def create_embedding_model() -> OpenAIEmbeddings:
    """创建 Embedding 模型

    关键参数说明（阿里云百炼 MaaS 兼容端点）：
    - check_embedding_ctx_length=False：默认 True 时，langchain_openai 会用 tiktoken
      把文本切成 token id 后以 input=[[int,...]] 发送。百炼端点只接受 str/list[str]，
      会报 "contents is neither str nor list of str"。关闭后直接传原始字符串。
    - chunk_size=10：百炼 text-embedding-v3 单次批量上限为 10（>10 报 batch size invalid）。
      索引/检索都按此分批，避免超限。
    """
    return OpenAIEmbeddings(
        api_key=rag_config["dashscope_api_key"],
        base_url=rag_config.get("dashscope_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        model=rag_config["embedding_model_name"],
        check_embedding_ctx_length=False,
        chunk_size=10,
        max_retries=2,
        timeout=60,
    )
