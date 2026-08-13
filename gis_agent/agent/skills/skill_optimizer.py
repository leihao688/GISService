"""
Skill 性能监控和优化器
"""
import json
import time
from typing import Dict, List
from agent.skills.skill_registry import skill_registry
from utils.logger_tool import get_logger

log = get_logger(__name__)


class SkillOptimizer:
    def __init__(self):
        self.performance_log = []

    def log_performance(self, skill_name: str, query: str,
                        execution_time: float, success: bool,
                        user_feedback: str = None):
        record = {
            "timestamp": time.time(),
            "skill_name": skill_name,
            "query": query[:100],
            "execution_time": execution_time,
            "success": success,
            "user_feedback": user_feedback,
        }
        self.performance_log.append(record)

        skill = skill_registry.get_skill(skill_name)
        if skill:
            skill.record_usage(success)

        log.info(f"[SkillOptimizer] {skill_name}: 耗时={execution_time:.2f}s, 成功={success}")

    def get_performance_report(self) -> Dict:
        stats = skill_registry.get_skill_stats()
        return {
            "skill_statistics": stats,
            "recent_performances": self.performance_log[-20:],
            "recommendations": self._generate_recommendations(stats),
        }

    @staticmethod
    def _generate_recommendations(stats: Dict) -> List[str]:
        recommendations = []
        for name, s in stats.items():
            if s["success_rate"] < 0.7 and s["match_count"] > 10:
                recommendations.append(f"⚠️ '{name}' 成功率较低 ({s['success_rate']:.1%})，建议检查提示词或工具")
            if s["match_count"] > 50 and s["success_rate"] < 0.9:
                recommendations.append(f"💡 '{name}' 使用频繁但仍有优化空间")
        return recommendations


skill_optimizer = SkillOptimizer()
