"""
Skill 注册中心 - 定义各种独立技能
每个 Skill = 专属提示词 + 专属工具集 + 触发条件
"""
import time
from typing import List, Optional, Dict
from langchain_core.tools import BaseTool

from utils.logger_tool import get_logger

log = get_logger(__name__)


class Skill:
    """独立技能单元"""

    def __init__(
        self,
        name: str,
        triggers: List[str],
        prompt: str,
        tools: List[BaseTool],
        description: str = "",
        priority: int = 0,
        examples: List[str] = None,
        actions: List[BaseTool] = None,
    ):
        self.name = name
        self.triggers = triggers
        self.prompt = prompt
        self.tools = tools
        self.description = description
        self.priority = priority
        self.examples = examples or []
        # 内置动作（确定性能力包）：skill 专属的可执行工具，区别于纯 prompt 的关键
        self.actions = actions or []
        self.match_count = 0
        self.success_count = 0
        self.last_used = None

    def match(self, query: str) -> bool:
        """关键词匹配"""
        query_lower = query.lower().strip()
        negative_words = ["不想", "不要", "别"]
        if any(neg in query_lower for neg in negative_words):
            return False
        return any(trigger.lower() in query_lower for trigger in self.triggers)

    def record_usage(self, success: bool = True):
        self.match_count += 1
        if success:
            self.success_count += 1
        self.last_used = time.time()

    def get_success_rate(self) -> float:
        if self.match_count == 0:
            return 0.0
        return self.success_count / self.match_count

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "examples": self.examples[:3],
        }


class SkillRegistry:
    """Skill 注册中心 - 单例"""

    _instance = None
    _skills = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def register(self, skill: Skill):
        self._skills[skill.name] = skill
        log.info(f"[SkillRegistry] 注册: {skill.name} - {skill.description}")

    def get_skill(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def match_skill(self, query: str) -> Optional[Skill]:
        """关键词匹配"""
        matched = [s for s in self._skills.values() if s.match(query)]
        if not matched:
            return None
        matched.sort(key=lambda s: s.priority, reverse=True)
        return matched[0]

    def get_all_skills(self) -> dict:
        return self._skills.copy()

    async def smart_match_skill(self, query: str, intent_classifier) -> Optional[Skill]:
        """智能匹配：关键词 + LLM 意图识别"""
        traditional_match = self.match_skill(query)

        available_skills = {
            name: skill.description
            for name, skill in self._skills.items()
        }

        try:
            intent_result = await intent_classifier.classify(query, available_skills)
            intent_name = intent_result.get("intent")
            confidence = intent_result.get("confidence", 0)
        except Exception as e:
            log.warning(f"[SkillRegistry] LLM 意图分类失败: {e}")
            return traditional_match

        llm_match = self._skills.get(intent_name)

        if traditional_match and llm_match:
            if traditional_match.name == llm_match.name:
                return traditional_match
            elif confidence > 0.8:
                return llm_match
            else:
                return traditional_match
        elif llm_match and confidence > 0.7:
            return llm_match
        elif traditional_match:
            return traditional_match
        else:
            return None

    def get_skill_stats(self) -> Dict:
        return {
            name: {
                "match_count": s.match_count,
                "success_count": s.success_count,
                "success_rate": s.get_success_rate(),
                "last_used": s.last_used,
            }
            for name, s in self._skills.items()
        }


skill_registry = SkillRegistry()
