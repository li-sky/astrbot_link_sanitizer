# core/cleaners/xiaohongshu_cleaner.py
"""小红书链接清理器"""
import re
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from .base_cleaner import BaseCleaner


class XiaohongshuCleaner(BaseCleaner):
    """小红书链接清理器"""
    
    XHS_DOMAINS = ['xiaohongshu.com', 'xhslink.com']
    
    def clean(self, url: str) -> dict:
        result = super().clean(url)
        parsed = urlparse(result['cleaned_url'])
        
        # 处理 xhslink.com 短链接
        if 'xhslink.com' in parsed.netloc:
            result['is_short'] = True
            return result
        
        # 处理小红书笔记链接
        if '/explore/' in parsed.path or '/discovery/item/' in parsed.path:
            result = self._process_note(url, result)
        
        return result
    
    def _process_note(self, url: str, result: dict) -> dict:
        """处理小红书笔记链接"""
        parsed = urlparse(result['cleaned_url'])
        
        # 提取笔记ID
        note_id = None
        match = re.search(r'/explore/(\w+)', parsed.path)
        if match:
            note_id = match.group(1)
        else:
            match = re.search(r'/discovery/item/(\w+)', parsed.path)
            if match:
                note_id = match.group(1)
        
        if note_id:
            result['note_id'] = note_id
            
            # 构建干净的链接
            result['cleaned_url'] = f"https://www.xiaohongshu.com/explore/{note_id}"
        
        return result