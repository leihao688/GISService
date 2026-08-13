"""初始化土壤知识库：将 data 目录下的 Markdown 文件加载到向量数据库"""
import os
import sys

# 将项目根目录加入 Python 路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from rag.Vector_Store import VectorStore


def main():
    print("开始加载知识库...")
    vs = VectorStore()
    vs.load_file("data")
    print("知识库加载完成，可向量化检索。")


if __name__ == "__main__":
    main()
