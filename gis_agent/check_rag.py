"""RAG 知识库测试脚本"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from rag.Rag_service import RagService


def main():
    rag = RagService()

    test_questions = [
        "什么是土壤酸化？",
        "福建省主要土壤类型有哪些？",
        "pH 5.0 的土壤算酸性吗？",
        "如何改良酸性土壤？",
        "什么是高标准农田建设？",
        "长汀水土流失治理模式是什么？",
        "土壤普查中的 16ph 是什么意思？",
        "有机质 30g/kg 算高还是低？",
    ]

    for q in test_questions:
        print(f"\n{'=' * 60}")
        print(f"问题: {q}")
        print(f"{'-' * 60}")
        try:
            answer = rag.get_summary(q)
            print(f"回答: {answer}")
        except Exception as e:
            print(f"错误: {e}")


if __name__ == "__main__":
    main()
