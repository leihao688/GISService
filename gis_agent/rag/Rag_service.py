"""RAG 检索增强生成服务 —— 支持查询纠错 + 父子分块"""
import asyncio
import time
import jieba
from langchain_core.messages import SystemMessage, HumanMessage
from openai import OpenAI
from utils.config_load import rag_config

from rag.Vector_Store import VectorStore
from models.factor import create_chat_model
from utils.prompt_load import rag_prompts_load, rag_rewrite_prompts_load, rag_correct_prompts_load
from utils.logger_tool import get_logger
from utils.pg_logger import pg_logger

logger = get_logger(__name__)


class RagService:
    def __init__(self):
        self.vector_store = VectorStore()
        self.retriever = self.vector_store.get_retriever()
        self.model = create_chat_model()

        self.query_rewrite_prompt = rag_rewrite_prompts_load()
        self.query_correct_prompt = rag_correct_prompts_load()

    def query_correct(self, query: str) -> str:
        """查询纠错：修正错别字、统一术语"""
        try:
            prompt = self.query_correct_prompt.replace("{query}", query)
            messages = [HumanMessage(content=prompt)]
            result = self.model.invoke(messages).content.strip()
            if result != query:
                logger.info(f"查询纠错: '{query}' → '{result}'")
            return result
        except Exception as e:
            logger.error(f"查询纠错失败: {e}")
            return query

    def query_rewrite(self, query: str) -> str:
        """查询重写以提升检索效果"""
        try:
            prompt = self.query_rewrite_prompt.replace("{question}", query)
            messages = [HumanMessage(content=prompt)]
            result = self.model.invoke(messages).content.strip()
            logger.info(f"查询重写: '{query}' → '{result}'")
            return result
        except Exception as e:
            logger.error(f"查询重写失败: {e}")
            return query

    def get_summary(self, query: str) -> str:
        """检索并总结（管道：纠错 → 重写 → 检索 → 关键词校验 → 总结）"""
        from agent.tools.middleware import current_session_id
        session_id = current_session_id.get()
        start = time.time()
        retrieved_docs = 0
        top_score = 0.0
        hit = False
        try:
            # 1. 查询纠错
            corrected_query = self.query_correct(query)

            # 2. 查询重写
            rewrite_query = self.query_rewrite(corrected_query)

            # 3. 检索
            docs = self.retriever.invoke(rewrite_query)
            retrieved_docs = len(docs) if docs else 0
            if retrieved_docs:
                top_score = max((d.metadata.get('rrf_score', 0) for d in docs), default=0)
            if not docs:
                return "知识库中未找到相关信息"

            # 4. 关键词校验
            query_words = set(jieba.cut(query.lower()))
            stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一',
                         '？', '。', '！', '，', '、'}
            query_words = {w for w in query_words if w not in stopwords and len(w) > 1}

            has_match = any(
                any(word in doc.page_content.lower() for word in query_words)
                for doc in docs
            )
            if not has_match and query_words:
                logger.info(f"检索结果不包含查询关键词: {query}")
                return "知识库中未找到相关信息"
            hit = True

            # 5. 构建上下文
            context_text = ""
            for i, doc in enumerate(docs):
                score = doc.metadata.get('rrf_score', 0)
                chunk_type = doc.metadata.get('chunk_type', 'child')
                type_label = "(父块)" if chunk_type == "parent" else ""
                context_text += f"参考资料{i+1} {type_label}(相关度={score:.4f}):\n{doc.page_content}\n\n"

            # 6. 直接构造 messages，避免 PromptTemplate 兼容问题
            system_text = (
                "你是一位土壤学和土地治理专家。请根据下面提供的参考资料，"
                "用简洁专业的中文回答用户的问题。如果参考资料中没有相关信息，请明确说明。"
            )
            user_text = f"问题：{query}\n\n参考资料：\n{context_text}\n\n请根据参考资料回答问题。"
            messages = [
                SystemMessage(content=system_text),
                HumanMessage(content=user_text),
            ]

            # 调试：打印消息内容
            for idx, msg in enumerate(messages):
                logger.info(f"message[{idx}] type={type(msg).__name__}, "
                            f"content_type={type(msg.content)}, "
                            f"content_len={len(msg.content) if isinstance(msg.content, str) else 'N/A'}")

            # 直接用 OpenAI 兼容接口调用，避免 LangChain 转换问题
            client = OpenAI(
                api_key=rag_config["dashscope_api_key"],
                base_url=rag_config.get("dashscope_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
            )
            raw_messages = []
            for msg in messages:
                role = "system" if isinstance(msg, SystemMessage) else "user"
                raw_messages.append({"role": role, "content": msg.content})
            logger.info(f"raw_messages={raw_messages}")
            response = client.chat.completions.create(
                model=rag_config["chat_model_name"],
                messages=raw_messages,
                temperature=0.3,
                max_tokens=2048,
                timeout=60,
            )
            result = response.choices[0].message.content
            return result.strip()

        except Exception as e:
            logger.error(f"RAG 总结失败: {e}")
            return f"RAG 查询异常: {str(e)}"
        finally:
            # RAG 埋点（异步不阻塞）
            duration_ms = int((time.time() - start) * 1000)
            try:
                pg_logger.log_rag(
                    session_id=session_id,
                    query=query,
                    retrieved_docs=retrieved_docs,
                    top_score=float(top_score),
                    duration_ms=duration_ms,
                    success=hit,
                )
            except Exception as log_err:
                logger.debug(f"RAG 埋点失败（已忽略）: {log_err}")

    async def aget_summary(self, query: str) -> str:
        """异步检索总结（供 Agent 工具调用）"""
        return await asyncio.to_thread(self.get_summary, query)
