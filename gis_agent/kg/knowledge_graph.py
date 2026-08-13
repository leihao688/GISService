"""知识图谱服务：基于 cognee 构建与查询实体关系图谱。

与现有 ChromaDB 向量库的关系（很重要）：
- ChromaDB（rag/Vector_Store.py）：做「语义相似块」检索，适合「哪段文字最相关」。
- cognee 知识图谱：把文档抽成「实体 + 关系」存成图，适合
    「A 和 B 有什么关系？」「某实体的上下游/成因/影响是什么？」这类跨文档推理。
两者互补，本服务把 cognee 作为一种新的检索能力暴露给 Agent。

cognee 新旧两套 API 兼容说明：
- 旧（教程文档常用）：cognee.add / cognee.cognify / cognee.search(SearchType.*)
- 新（v1+）：cognee.remember / cognee.recall
下方方法做了兼容兜底，安装到哪个版本都能跑。
"""
import asyncio
import os
from typing import Optional

from utils.logger_tool import get_logger
from kg.cognee_config import configure_cognee
from utils.path_handle import get_project_root

logger = get_logger(__name__)

# cognee 抽出的关系类型 → 中文释义，让图谱对人类可读
REL_CN = {
    "contains": "包含",
    "contains_in": "包含于",
    "defined": "被定义为",
    "related_to": "相关",
    "contrasted_with": "与…对比",
    "part_of": "属于",
    "has_part": "包含部分",
    "causes": "导致",
    "caused_by": "由…导致",
    "leads_to": "引发",
    "associated_with": "关联",
    "refers_to": "引用",
    "instance_of": "是…的实例",
    "subclass_of": "是…的子类",
    "synonymous_with": "等同于",
    # 以下为实际图谱中出现的扩展关系（cognee 的关系名是 LLM 现编的开放集合）
    "updated_on": "更新于",
    "hosts": "承载",
    "has_characteristic": "具有特征",
    "composed_of": "由…组成",
    "proposed_principles_for": "提出…原则",
    "includes_method": "包含方法",
    "breaks_up": "破除",
    "defines": "定义",
    "proposed": "提出",
    "forms": "形成",
    "produces": "产生",
    "has_fertility_characteristics": "具有肥力特征",
    "is_ideal_for": "是…的理想",
    "favorable_for": "有利于",
    "promotes": "促进",
    "benefits": "有利于",
    "most_available_at": "在…最有效",
    "exceeds_capacity_of": "超出…能力",
    "mitigates": "缓解",
    "decreases": "降低",
    "induces": "引发",
    "raises_awareness_for": "提升对…关注",
    "improves": "改善",
    "supports": "支撑",
    "increases": "增加",
    "method_of": "是…的方法",
    "belongs_to": "属于",
    "follows_standard": "遵循标准",
    "amends": "改良",
    "has_reference_value": "具参考值",
    "listed_in": "列入",
    "influenced_by": "受…影响",
    "differs_from": "不同于",
    "ameliorates": "改善",
    "optimizes_effectiveness_of": "优化…效果",
    "involves_selecting": "涉及选择",
    "uses": "使用",
    "combines_with": "与…结合",
    "breaks": "打破",
    "contains_high": "富含",
    "is_optimal_for": "最适于",
    "replaces": "替代",
    "replaces_standard": "替代标准",
    "implemented_on": "实施于",
    "published_standard": "发布标准",
    "authored": "编著",
    "published": "出版",
    "affiliated_with": "隶属于",
    "regulates_risk_of": "管控…风险",
    "has_soil_type": "有土类",
    "contains_region": "包含区域",
    "has_main_soil_type": "主要土类为",
    "susceptible_to": "易受…影响",
    "applied_in": "应用于",
    "applies_material": "施用材料",
    "includes_material": "含材料",
    "includes_plant": "含植物",
    "involves_rotation": "涉及轮作",
    "located_in": "位于",
    "includes_action": "含措施",
    "uses_plant": "用植物",
    "includes_structure": "含工程",
    "addresses": "针对",
    "measures_indicator": "衡量指标",
    "has_model": "有模式",
    "relies_on": "依赖",
}


