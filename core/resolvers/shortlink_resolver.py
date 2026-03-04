# core/resolvers/shortlink_resolver.py
"""短链接解析器"""
import re
import httpx
from urllib.parse import urlparse, urlunparse
from typing import Optional
from astrbot.api import logger


class ShortLinkResolver:
    """短链接解析器 - 将短链接解析为原始链接"""
    
    SHORT_DOMAINS = {
        'b23.tv': 'bilibili',
        't.cn': 'sina',
        'url.cn': 'qq',
        'dwz.cn': 'baidu',
        'bit.ly': 'generic',
        'tinyurl.com': 'generic',
        't.co': 'twitter',
        'xhslink.com': 'xiaohongshu',
        '163cn.tv': 'netease',
        'tb.cn': 'taobao',
        '3.cn': 'jd',
    }
    
    def __init__(self, timeout: int = 10, max_redirects: int = 5):
        self.timeout = timeout
        self.max_redirects = max_redirects
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }
    
    async def resolve(self, url: str) -> dict:
        """
        解析短链接
        
        Args:
            url: 短链接
            
        Returns:
            dict: {
                'original_url': 原始短链接,
                'resolved_url': 解析后的链接,
                'is_resolved': 是否成功解析,
                'redirect_chain': 重定向链,
                'error': 错误信息
            }
        """
        result = {
            'original_url': url,
            'resolved_url': url,
            'is_resolved': False,
            'redirect_chain': [],
            'error': None
        }
        
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # 检查是否是短链接
            if not self._is_short_domain(domain):
                return result
            
            # 根据平台选择解析方式
            if domain == 'b23.tv':
                result = await self._resolve_b23tv(url, result)
            elif domain in ['t.cn', 'url.cn']:
                result = await self._resolve_generic(url, result)
            elif domain == 'xhslink.com':
                result = await self._resolve_xhslink(url, result)
            elif domain == '163cn.tv':
                result = await self._resolve_163cn(url, result)
            elif domain in ['tb.cn', '3.cn']:
                result = await self._resolve_ecommerce(url, result)
            else:
                result = await self._resolve_generic(url, result)
                
        except Exception as e:
            logger.warning(f"解析短链接失败 {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _is_short_domain(self, domain: str) -> bool:
        """检查是否是短链接域名"""
        return any(short_domain in domain for short_domain in self.SHORT_DOMAINS)
    
    async def _resolve_generic(self, url: str, result: dict) -> dict:
        """通用解析方法 - 跟随重定向"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                max_redirects=self.max_redirects,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get(url)
                
                result['resolved_url'] = str(response.url)
                result['is_resolved'] = True
                
                # 记录重定向链
                for hist in response.history:
                    result['redirect_chain'].append(str(hist.url))
                result['redirect_chain'].append(str(response.url))
                
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    async def _resolve_b23tv(self, url: str, result: dict) -> dict:
        """解析 b23.tv 短链接"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=False
            ) as client:
                response = await client.get(url)
                
                if response.status_code in (301, 302, 303, 307, 308):
                    location = response.headers.get('location', '')
                    if location:
                        result['resolved_url'] = location
                        result['is_resolved'] = True
                        result['redirect_chain'] = [url, location]
                        return result
                
                return await self._resolve_generic(url, result)
                
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    async def _resolve_xhslink(self, url: str, result: dict) -> dict:
        """解析小红书短链接"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get(url)
                
                result['resolved_url'] = str(response.url)
                result['is_resolved'] = True
                result['redirect_chain'] = [url, str(response.url)]
                
                # 提取笔记ID
                parsed = urlparse(str(response.url))
                match = re.search(r'/explore/(\w+)', parsed.path)
                if match:
                    result['note_id'] = match.group(1)
                    
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    async def _resolve_163cn(self, url: str, result: dict) -> dict:
        """解析网易云短链接"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get(url)
                
                result['resolved_url'] = str(response.url)
                result['is_resolved'] = True
                result['redirect_chain'] = [url, str(response.url)]
                
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    async def _resolve_ecommerce(self, url: str, result: dict) -> dict:
        """解析电商短链接（淘宝、京东）"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get(url)
                
                # 尝试从HTML中提取真实链接
                if 'tb.cn' in url:
                    match = re.search(r'var\s+url\s*=\s*["\']([^"\']+)["\']', response.text)
                    if match:
                        result['resolved_url'] = match.group(1)
                        result['is_resolved'] = True
                        result['redirect_chain'] = [url, match.group(1)]
                        return result
                
                result['resolved_url'] = str(response.url)
                result['is_resolved'] = True
                result['redirect_chain'] = [url, str(response.url)]
                
        except Exception as e:
            result['error'] = str(e)
        
        return result


async def resolve_short_url(url: str, timeout: int = 10) -> dict:
    """解析短链接的快捷函数"""
    resolver = ShortLinkResolver(timeout=timeout)
    return await resolver.resolve(url)