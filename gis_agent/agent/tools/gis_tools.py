"""
GIS MCP 工具注册 —— 使用 FastMCP 将所有 GIS 工具暴露为 MCP Server
Agent 通过 MCP 协议调用这些工具
"""
import os
import json
import asyncio
import httpx
from fastmcp import FastMCP
from dotenv import load_dotenv

from utils.logger_tool import get_logger
from config import _resolve_gis_api_base

load_dotenv()
log = get_logger(__name__)

# WSL 中自动把 localhost 替换为 Windows 网关 IP，避免 WSL→Windows localhost 转发失效
GIS_API_BASE = _resolve_gis_api_base("http://localhost:8081")
log.info(f"[gis_tools] GIS_API_BASE = {GIS_API_BASE}")

# ========== FastMCP 实例 ==========
mcp = FastMCP(name="gis_soil_service")


# ========== 通用 HTTP 请求 ==========

async def _api_post(path: str, body: dict = None) -> dict:
    """通用 POST 请求"""
    headers = {"Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{GIS_API_BASE}{path}", json=body or {}, headers=headers)
        resp.raise_for_status()
        return resp.json()


async def _api_get(path: str) -> dict:
    """通用 GET 请求"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(f"{GIS_API_BASE}{path}")
        resp.raise_for_status()
        return resp.json()


async def _api_post_q(path: str, params: dict = None) -> dict:
    """通用 POST 请求（带 query 参数、无 body），用于分析类接口"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{GIS_API_BASE}{path}", params=params or {})
        resp.raise_for_status()
        return resp.json()


# ========== MCP 工具注册 ==========

@mcp.tool(
    description="查询土壤地块数据。按地块编号、名称、土壤类型、行政区划、pH范围等条件筛选。"
                "plot_code: 地块编号(模糊搜索)；plot_name: 地块名称(模糊搜索)；"
                "soil_type: 土壤类型(红壤/黄壤/黑钙土/褐土/潮土/棕壤)；"
                "admin_code: 行政区划代码；ph_min: pH最小值；ph_max: pH最大值；"
                "page: 页码(默认1)；size: 每页条数(默认10)")
