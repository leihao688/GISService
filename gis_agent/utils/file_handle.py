"""文件处理工具"""

import hashlib
import os
from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import TextLoader, PyPDFLoader


def listdir_with_allowed_type(dir_path: str, allowed_types: tuple) -> List[str]:
    """列出目录下指定类型的文件"""
    result = []
    if not os.path.exists(dir_path):
        return result
    for root, dirs, files in os.walk(dir_path):
        for f in files:
            if f.lower().endswith(allowed_types):
                result.append(os.path.join(root, f))
    return result


def get_file_md5_hex(file_path: str) -> str:
    """获取文件 MD5"""
    try:
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return ""


def file_loader(file_path: str) -> List[Document]:
    """加载文件为 Document 列表"""
    if file_path.endswith('.txt') or file_path.endswith('.md'):
        loader = TextLoader(file_path, encoding='utf-8')
        return loader.load()
    elif file_path.endswith('.pdf'):
        loader = PyPDFLoader(file_path)
        return loader.load()
    return []
