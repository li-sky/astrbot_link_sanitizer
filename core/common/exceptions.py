# core/common/exceptions.py
"""异常定义模块"""


class ResolutionError(Exception):
    """链接解析失败"""
    pass


class CleaningError(Exception):
    """链接清理失败"""
    pass


class ExtractError(Exception):
    """链接提取失败"""
    pass
