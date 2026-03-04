# core/cleaners/zhihu_cleaner.py
"""知乎链接清理器"""
import re
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from .base_cleaner import BaseCleaner


class ZhihuCleaner(BaseCleaner):
    """知乎链接清理器"""
    
    ZHIHU_DOMAINS = ['zhihu.com', 'zhuanlan.zhihu.com']
    
    def clean(self, url: str) -> dict:
        result = super().clean(url)
        parsed = urlparse(result['cleaned_url'])
        
        # 处理知乎短链接
        if 'zhihu.com' in parsed.netloc and parsed.path.startswith('/t/'):
            result['is_short'] = True
            return result
        
        # 处理专栏文章
        if 'zhuanlan.zhihu.com' in parsed.netloc:
            result = self._process_zhuanlan(url, result)
        
        # 处理问答
        elif '/question/' in parsed.path:
            result = self._process_question(url, result)
        
        return result
    
    def _process_zhuanlan(self, url: str, result: dict) -> dict:
        """处理知乎专栏文章"""
        parsed = urlparse(result['cleaned_url'])
        
        # 提取文章ID
        match = re.search(r'/p/(\d+)', parsed.path)
        if match:
            article_id = match.group(1)
            result['article_id'] = article_id
            result['content_type'] = 'zhuanlan'
            
            # 构建干净的链接
            result['cleaned_url'] = f"https://zhuanlan.zhihu.com/p/{article_id}"
        
        return result
    
    def _process_question(self, url: str, result: dict) -> dict:
        """处理知乎问答"""
        parsed = urlparse(result['cleaned_url'])
        
        # 提取问题ID和回答ID
        question_match = re.search(r'/question/(\d+)', parsed.path)
        answer_match = re.search(r'/answer/(\d+)', parsed.path)
        
        if question_match:
            question_id = question_match.group(1)
            result['question_id'] = question_id
            result['content_type'] = 'question'
            
            if answer_match:
                answer_id = answer_match.group(1)
                result['answer_id'] = answer_id
                result['cleaned_url'] = f"https://www.zhihu.com/question/{question_id}/answer/{answer_id}"
            else:
                result['cleaned_url'] = f"https://www.zhihu.com/question/{question_id}"
        
        return result