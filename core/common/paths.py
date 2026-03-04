# core/common/paths.py
"""路径管理模块"""
from pathlib import Path


def get_plugin_root() -> Path:
    """获取插件根目录"""
    return Path(__file__).parent.parent.parent


def get_cache_dir() -> Path:
    """获取缓存目录"""
    cache_dir = get_plugin_root() / "cache"
    cache_dir.mkdir(exist_ok=True)
    return cache_dir
