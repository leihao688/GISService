"""路径处理"""

from pathlib import Path


def get_project_root() -> str:
    return str(Path(__file__).parent.parent.resolve())


def get_absolute_path_with_base(base_path: str, relative_path: str) -> str:
    return str(Path(base_path) / relative_path)