async def query_soil(
    plot_code: str = None,
    plot_name: str = None,
    soil_type: str = None,
    admin_code: str = None,
    ph_min: float = None,
    ph_max: float = None,
    page: int = 1,
    size: int = 10,
) -> str:
    body = {
        "plotCode": plot_code or "",
        "plotName": plot_name or "",
        "soilType": soil_type or "",
        "adminCode": admin_code or "",
        "phMin": ph_min,
        "phMax": ph_max,
        "page": page,
        "size": size,
    }
    body = {k: v for k, v in body.items() if v is not None}

    try:
        data = await _api_post("/api/soil/survey/query", body)
        if data.get("code") == 200:
            page_data = data.get("data", {}).get("page", data.get("data", {}))
            records = page_data.get("records", [])
            total = page_data.get("total", 0)
            summary = []
            for r in records:
                summary.append({
                    "地块编号": r.get("gid"),
                    "省": r.get("provinceName"),
                    "市": r.get("cityName"),
                    "县": r.get("countyName"),
                    "土类": r.get("provinceSoilGroup"),
                    "亚类": r.get("provinceSoilSubgroup"),
                    "pH值": r.get("ph2016"),
                    "有机质(g/kg)": r.get("organicMatter"),
                    "面积": r.get("fArea"),
                    "经度": r.get("centerLng"),
                    "纬度": r.get("centerLat"),
                })
            result = {"总记录数": total, "当前页": page, "数据": summary}
            return json.dumps(result, ensure_ascii=False)
        return json.dumps({"error": data.get("message", "查询失败")}, ensure_ascii=False)
    except Exception as e:
        log.error(f"query_soil 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="获取系统总览数据：总地块数、总面积、各土壤类型分布。适用于用户问'总体情况'、'有多少地块'等概览性问题。")
async def get_overview() -> str:
    try:
        data = await _api_get("/api/soil/survey/dashboard")
        if data.get("code") == 200:
            d = data.get("data", {})
            summary = {
                "总图斑数": d.get("totalCount", 0),
                "总面积": d.get("totalArea", 0),
                "省份数": d.get("provinceCount", 0),
                "城市数": d.get("cityCount", 0),
                "区县数": d.get("countyCount", 0),
                "土类数": d.get("soilGroupCount", 0),
                "亚类数": d.get("soilSubgroupCount", 0),
                "平均pH": d.get("avgPh", 0),
                "平均有机质": d.get("avgOrganicMatter", 0),
                "平均全氮": d.get("avgTotalNitrogen", 0),
                "平均有效磷": d.get("avgAvailablePhosphorus", 0),
                "平均速效钾": d.get("avgAvailablePotassium", 0),
            }
            return json.dumps(summary, ensure_ascii=False)
        return json.dumps({"error": data.get("message")}, ensure_ascii=False)
    except Exception as e:
        log.error(f"get_overview 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="按维度统计土壤数据。stat_type可选: soilType(按土壤类型)、admin(按行政区划)、ph(按pH等级)、organicMatter(按有机质含量)。"
                "适用于用户问'各区土壤分布'、'pH分级统计'等分类统计问题。")
async def get_statistics(stat_type: str) -> str:
    type_map = {
        "soilType": "soil-group",
        "soilSubtype": "soil-subgroup",
        "landType": "land-type",
        "province": "province",
        "city": "city",
        "ph": "ph",
        "organicMatter": "organic-matter",
        "totalNitrogen": "total-nitrogen",
        "climateZone": "climate-zone",
        "landform": "landform",
        "slope": "slope",
        "irrigation": "irrigation",
    }
    path_type = type_map.get(stat_type, stat_type)

    try:
        data = await _api_get(f"/api/soil/survey/stat/{path_type}")
        if data.get("code") == 200:
            stats = data.get("data", [])
            summary = []
            for s in stats:
                summary.append({
                    "类别": s.get("label"),
                    "数量": s.get("count"),
                    "总面积": s.get("totalArea"),
                })
            return json.dumps(summary, ensure_ascii=False)
        return json.dumps({"error": data.get("message")}, ensure_ascii=False)
    except Exception as e:
        log.error(f"get_statistics 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="土壤酸化分析。指定pH阈值和可选的地理范围(拉框坐标)来识别酸化严重区域。"
                "ph_threshold: pH阈值(低于此值为酸化，默认5.5)；"
                "min_lng/max_lng/min_lat/max_lat: 可选，拉框坐标范围。"
                "适用于用户问'酸化严重地区'、'pH低于X的地块'等问题。")
async def acid_analysis(
    ph_threshold: float = 5.5,
    min_lng: float = None,
    max_lng: float = None,
    min_lat: float = None,
    max_lat: float = None,
) -> str:
    params = f"phThreshold={ph_threshold}"
    if all(v is not None for v in [min_lng, max_lng, min_lat, max_lat]):
        params += f"&minLng={min_lng}&maxLng={max_lng}&minLat={min_lat}&maxLat={max_lat}"

    try:
        data = await _api_get(f"/api/soil/survey/stat/acid?{params}")
        if data.get("code") == 200:
            stats = data.get("data", [])
            total_count = sum(int(s.get("count", 0)) for s in stats)
            total_area = sum(float(s.get("totalArea", 0)) for s in stats)

            result = {
                "pH阈值": ph_threshold,
                "酸化土类数": len(stats),
                "酸化图斑总数": total_count,
                "酸化总面积": round(total_area, 2),
                "明细": [
                    {
                        "地区": s.get("label"),
                        "酸化图斑数": s.get("count"),
                        "酸化面积": s.get("totalArea"),
                    }
                    for s in stats
                ],
            }
            return json.dumps(result, ensure_ascii=False)
        return json.dumps({"error": data.get("message")}, ensure_ascii=False)
    except Exception as e:
        log.error(f"acid_analysis 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="计算酸性土壤占总面积的比例。ph_threshold: pH阈值(低于此值为酸性，默认5.5)。"
                "适用于用户问'酸性土壤占多少'、'酸化比例'、'酸性土地占比'等问题。")
async def acid_ratio(ph_threshold: float = 5.5) -> str:
    try:
        overview_str = await get_overview()
        overview = json.loads(overview_str)
        total_area = float(overview.get("总面积", 0))

        acid_str = await acid_analysis(ph_threshold=ph_threshold)
        acid = json.loads(acid_str)
        acid_area = float(acid.get("酸化总面积", 0))

        if total_area > 0:
            ratio = acid_area / total_area
            result = {
                "pH阈值": ph_threshold,
                "酸性土壤面积": acid_area,
                "总面积": total_area,
                "酸性土壤占比": f"{ratio * 100:.2f}%",
                "酸性土壤图斑数": acid.get("酸化图斑总数", 0),
            }
        else:
            result = {"error": "无法获取总面积，无法计算比例"}
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        log.error(f"acid_ratio 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="多地区土壤数据对比分析。指定对比字段和地区列表，返回各地区的指标对比。"
                "field: 对比字段(ph有机质/area面积)；regions: 地区列表(如['朝阳区','海淀区'])。"
                "适用于用户问'比较A区和B区的pH'、'各区有机质对比'等。")
async def compare_regions(field: str, regions: list) -> str:
    results = {}
    for region in regions:
        body = {"cityName": region, "page": 1, "size": 100}
        try:
            data = await _api_post("/api/soil/survey/query", body)
            if data.get("code") == 200:
                records = data.get("data", {}).get("page", {}).get("records", [])
                if field == "ph":
                    values = [float(r.get("ph2016", 0)) for r in records if r.get("ph2016")]
                    avg = sum(values) / len(values) if values else 0
                    results[region] = f"平均pH: {avg:.2f}，样本数: {len(values)}"
                elif field == "organicMatter":
                    values = [float(r.get("organicMatter", 0)) for r in records if r.get("organicMatter")]
                    avg = sum(values) / len(values) if values else 0
                    results[region] = f"平均有机质: {avg:.1f} g/kg，样本数: {len(values)}"
                elif field == "area":
                    values = [float(r.get("fArea", 0) or r.get("adjustedArea2016", 0) or r.get("unitArea", 0)) for r in records]
                    total = sum(values)
                    results[region] = f"总面积: {total:.1f}，图斑数: {len(values)}"
                else:
                    results[region] = f"不支持的对比字段: {field}"
        except Exception as e:
            results[region] = f"查询失败: {str(e)}"

    return json.dumps(results, ensure_ascii=False)


@mcp.tool(
    description="从土壤学知识库检索专业知识。query: 需要检索的知识问题。"
                "适用于用户问'什么是土壤酸化'、'如何改良酸性土壤'、'有机质有什么作用'等知识类问题。"
                "（注：已与 KG 合并为 fused_knowledge_search，知识类问题建议优先用融合工具）")
async def rag_search(query: str) -> str:
    try:
        from rag.Rag_service import RagService
        rag = RagService()
        result = await rag.aget_summary(query)
        return result
    except Exception as e:
        log.error(f"rag_search 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="从 cognee 知识图谱检索（实体-关系图补全）。"
                "适用于需要跨文档实体关联、关系/因果推理的问题，例如"
                "'土壤酸化与有机质之间有什么关系'、'某治理模式的因果链条是什么'。"
                "（注：已与 RAG 合并为 fused_knowledge_search，知识类问题建议优先用融合工具）")
async def kg_search(query: str) -> str:
    try:
        from kg.knowledge_graph import KnowledgeGraphService
        svc = KnowledgeGraphService()
        result = await svc.search_graph(query)
        return result
    except Exception as e:
        log.error(f"kg_search 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ========== 融合检索：RAG + KG 三路融合的核心入口 ==========
@mcp.tool(
    name="fused_knowledge_search",
    description=(
        "融合检索：一次性同时调用「向量语义检索(RAG)」和「实体关系图谱(KG)」，"
        "把『事实片段』与『实体关系/因果/对比』两类结果合并返回，覆盖更全面。"
        "适用于一切知识类问题：概念解释（'什么是土壤酸化'）、因果推理"
        "（'土壤酸化与有机质的关系'）、对比（'土地复垦与土地整理区别'）、"
        "治理措施（'如何改良酸性土壤'）、地域模式（'福建有哪些治理模式'）。"
        "★ 知识类问题优先用本工具，而不是单独调 rag_search 或 kg_search。"
    ),
)
async def fused_knowledge_search(query: str) -> str:
    """并行跑 RAG 与 KG，把两类结果拼成一段 context 返回给主 Agent。

    这样能保证图谱结果一定进入回答的上下文，实现 KG + ChromaDB 的融合。
    """
    try:
        rag_result, kg_result = await asyncio.gather(
            rag_search(query),
            kg_search(query),
            return_exceptions=True,
        )
        rag_text = (
            rag_result if isinstance(rag_result, str)
            else f"（RAG 检索异常: {rag_result}）"
        )
        kg_text = (
            kg_result if isinstance(kg_result, str)
            else f"（KG 检索异常: {kg_result}）"
        )
        return (
            "【向量语义检索(RAG)结果】\n" + rag_text + "\n\n"
            "【实体关系图谱(KG)结果】\n" + kg_text
        )
    except Exception as e:
        log.error(f"fused_knowledge_search 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ========== 直接调用别名（供 MainAgent 等内部使用） ==========
# MCP 工具函数可以被直接 await 调用，这里提供语义清晰的别名

query_soil_data = query_soil       # 地块查询
get_dashboard = get_overview       # 系统概览
get_statistics_data = get_statistics  # 统计
get_acid_analysis = acid_analysis  # 酸化分析
get_acid_ratio = acid_ratio        # 酸性土壤占比
compare_regions_data = compare_regions  # 地区对比
rag_search_data = rag_search       # RAG 检索
kg_search_data = kg_search         # 知识图谱检索
fused_knowledge_search_data = fused_knowledge_search  # 融合检索(RAG+KG)


# ========== 空间分析工具（直接打后端 analysis 接口，permitAll 免鉴权） ==========
# 注意：这些接口返回里含 WKT/GeoJSON 几何，Agent 用不上且会爆 token，
# 因此工具统一丢弃几何字段，只返回文字友好的统计摘要。

@mcp.tool(
    description="土壤适宜性评价（茶树/茶叶）。对全部图斑计算茶树种植适宜性评分(0-100)，"
                "并按区域内相对排名分为一~四等。返回总图斑数、平均适宜分、平均pH、各等级数量。"
                "适用于用户问'哪里适合种茶'、'茶树适宜性评价'、'土壤适宜性'等。")
async def suitability_analysis() -> str:
    try:
        log.info("[tool] suitability_analysis 调用后端 /api/soil/survey/analysis/suitability")
        data = await _api_post_q("/api/soil/survey/analysis/suitability")
        if data.get("code") != 200:
            return json.dumps({"error": data.get("message", "评价失败")}, ensure_ascii=False)
        d = data.get("data", {})
        # 丢弃巨大的 polygons 几何，仅保留统计摘要
        summary = {
            "评价作物": d.get("evalCrop"),
            "总图斑数": d.get("total"),
            "平均适宜分": d.get("avgScore"),
            "平均pH": d.get("avgPh"),
            "各等级数量": d.get("gradeMeta"),
        }
        text = json.dumps(summary, ensure_ascii=False)
        text += "\n[MAP_ACTION]" + json.dumps({"type": "call", "function": "drawSuitability"}, ensure_ascii=False) + "[/MAP_ACTION]"
        return text
    except Exception as e:
        log.error(f"suitability_analysis 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="缓冲区分析（按经纬度点）。以指定经纬度为中心、distance米为半径生成圆形缓冲区，"
                "查询缓冲区内包含的土壤图斑及其相交面积。返回缓冲区面积、相交总面积、图斑数、图斑列表。"
                "适用于用户问'某点附近有哪些地块'、'以某坐标为中心X米内的情况'。")
async def buffer_analysis_by_coord(lng: float, lat: float, distance: float = 1000.0) -> str:
    try:
        log.info(f"[tool] buffer_analysis_by_coord 调用后端 lng={lng}, lat={lat}, distance={distance}")
        data = await _api_post_q(
            "/api/soil/survey/analysis/plots-in-buffer",
            {"lng": lng, "lat": lat, "distance": distance},
        )
        if data.get("code") != 200:
            return json.dumps({"error": data.get("message", "缓冲分析失败")}, ensure_ascii=False)
        d = data.get("data", {})
        plots = d.get("plots", []) or []
        # 丢弃几何字段，仅保留文字摘要（最多 50 条，避免过长）
        drop_keys = {"geometry", "geom", "wkt", "shape", "the_geom"}
        plot_summary = [
            {k: v for k, v in p.items() if k not in drop_keys}
            for p in plots[:50]
        ]
        result = {
            "缓冲区面积(平方米)": round(float(d.get("bufferArea", 0) or 0), 2),
            "相交总面积(平方米)": round(float(d.get("totalIntersectionArea", 0) or 0), 2),
            "图斑数": d.get("plotCount"),
            "图斑列表": plot_summary,
        }
        text = json.dumps(result, ensure_ascii=False)
        text += "\n[MAP_ACTION]" + json.dumps({"type": "call", "function": "drawBufferByCoord", "args": {"lng": lng, "lat": lat, "distance": distance}}, ensure_ascii=False) + "[/MAP_ACTION]"
        return text
    except Exception as e:
        log.error(f"buffer_analysis_by_coord 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="缓冲区分析（按地块ID）。对某地块做distance米缓冲区，返回该地块名称、缓冲距离、"
                "地块关键属性。适用于用户说'对地块XXX做缓冲分析'。")
async def buffer_analysis_by_plot(plot_id: int, distance: float = 1000.0) -> str:
    try:
        log.info(f"[tool] buffer_analysis_by_plot 调用后端 plotId={plot_id}, distance={distance}")
        data = await _api_post_q(
            "/api/soil/survey/analysis/buffer",
            {"plotId": plot_id, "distance": distance},
        )
        if data.get("code") != 200:
            return json.dumps({"error": data.get("message", "缓冲分析失败")}, ensure_ascii=False)
        d = data.get("data", {})
        # 去掉巨大的几何 WKT
        clean = {k: v for k, v in d.items()
                 if k not in ("bufferGeometryWKT", "geometry", "geom", "wkt", "the_geom")}
        text = json.dumps(clean, ensure_ascii=False)
        text += "\n[MAP_ACTION]" + json.dumps({"type": "call", "function": "drawBufferByPlot", "args": {"plotId": plot_id, "distance": distance}}, ensure_ascii=False) + "[/MAP_ACTION]"
        return text
    except Exception as e:
        log.error(f"buffer_analysis_by_plot 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool(
    description="多边形叠加分析。给定WKT多边形和operation(intersect相交裁剪 / union合并)，"
                "返回操作类型、相交/合并后的图斑数、总面积(平方米)。适用于用户问'这块区域和土壤图叠加后的情况'。"
                "需要用户提供WKT格式的多边形坐标。")
async def overlay_analysis(wkt: str, operation: str = "intersect") -> str:
    try:
        log.info(f"[tool] overlay_analysis 调用后端 operation={operation}, wkt长度={len(wkt)}")
        data = await _api_post_q(
            "/api/soil/survey/analysis/overlay",
            {"wkt": wkt, "operation": operation},
        )
        if data.get("code") != 200:
            return json.dumps({"error": data.get("message", "叠加分析失败")}, ensure_ascii=False)
        d = data.get("data", {})
        result = {
            "操作类型": d.get("operation"),
            "图斑数": d.get("plotCount"),
            "总面积(平方米)": round(float(d.get("totalArea", 0) or 0), 2)
            if d.get("totalArea") is not None else None,
        }
        text = json.dumps(result, ensure_ascii=False)
        text += "\n[MAP_ACTION]" + json.dumps({"type": "call", "function": "drawOverlay", "args": {"wkt": wkt, "operation": operation}}, ensure_ascii=False) + "[/MAP_ACTION]"
        return text
    except Exception as e:
        log.error(f"overlay_analysis 失败: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# 分析工具的直接调用别名
suitability_analysis_data = suitability_analysis
buffer_analysis_coord_data = buffer_analysis_by_coord
buffer_analysis_plot_data = buffer_analysis_by_plot
overlay_analysis_data = overlay_analysis
