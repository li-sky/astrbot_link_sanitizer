# core/common/utils.py
"""通用工具函数"""
import re
import json
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse


def extract_urls(text: str) -> list[str]:
    """从文本中提取所有URL"""
    if not text:
        return []
    
    # 匹配 http/https URL
    pattern = r'https?://[^\s<>"\')\]]+'
    urls = re.findall(pattern, text)
    
    # 清理URL末尾的标点符号
    cleaned = []
    for url in urls:
        # 移除末尾的常见标点
        url = re.sub(r'[.,;!?]+$', '', url)
        cleaned.append(url)
    
    return cleaned


def is_short_url(url: str) -> bool:
    """判断是否为短链接"""
    short_domains = [
        'b23.tv', 't.cn', 'url.cn', 'dwz.cn', 'sina.lt',
        'bit.ly', 'tinyurl.com', 'goo.gl', 't.co',
        'short.link', 'is.gd', 'v.gd', 'ow.ly',
        'xhslink.com', '163cn.tv', 'tb.cn', '3.cn',
    ]
    
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    return any(domain.endswith(d) or d in domain for d in short_domains)


def normalize_url(url: str) -> str:
    """规范化URL"""
    # 确保有协议
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    # 解码URL
    try:
        from urllib.parse import unquote
        url = unquote(url)
    except:
        pass
    
    return url


def extract_from_json(data: dict | str | list) -> list[str]:
    """递归从JSON数据中提取URL"""
    urls = []
    
    if isinstance(data, str):
        urls.extend(extract_urls(data))
    elif isinstance(data, dict):
        for value in data.values():
            urls.extend(extract_from_json(value))
    elif isinstance(data, list):
        for item in data:
            urls.extend(extract_from_json(item))
    
    return urls
