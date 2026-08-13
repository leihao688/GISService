"""
Skill 内置动作（确定性能力包）

这是一个「真 skill」区别于「纯 prompt」的核心：
- prompt 只能告诉 LLM 该怎么做（靠模型临场发挥，不可靠）；
- skill 还能把**确定性的流程 / 规则固化成代码**，作为该角色专属的 Tool 直接提供给 Agent。

每个 action 是一个工厂函数 build(tool_map) -> BaseTool：
- tool_map: 名称 -> 真实 MCP 工具对象（由 loader 注入）；
- action 内部可以**确定性地编排**这些底层工具（固定顺序、固定融合、固定校验）；
- 返回的 BaseTool 会被 loader 挂到对应 Skill 上，单 Agent / 多 Agent 两种模式自动可用。

注册的 action 名在 SKILL.md 的 `actions:` 字段里引用。
"""
import json
from typing import Callable, Dict

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field


# ============ 知识：确定性 KG→RAG 融合检索 ============
class _KnowledgeQueryInput(BaseModel):
    query: str = Field(..., description="需要检索的土壤学知识问题")


def _build_knowledge_query(tool_map: Dict) -> StructuredTool:
    kg = tool_map.get("kg_search")
    rag = tool_map.get("rag_search")

    async def _run(query: str) -> str:
        # 确定性顺序：先知识图谱（实体关系），再向量库（事实片段）
        kg_text = (await kg.ainvoke({"query": query})) if kg else "（KG 检索不可用）"
        rag_text = (await rag.ainvoke({"query": query})) if rag else "（RAG 检索不可用）"
        return (
            "【知识图谱(KG)实体关系】\n" + str(kg_text) + "\n\n"
            "【向量库(RAG)事实片段】\n" + str(rag_text) + "\n\n"
            "（本内容由 skill 内置确定性流程 KG→RAG 融合生成；"
            "请仅基于以上内容作答，无来源支撑的结论须注明「暂无知识库依据」）"
        )

    return StructuredTool.from_function(
        name="knowledge_query",
        description="skill 内置确定性知识检索：固定 KG→RAG 顺序融合并附来源标注。"
                    "知识类问题优先用本工具，而非单独调 rag_search / kg_search。",
        coroutine=_run,
        args_schema=_KnowledgeQueryInput,
    )


# ============ 数据：全量统计 + 一致性校验（禁止抽样） ============
class _RobustStatsInput(BaseModel):
    stat_type: str = Field(
        ...,
        description="统计维度: soilType/soilSubtype/landType/province/city/"
                    "ph/organicMatter/totalNitrogen/climateZone/landform/slope/irrigation",
    )





# ============ 空间：确定性工具选择器（提醒保留 [MAP_ACTION]） ============
class _SpatialGuideInput(BaseModel):
    request: str = Field(..., description="用户的空间分析请求原文")


def _build_spatial_guide(tool_map: Dict) -> StructuredTool:
    async def _run(request: str) -> str:
        r = request
        if "适宜" in r or "种茶" in r:
            return ("应使用 suitability_analysis：返回茶树适宜性分级、平均适宜分、平均pH；"
                    "最终回复末尾须原样保留工具返回的 [MAP_ACTION] 标记。")
        if "缓冲" in r:
            if "坐标" in r or "经纬度" in r:
                return ("应使用 buffer_analysis_by_coord(lng, lat, distance)：需经纬度与半径(米)；"
                        "若用户未给，主动询问。保留 [MAP_ACTION]。")
            return ("应使用 buffer_analysis_by_plot(plot_id, distance)：需地块ID；保留 [MAP_ACTION]。")
        if "叠加" in r or "相交" in r or "合并" in r:
            return ("应使用 overlay_analysis(wkt, operation)：需 WKT 多边形与 operation(intersect/union)；"
                    "若用户未给 WKT，主动询问。保留 [MAP_ACTION]。")
        return "未匹配到明确空间工具，请根据请求补充坐标/WKT 等参数后选择上述工具之一。"

    return StructuredTool.from_function(
        name="spatial_param_guide",
        description="skill 内置确定性空间工具选择器：根据请求原文返回应调用的 GIS 工具与必需参数，"
                    "并提醒保留 [MAP_ACTION] 地图标记。",
        coroutine=_run,
        args_schema=_SpatialGuideInput,
    )


# 注册表：SKILL.md 的 actions 字段引用这里的名字
ACTION_BUILDERS: Dict[str, Callable[[Dict], StructuredTool]] = {
    "knowledge_query": _build_knowledge_query,
    "spatial_param_guide": _build_spatial_guide,
}
