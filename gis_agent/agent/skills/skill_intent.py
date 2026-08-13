"""意图分类器 —— LLM 驱动的 Skill 路由"""

import json
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate

from models.factor import create_chat_model
from utils.logger_tool import get_logger

log = get_logger(__name__)


class IntentClassifier:
    def __init__(self):
        self.model = create_chat_model()
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个专业的 GIS 土壤分析意图分类专家。
请分析用户输入，判断其真实意图，并返回最匹配的技能类别。

可用的技能类别：
{skill_descriptions}

⚠️ 严格约束：
1. "intent" 字段**必须**是上述列表中某个技能的名称，严禁使用中文或其他别名。
2. 请只返回 JSON 格式的结果，不要包含其他文字：
{{
    "intent": "技能名称",
    "confidence": 0.0-1.0之间的置信度,
    "reasoning": "简短的推理说明"
}}"""),
            ("user", "{query}")
        ])

    async def classify(self, query: str, available_skills: Dict[str, str]) -> Dict:
        try:
            skill_desc_text = "\n".join([
                f"- {name}: {desc}" for name, desc in available_skills.items()
            ])

            chain = self.prompt | self.model
            response = await chain.ainvoke({
                "query": query,
                "skill_descriptions": skill_desc_text,
            })

            content = response.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            result = json.loads(content)
            log.info(f"[IntentClassifier] query={query[:30]}, intent={result.get('intent')}, confidence={result.get('confidence')}")
            return result
        except Exception as e:
            log.error(f"[IntentClassifier] 分类失败: {e}")
            return {"intent": "chat", "confidence": 0.5, "reasoning": f"fallback: {str(e)}"}


intent_classifier = IntentClassifier()
