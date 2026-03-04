# core/cleaners/bilibili_cleaner.py
"""B站链接清理器"""
import re
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from .base_cleaner import BaseCleaner


class BilibiliCleaner(BaseCleaner):
    """B站链接清理器"""
    
    BILIBILI_DOMAINS = ['bilibili.com', 'b23.tv']
    
    def clean(self, url: str) -> dict:
        result = super().clean(url)
        parsed = urlparse(result['cleaned_url'])
        
        # 处理 b23.tv 短链接
        if 'b23.tv' in parsed.netloc:
            return self._process_b23tv(url, result)
        
        # 处理 mall.bilibili.com
        if 'mall.bilibili.com' in parsed.netloc:
            return self._process_mall(url, result)
        
        # 处理视频链接的 start_progress
        if '/video/' in parsed.path:
            result = self._process_video_params(result)
        
        return result
    
    def _process_b23tv(self, url: str, result: dict) -> dict:
        """处理 b23.tv 短链接"""
        parsed = urlparse(url)
        path_match = re.match(r'^/(av\d+|BV[\w]+)', parsed.path)
        
        if path_match:
            result['cleaned_url'] = f"https://www.bilibili.com/video/{path_match.group(1)}"
            result['is_b23tv'] = True
            result['converted'] = True
        else:
            result['cleaned_url'] = urlunparse((
                'https', parsed.netloc, parsed.path, '', '', ''
            ))
            result['is_b23tv'] = True
        
        return result
    
    def _process_mall(self, url: str, result: dict) -> dict:
        """处理B站商城链接"""
        parsed = urlparse(result['cleaned_url'])
        query_params = parse_qs(parsed.query)
        
        allowed = ['itemsId']
        new_params = {}
        for key in allowed:
            if key in query_params:
                new_params[key] = query_params[key][0]
        
        new_query = urlencode(new_params)
        result['cleaned_url'] = urlunparse((
            parsed.scheme, parsed.netloc, parsed.path,
            parsed.params, new_query, ''
        ))
        result['is_mall'] = True
        
        return result
    
    def _process_video_params(self, result: dict) -> dict:
        """处理视频链接参数"""
        parsed = urlparse(result['cleaned_url'])
        query_params = parse_qs(parsed.query)
        
        # 转换 start_progress 为 t 参数
        if 'start_progress' in query_params:
            try:
                time_seconds = float(query_params['start_progress'][0]) / 1000
                query_params['t'] = [str(int(time_seconds))]
                del query_params['start_progress']
            except:
                pass
        
        # 处理评论定位
        if query_params.get('comment_on') == ['1']:
            comment_id = query_params.get('comment_secondary_id', 
                                          query_params.get('comment_root_id'))
            if comment_id:
                result['fragment'] = f"reply{comment_id[0]}"
        
        # 只保留必要参数
        keep_params = ['t', 'p', 'dm_progress', 'dmid']
        new_params = {k: v for k, v in query_params.items() if k in keep_params}
        
        new_query = urlencode(new_params, doseq=True)
        fragment = result.get('fragment', parsed.fragment)
        
        result['cleaned_url'] = urlunparse((
            parsed.scheme, parsed.netloc, parsed.path,
            parsed.params, new_query, fragment
        ))
        
        return result