class KnowledgeGraphService:
    def __init__(self):
        self._cfg = configure_cognee()
        self.dataset_name = self._cfg["dataset_name"]

    # ---------------- 构建 ----------------
    async def build_from_directory(self, directory: str) -> str:
        """把目录下所有知识文件加入图谱并 cognify（首次建图用这个）。

        注意：cognee 会递归扫描整个目录，直接喂目录会把 ChromaDB 的
        data/chroma_db/chroma.sqlite3（.sqlite3 无加载器）也拖进来导致报错。
        这里改为：只收集受支持的文档类型，并跳过 chroma_db 内部存储目录
        与 md5_store.txt 等辅助文件，再逐个文件加入。
        """
        import cognee

        dir_path = self._resolve(directory)
        files = self._collect_documents(dir_path)
        if not files:
            logger.warning(f"[kg] 在 {dir_path} 下未找到可入库的知识文件")
            return "未找到可入库的知识文件。"
        logger.info(f"[kg] 开始构建知识图谱: {dir_path}，共 {len(files)} 个文件")
        # 重建数据目录：reset() 的 prune_data() 会删掉 .data_storage，而 cognee.add()
        # 不会自动重建，导致后续读取副本时 FileNotFoundError。这里先确保目录存在。
        os.makedirs(self._cfg["data_root_directory"], exist_ok=True)
        # 以「文本字符串」方式加入：cognee.add(文件路径) 在 1.4 下未能把内容落盘到
        # .data_storage（导致 cognify 读 text_<hash>.txt 时报 FileNotFoundError），
        # 改为读取文本直接传字符串，cognee 会可靠地存成 text_<hash>.txt。
        text_exts = {".md", ".txt", ".csv", ".json", ".yaml", ".yml",
                     ".log", ".html", ".xml"}
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in text_exts:
                with open(f, "r", encoding="utf-8") as fh:
                    await self._add(fh.read())
            else:
                await self._add(f)
        await self._cognify()
        logger.info("[kg] 知识图谱构建完成")
        return f"知识图谱构建完成（数据集: {self.dataset_name}，共 {len(files)} 个文件）"

    def _collect_documents(self, directory: str) -> list:
        """递归收集可入库的文档路径，跳过内部存储目录与辅助文件。"""
        # cognee 支持的文档扩展名（取自其加载器白名单）
        supported = {
            ".md", ".txt", ".pdf", ".csv", ".json", ".html", ".xml",
            ".yaml", ".yml", ".log",
        }
        skip_dirs = {"chroma_db"}          # ChromaDB 持久化目录，不是知识
        skip_files = {"md5_store.txt"}      # 哈希记录，不是知识
        files = []
        for root, dirs, names in os.walk(directory):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for n in names:
                if n in skip_files:
                    continue
                if os.path.splitext(n)[1].lower() in supported:
                    files.append(os.path.join(root, n))
        return sorted(files)

    async def add_text(self, text: str, dataset_name: Optional[str] = None) -> str:
        """追加一段文本并增量 cognify（适合运行时动态补充知识）"""
        import cognee

        ds = dataset_name or self.dataset_name
        await self._add(text, ds)
        await self._cognify(ds)
        return f"已向数据集 {ds} 增量添加文本并完成 cognify"

    # ---------------- 查询 ----------------
    async def search_graph(self, query: str, top_k: int = 15) -> str:
        """图补全问答（默认、最强）：基于实体关系图推理后返回答案片段"""
        st = self._search_type("GRAPH_COMPLETION")
        results = await self._search(query, st, top_k)
        return self._format(results, query)

    async def search_chunks(self, query: str, top_k: int = 5) -> str:
        """仅返回最相关的原文分块（不依赖图推理）"""
        st = self._search_type("CHUNKS")
        results = await self._search(query, st, top_k)
        return self._format(results, query)

    async def search_insights(self, query: str, top_k: int = 5) -> str:
        """返回从图谱中提炼的洞察/总结"""
        st = self._search_type("INSIGHTS")
        results = await self._search(query, st, top_k)
        return self._format(results, query)

    # ---------------- 维护 ----------------
    async def reset(self) -> str:
        """清空知识图谱（谨慎使用，会删除图与向量数据）"""
        import cognee

        try:
            await cognee.prune.prune_data()
            await cognee.prune.prune_system()
        except Exception as e:  # 不同版本 prune 接口略有差异，best-effort
            logger.warning(f"[kg] prune 接口异常（可忽略）: {e}")
        # prune_data() 会删掉 .data_storage 目录，但 cognee.add() 不会自动重建；
        # 这里立即重建，保证紧随其后的 build_from_directory / add_text 能正常写入。
        os.makedirs(self._cfg["data_root_directory"], exist_ok=True)
        return "知识图谱已请求清空（若未生效可手动删除 .cognee_system / .data_storage 目录）"

    # ---------------- 自检 / 可视化 ----------------
    @staticmethod
    def _node_name(node) -> str:
        """从节点里挑一个能代表它的字段来显示（name / 文档名 / 截断的 text / 标签）。"""
        if hasattr(node, "get"):
            name = node.get("name") or node.get("document_name") or node.get("title")
            if name:
                return str(name)
            text = node.get("text")
            if text:
                # 文档块没有 name，用截断的 text 当显示名
                t = str(text).replace("\n", " ")[:40]
                return f"{t}…" if len(str(text)) > 40 else t
        labels = ":".join(node.labels) if hasattr(node, "labels") else ""
        return f"<{labels or 'node'}>"

    @staticmethod
    def _node_desc(node) -> str:
        """取节点描述（实体才有），没有则返回空串。"""
        if hasattr(node, "get"):
            d = node.get("description")
            if d:
                return str(d)
        return ""

    def inspect_graph(self, sample_limit: int = 30) -> str:
        """直连 Neo4j，把图谱的「标签分布 / 关系分布 / 实体样例 / 关系三元组」打出来，
        用来人工检查 cognee 到底抽了什么、实体之间怎么连的。
        注意：cognee 把连接信息放在 yaml 里，self._cfg 只有运行参数，
        所以这里重新读一次 yaml 拿 Neo4j 连接。
        """
        from kg.cognee_config import load_cognee_yaml
        from neo4j import GraphDatabase

        cfg = load_cognee_yaml()
        url = cfg["graph_database_url"]
        user = cfg["graph_database_username"]
        pwd = cfg["graph_database_password"]
        driver = GraphDatabase.driver(url, auth=(user, pwd))

        out = []
        try:
            with driver.session() as s:
                # 1) 各标签节点数量
                labels = s.run("CALL db.labels() YIELD label RETURN label").data()
                out.append("== 节点标签分布 ==")
                for r in labels:
                    lab = r["label"]
                    cnt = s.run(f"MATCH (n:`{lab}`) RETURN count(n) AS c").single()["c"]
                    out.append(f"  {lab}: {cnt}")

                # 2) 各关系类型数量
                rels = s.run(
                    "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
                ).data()
                out.append("== 关系类型分布 ==")
                for r in rels:
                    rt = r["relationshipType"]
                    cnt = s.run(f"MATCH ()-[r:`{rt}`]->() RETURN count(r) AS c").single()["c"]
                    out.append(f"  {rt}: {cnt}")

                # 3) 实体样例：带类型
                out.append(f"== 实体样例(前 {sample_limit}) ==")
                sample = s.run(
                    f"MATCH (n:Entity) RETURN n LIMIT {sample_limit}"
                ).data()
                if not sample:
                    out.append("  （没有 Entity 标签节点，可能 cognee 版本/配置不同）")
                for r in sample:
                    node = r["n"]
                    labels = ":".join(node.labels) if hasattr(node, "labels") else ""
                    name = self._node_name(node)
                    out.append(f"  - [{labels}] {name}")

                # 4) 关系三元组：这才是图谱真正的价值（实体—关系—实体）
                out.append(f"== 关系三元组样例(前 {sample_limit}) ==")
                triples = s.run(
                    "MATCH (a)-[r]->(b) RETURN a, r, b LIMIT $lim",
                    lim=sample_limit,
                ).data()
                if not triples:
                    out.append("  （无关系，说明抽取时未连边，或查询未命中）")
                for r in triples:
                    a, b = r["a"], r["b"]
                    rt = r["r"].type if hasattr(r["r"], "type") else str(r["r"])
                    out.append(f"  {self._node_name(a)} -[{rt}]-> {self._node_name(b)}")
                    # 若目标实体有描述，补一行，帮助直观理解
                    desc = self._node_desc(b)
                    if desc:
                        d = desc.replace("\n", " ")
                        out.append(f"      └─ {d[:60]}{'…' if len(desc) > 60 else ''}")
        finally:
            driver.close()
        return "\n".join(out)

    # ---------------- 导出 Markdown ----------------
    @staticmethod
    def _mermaid_label(text: str) -> str:
        """清洗成 mermaid 标签：去掉会破坏语法的引号/括号/竖线/换行。"""
        t = str(text).replace("\n", " ").replace('"', "'")
        for ch in ["[", "]", "{", "}", "(", ")", "|", "<", ">"]:
            t = t.replace(ch, " ")
        return t.strip()

    @staticmethod
    def _safe_cell(text: str) -> str:
        """清洗成 markdown 表格单元格：去掉会破坏表格的竖线与换行。"""
        return str(text).replace("\n", " ").replace("|", "/").strip()

    def export_graph_markdown(self, file_path: str, sample_limit: int = 200) -> str:
        """把图谱导出成一份「人能看懂」的 Markdown：
        含 节点/关系统计表、实体清单、关系三元组表、Mermaid 关系图。
        用法：python check_kg.py inspect-md
        """
        from kg.cognee_config import load_cognee_yaml
        from neo4j import GraphDatabase

        cfg = load_cognee_yaml()
        url = cfg["graph_database_url"]
        user = cfg["graph_database_username"]
        pwd = cfg["graph_database_password"]
        driver = GraphDatabase.driver(url, auth=(user, pwd))

        L = []
        L.append("# 知识图谱速览（由 cognee 自动抽取）\n")
        L.append("> 本文件由 `python check_kg.py inspect-md` 自动生成，"
                 "展示知识库里被识别出的**实体**以及它们之间的关系。\n")

        try:
            with driver.session() as s:
                ent_total = s.run(
                    "MATCH (n:Entity) RETURN count(n) AS c"
                ).single()["c"]

                # 一、节点类型统计
                labels = s.run("CALL db.labels() YIELD label RETURN label").data()
                L.append("## 一、节点类型统计\n")
                L.append("| 节点类型 | 数量 |")
                L.append("| --- | --- |")
                for r in labels:
                    lab = r["label"]
                    cnt = s.run(f"MATCH (n:`{lab}`) RETURN count(n) AS c").single()["c"]
                    L.append(f"| {self._safe_cell(lab)} | {cnt} |")
                L.append(f"\n> 其中 **Entity（真正语义实体）共 {ent_total} 个**，下面重点看它们。\n")

                # 二、关系类型统计
                rels = s.run(
                    "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
                ).data()
                L.append("## 二、关系类型统计\n")
                if rels:
                    L.append("| 关系 | 含义 | 数量 |")
                    L.append("| --- | --- | --- |")
                    for r in rels:
                        rt = r["relationshipType"]
                        cnt = s.run(
                            f"MATCH ()-[r:`{rt}`]->() RETURN count(r) AS c"
                        ).single()["c"]
                        L.append(f"| {self._safe_cell(rt)} | "
                                 f"{REL_CN.get(rt, rt)} | {cnt} |")
                else:
                    L.append("_（还没有抽取出任何关系）_")
                L.append("")

                # 三、实体清单
                L.append(f"## 三、实体清单（共 {ent_total} 个，列出前 {sample_limit}）\n")
                entities = s.run(
                    "MATCH (n:Entity) "
                    "RETURN COALESCE(n.name, n.document_name, n.title, '<未命名>') AS name, "
                    "COALESCE(n.description, '') AS desc "
                    f"LIMIT {sample_limit}"
                ).data()
                if not entities:
                    L.append("_（没有 Entity 节点，可能 cognee 未成功建图）_")
                else:
                    for r in entities:
                        name = r["name"]
                        desc = r["desc"] or ""
                        if desc:
                            L.append(f"- **{self._safe_cell(name)}**："
                                     f"{self._safe_cell(desc[:80])}")
                        else:
                            L.append(f"- {self._safe_cell(name)}")
                L.append("")

                # 四、实体关系三元组（图谱真正的价值）
                L.append("## 四、实体关系（三元组：起点 - 关系 - 终点）\n")
                triples = s.run(
                    "MATCH (a:Entity)-[r]->(b:Entity) "
                    "RETURN COALESCE(a.name, a.document_name, a.title, '<未命名>') AS a_name, "
                    "COALESCE(b.name, b.document_name, b.title, '<未命名>') AS b_name, "
                    "type(r) AS rel_type, "
                    "COALESCE(b.description, '') AS b_desc "
                    "LIMIT $lim",
                    lim=sample_limit,
                ).data()
                if not triples:
                    L.append("_（实体之间没有连边。说明抽取未生效，"
                             "建议给 LLM 加 `enable_thinking: false` 后重建图谱）_")
                else:
                    L.append("| 起点 | 关系 | 关系含义 | 终点 | 终点说明 |")
                    L.append("| --- | --- | --- | --- | --- |")
                    for r in triples:
                        na = r["a_name"]
                        nb = r["b_name"]
                        rt = r["rel_type"] or "?"
                        desc = self._safe_cell(r["b_desc"][:50]) if r["b_desc"] else ""
                        L.append(f"| {self._safe_cell(na)} "
                                 f"| {self._safe_cell(rt)} "
                                 f"| {REL_CN.get(rt, rt)} "
                                 f"| {self._safe_cell(nb)} "
                                 f"| {desc} |")
                L.append("")

                # 五、Mermaid 关系图（便于一眼看全貌）
                L.append("## 五、关系可视化（Mermaid 图）\n")
                L.append("用支持 Mermaid 的编辑器（VSCode + 插件 / Typora / GitHub）打开即可看图。\n")
                L.append("```mermaid")
                L.append("graph LR")
                nid, idx = {}, 0
                mermaid_limit = 80
                for r in triples[:mermaid_limit]:
                    na, nb = r["a_name"], r["b_name"]
                    rt = r["rel_type"] or "?"
                    if na and nb:
                        for nm in (na, nb):
                            if nm not in nid:
                                nid[nm] = f"n{idx}"
                                idx += 1
                        cn = REL_CN.get(rt, rt)
                        L.append(f'    {nid[na]}["{self._mermaid_label(na)}"] '
                                 f'-->|{self._mermaid_label(cn)}| '
                                 f'{nid[nb]}["{self._mermaid_label(nb)}"]')
                L.append("```")
                L.append("")
        finally:
            driver.close()

        content = "\n".join(L)
        parent = os.path.dirname(os.path.abspath(file_path))
        os.makedirs(parent, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return file_path

    # ============== 内部辅助 ==============
    async def _add(self, data, dataset_name: Optional[str] = None):
        import cognee

        ds = dataset_name or self.dataset_name
        try:
            await cognee.add(data, dataset_name=ds)
        except TypeError:
            # 新 API：remember(data, dataset_name=...)
            await cognee.remember(data, dataset_name=ds)

    async def _cognify(self, dataset_name: Optional[str] = None):
        import cognee

        ds = dataset_name or self.dataset_name
        try:
            await cognee.cognify(datasets=[ds])
        except (TypeError, AttributeError):
            # 新 API 的 remember 已内含处理，无需再 cognify
            pass

    def _search_type(self, name: str):
        from cognee import SearchType

        return getattr(SearchType, name)

    async def _search(self, query: str, search_type, top_k: int):
        import cognee

        try:
            return await cognee.search(query_text=query, query_type=search_type, top_k=top_k)
        except TypeError:
            # 兼容旧版位置参数写法
            return await cognee.search(query, query_type=search_type)

    def _format(self, results, query: str) -> str:
        if results is None:
            return "知识图谱未检索到相关内容。"
        if isinstance(results, list):
            parts = []
            for r in results:
                if isinstance(r, str):
                    parts.append(r)
                else:
                    # SearchResult 对象通常带 .text / .payload
                    text = getattr(r, "text", None)
                    if text:
                        parts.append(text)
                    else:
                        parts.append(str(r))
            if not parts:
                return "知识图谱未检索到相关内容。"
            return "\n\n".join(parts)
        return str(results)

    def _resolve(self, p: str) -> str:
        if os.path.isabs(p):
            return p
        return os.path.join(get_project_root(), p)


# 给 Agent 工具用的同步便捷入口（在同步函数里跑异步）
def run_search(query: str, mode: str = "graph", top_k: int = 15) -> str:
    svc = KnowledgeGraphService()
    if mode == "chunks":
        coro = svc.search_chunks(query, top_k)
    elif mode == "insights":
        coro = svc.search_insights(query, top_k)
    else:
        coro = svc.search_graph(query, top_k)
    try:
        return asyncio.run(coro)
    except RuntimeError:
        # 已处于事件循环中（如 FastMCP 异步工具），用 to_thread 兜住
        return asyncio.get_event_loop().run_until_complete(coro)
