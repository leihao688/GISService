"""知识图谱测试脚本（需先运行 python init_kg.py 构建图谱）

用法：
    python check_kg.py            # 跑几个示例问答，看图谱能不能答上来
    python check_kg.py inspect    # 直连 Neo4j 打印 标签/关系/实体 分布，看抽了啥
    python check_kg.py inspect-md # 把图谱导出成「知识图谱速览.md」，人能看懂
"""
import asyncio
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from kg.knowledge_graph import KnowledgeGraphService


async def main():
    svc = KnowledgeGraphService()

    # 子命令：inspect —— 看图谱里到底有什么
    if len(sys.argv) > 1 and sys.argv[1] == "inspect":
        print(svc.inspect_graph())
        return

    # 子命令：inspect-md —— 导出成 Markdown 文件，直观可读
    if len(sys.argv) > 1 and sys.argv[1] == "inspect-md":
        out_path = os.path.join(PROJECT_ROOT, "知识图谱速览.md")
        saved = svc.export_graph_markdown(out_path)
        print(f"已生成图谱速览文件：{saved}")
        print("用支持 Mermaid 的编辑器（VSCode + 插件 / Typora / GitHub）打开即可看图。")
        return

    test_questions = [
        "土壤酸化与有机质之间有什么关系？",
        "高标准农田建设与土壤改良的因果链条是什么？",
        "长汀水土流失治理模式涉及哪些关键措施？",
    ]

    for q in test_questions:
        print(f"\n{'=' * 60}")
        print(f"问题: {q}")
        print(f"{'-' * 60}")
        try:
            answer = await svc.search_graph(q)
            print(f"图谱回答:\n{answer}")
        except Exception as e:
            print(f"错误: {e}")


if __name__ == "__main__":
    asyncio.run(main())
