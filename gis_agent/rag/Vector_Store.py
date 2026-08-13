"""向量存储 —— ChromaDB + BM25 + RRF 混合检索 + 父子分块"""

import os
import uuid
import json
import re
import jieba
import numpy as np
from typing import List, Dict, Optional

from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document

from models.factor import create_embedding_model
from utils.config_load import chorma_config, rag_config
from utils.file_handle import listdir_with_allowed_type, get_file_md5_hex, file_loader
from utils.path_handle import get_absolute_path_with_base, get_project_root
from utils.logger_tool import get_logger

logger = get_logger(__name__)


class VectorStore:
    def __init__(self):
        self.embedding_model = create_embedding_model()
        persist_dir = get_absolute_path_with_base(
            get_project_root(), chorma_config["persist_directory"]
        )
        os.makedirs(persist_dir, exist_ok=True)

        self.vector_store = Chroma(
            collection_name=chorma_config["collection_name"],
            embedding_function=self.embedding_model,
            persist_directory=persist_dir,
        )

        # 父子分块：父文档集合（存储大块上下文）
        self._parent_child_enabled = rag_config.get("parent_child_enabled", False)
        self.parent_collection = None
        if self._parent_child_enabled:
            self.parent_collection = Chroma(
                collection_name=chorma_config["collection_name"] + "_parents",
                embedding_function=self.embedding_model,
                persist_directory=persist_dir,
            )
            logger.info(f"父子分块已启用: 子块={rag_config.get('child_chunk_size', 500)}, "
                        f"父块={rag_config.get('parent_chunk_size', 2000)}")

        self.md5_file_path = get_absolute_path_with_base(
            get_project_root(), chorma_config["md5_hex_store"]
        )

    def _is_noise_chunk(self, meta: dict) -> bool:
        noise_headers = rag_config.get("noise_headers", ["附录"])
        header_val = meta.get('Header_2', '') or meta.get('section_title', '')
        if header_val and any(nh in header_val for nh in noise_headers):
            return True
        return False

    def get_retriever(self):
        """获取混合检索器（BM25 + 向量 + RRF + 可选的父子扩展）"""
        docs = self.vector_store.get()
        if not docs['documents']:
            return self.vector_store.as_retriever()

        def chinese_tokenizer(text: str):
            return list(jieba.cut(text.lower()))

        documents = []
        for content, meta in zip(docs['documents'], docs['metadatas']):
            if self._is_noise_chunk(meta):
                continue
            documents.append(Document(page_content=content, metadata=meta))

        if not documents:
            return self.vector_store.as_retriever()

        bm25_retriever = BM25Retriever.from_documents(
            documents, preprocess_func=chinese_tokenizer
        )
        bm25_retriever.k = rag_config["k"]

        overfetch_k = max(rag_config["k"] * 10, 30)
        vector_retriever = self.vector_store.as_retriever(
            search_kwargs={"k": overfetch_k}
        )

        rrf_k = rag_config.get("rrf_k", 60)
        bm25_weight = rag_config.get("bm25_weight", 1.0)
        vector_weight = rag_config.get("vector_weight", 1.0)
        is_noise = self._is_noise_chunk
        parent_enabled = self._parent_child_enabled

        class RRFRetriever:
            def __init__(self, bm25, vector, top_k, vector_store_ref):
                self.bm25 = bm25
                self.vector = vector
                self.top_k = top_k
                self.vs = vector_store_ref  # 持有 VectorStore 引用以调用 expand_to_parents

            def invoke(self, query: str):
                # BM25 检索
                bm25_docs = self.bm25.invoke(query)
                # 向量检索
                vector_docs = self.vector.invoke(query)

                # RRF 融合
                rrf_scores = {}
                for rank, doc in enumerate(bm25_docs):
                    doc_id = doc.page_content[:100]
                    rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + bm25_weight / (rrf_k + rank + 1)

                for rank, doc in enumerate(vector_docs):
                    doc_id = doc.page_content[:100]
                    rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + vector_weight / (rrf_k + rank + 1)

                # 去重并排序
                seen = set()
                merged = []
                for doc in bm25_docs + vector_docs:
                    doc_id = doc.page_content[:100]
                    if doc_id not in seen:
                        seen.add(doc_id)
                        doc.metadata['rrf_score'] = rrf_scores.get(doc_id, 0)
                        merged.append(doc)

                merged.sort(key=lambda d: d.metadata.get('rrf_score', 0), reverse=True)
                filtered = [d for d in merged if not is_noise(d.metadata)]
                child_results = filtered[:self.top_k]

                # 父子分块：将检索到的子块扩展为父文档
                if parent_enabled and self.vs.parent_collection:
                    return self.vs.expand_to_parents(child_results)
                return child_results

        return RRFRetriever(bm25_retriever, vector_retriever, rag_config["k"], self)

    def expand_to_parents(self, child_docs: List[Document]) -> List[Document]:
        """
        将子块检索结果扩展为对应的父文档。
        每个子块在 metadata 中存有 parent_id，
        去重后从父文档集合中取出完整的上下文块。
        """
        if not self.parent_collection:
            return child_docs

        # 收集所有 parent_id
        parent_ids = set()
        for doc in child_docs:
            pid = doc.metadata.get("parent_id", "")
            if pid:
                parent_ids.add(pid)

        if not parent_ids:
            logger.warning("展开父文档失败：子块中没有 parent_id，降级返回子块")
            return child_docs

        # 从父集合中按 parent_id 获取文档
        parent_results = []
        seen_pids = set()
        for pid in parent_ids:
            try:
                result = self.parent_collection.get(where={"parent_id": pid})
            except Exception:
                # 某些 Chroma 版本不支持 where 筛选，回退为遍历
                result = self.parent_collection.get()

            if result and result.get("documents"):
                for content, meta in zip(result["documents"], result["metadatas"]):
                    if meta.get("parent_id") == pid:
                        if pid not in seen_pids:
                            seen_pids.add(pid)
                            # 从子块继承 RRF 分数
                            child_score = 0.0
                            for cd in child_docs:
                                if cd.metadata.get("parent_id") == pid:
                                    child_score = max(child_score, cd.metadata.get("rrf_score", 0))
                            meta["rrf_score"] = child_score
                            parent_results.append(Document(page_content=content, metadata=meta))

        if not parent_results:
            logger.warning("展开父文档失败：未找到匹配的父文档，降级返回子块")
            return child_docs

        parent_results.sort(key=lambda d: d.metadata.get("rrf_score", 0), reverse=True)
        logger.info(f"父子分块: {len(child_docs)} 个子块 → {len(parent_results)} 个父文档")
        return parent_results

    def load_file(self, dirfile: str):
        """加载知识库文件（支持父子分块）"""
        allow_files = listdir_with_allowed_type(
            get_absolute_path_with_base(get_project_root(), dirfile),
            tuple(chorma_config["allow_knowledge_file_type"])
        )
        for file_path in allow_files:
            md5_hex = get_file_md5_hex(file_path)
            if not md5_hex:
                continue
            if self.get_md5(md5_hex):
                logger.info(f"文件已存在: {file_path}")
                continue
            try:
                documents = file_loader(file_path)
                if not documents:
                    continue

                from langchain_text_splitters import RecursiveCharacterTextSplitter

                if self._parent_child_enabled:
                    # ===== 父子分块模式 =====
                    parent_size = rag_config.get("parent_chunk_size", 2000)
                    parent_overlap = rag_config.get("parent_overlap", 200)
                    child_size = rag_config.get("child_chunk_size", 500)
                    child_overlap = chorma_config.get("chunk_overlap", 50)

                    parent_splitter = RecursiveCharacterTextSplitter(
                        chunk_size=parent_size,
                        chunk_overlap=parent_overlap,
                        separators=chorma_config["separators"],
                    )
                    child_splitter = RecursiveCharacterTextSplitter(
                        chunk_size=child_size,
                        chunk_overlap=child_overlap,
                        separators=chorma_config["separators"],
                    )

                    all_children = []
                    all_parents = []
                    parent_id_count = 0

                    for doc in documents:
                        # 1. 先切成大块（父块）
                        parent_chunks = parent_splitter.split_text(doc.page_content)
                        for p_chunk in parent_chunks:
                            parent_id = f"{os.path.basename(file_path)}_{uuid.uuid4().hex[:8]}"
                            parent_meta = {
                                "source": os.path.basename(file_path),
                                "parent_id": parent_id,
                                "chunk_type": "parent",
                            }
                            all_parents.append(Document(page_content=p_chunk, metadata=parent_meta))

                            # 2. 父块再切成子块（用于向量检索）
                            child_chunks = child_splitter.split_text(p_chunk)
                            for c_chunk in child_chunks:
                                child_meta = {
                                    "source": os.path.basename(file_path),
                                    "parent_id": parent_id,
                                    "chunk_type": "child",
                                }
                                all_children.append(Document(page_content=c_chunk, metadata=child_meta))
                            parent_id_count += 1

                    if all_parents:
                        self.parent_collection.add_documents(all_parents)
                    if all_children:
                        self.vector_store.add_documents(all_children)
                    logger.info(f"文件已添加(父子分块): {file_path}, "
                                f"{parent_id_count}个父块, {len(all_children)}个子块")

                else:
                    # ===== 普通分块模式（原有逻辑） =====
                    text_splitter = RecursiveCharacterTextSplitter(
                        chunk_size=chorma_config["chunk_size"],
                        chunk_overlap=chorma_config["chunk_overlap"],
                        separators=chorma_config["separators"],
                    )

                    all_splits = []
                    for doc in documents:
                        splits = text_splitter.create_documents(
                            [doc.page_content],
                            metadatas=[{'source': os.path.basename(file_path)}]
                        )
                        all_splits.extend(splits)

                    if all_splits:
                        self.vector_store.add_documents(all_splits)
                        logger.info(f"文件已添加: {file_path}, 共{len(all_splits)}个分块")

                self.save_md5(md5_hex)

            except Exception as e:
                logger.error(f"文件处理失败: {file_path}, {str(e)}")

    def get_md5(self, md5_hex: str) -> bool:
        if not os.path.exists(self.md5_file_path):
            return False
        with open(self.md5_file_path, 'r', encoding='utf-8') as f:
            return any(line.strip() == md5_hex for line in f)

    def save_md5(self, md5_hex: str):
        os.makedirs(os.path.dirname(self.md5_file_path), exist_ok=True)
        with open(self.md5_file_path, 'a', encoding='utf-8') as f:
            f.write(md5_hex + "\n")
