"""初始化知识图谱：将 data/ 目录下的 Markdown 文件构建成 cognee 知识图谱。

用法（在项目根目录执行）：
    python init_kg.py            # 构建 data/ 下的全部知识
    python init_kg.py --reset    # 先清空旧图再重建

说明：
- 首次构建会调用大模型做实体/关系抽取，耗时取决于文档量与模型速度，请耐心等待。
- 构建产物默认落在 .cognee_system / .data_storage（见 yamlConfig/cognee.yaml）。
"""
import argparse
import asyncio
import os
import shutil
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from kg.knowledge_graph import KnowledgeGraphService


async def main(reset: bool):
    if reset:
        print(">> 清空旧知识图谱 ...")
        # 硬清理：直接删除 cognee 的数据/系统目录。cognee 1.4 的 prune_data() 未能清除
        # 上一次以「文件路径」注册、但 .data_storage 已被删的 Data item 元数据，导致
        # cognify 仍去读取缺失的 text_<hash>.txt 而 FileNotFoundError。
        # 必须在 import cognee 之前执行（此时无打开的 DB 句柄），让 cognee 从头重建。
        for d in (".cognee_system", ".data_storage"):
            p = os.path.join(PROJECT_ROOT, d)
            if os.path.isdir(p):
                shutil.rmtree(p)
                print(f"   已删除: {p}")
    svc = KnowledgeGraphService()
    print(">> 开始从 data/ 构建知识图谱（首次构建会调用大模型抽取实体关系，请稍候）...")
    msg = await svc.build_from_directory("data")
    print(f">> {msg}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="构建 cognee 知识图谱")
    parser.add_argument("--reset", action="store_true", help="先清空旧图再重建")
    args = parser.parse_args()
    asyncio.run(main(args.reset))
