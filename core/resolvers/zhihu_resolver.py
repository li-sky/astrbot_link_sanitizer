# core/resolvers/zhihu_resolver.py
"""知乎内容解析器"""
import re
import json
import httpx
from typing import Optional
from urllib.parse import quote
from bs4 import BeautifulSoup
from astrbot.api import logger


ARCHIVE_BASE_URL = "https://archive.ph/newest/"


class ZhihuResolver:
    """知乎内容解析器 - 获取标题、摘要等信息"""
    
    def __init__(self, timeout: int = 15, max_preview_length: int = 500):
        self.timeout = timeout
        self.max_preview_length = max_preview_length
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Cookie': ''  # 可选：添加Cookie以获取更多内容
        }
    
    @staticmethod
    def get_archive_url(url: str) -> str:
        """生成 archive.ph 补档链接"""
        encoded = quote(url, safe=':/?#[]@!$&\'()*+,;=')
        return f"{ARCHIVE_BASE_URL}{encoded}"

    async def parse(self, url: str) -> dict:
        """
        解析知乎链接
        
        Args:
            url: 知乎链接
            
        Returns:
            dict: {
                'url': 原始链接,
                'title': 标题,
                'author': 作者,
                'excerpt': 摘要,
                'content_type': 内容类型(article/question/answer),
                'vote_count': 点赞数,
                'comment_count': 评论数,
                'create_time': 创建时间,
                'error': 错误信息
            }
        """
        result = {
            'url': url,
            'title': '',
            'author': '',
            'excerpt': '',
            'content_type': 'unknown',
            'vote_count': 0,
            'comment_count': 0,
            'create_time': '',
            'error': None
        }
        
        try:
            # 判断内容类型
            if '/question/' in url:
                if '/answer/' in url:
                    result['content_type'] = 'answer'
                    result = await self._parse_answer(url, result)
                else:
                    result['content_type'] = 'question'
                    result = await self._parse_question(url, result)
            elif 'zhuanlan.zhihu.com' in url:
                result['content_type'] = 'article'
                result = await self._parse_article(url, result)
            else:
                result = await self._parse_generic(url, result)
                
        except Exception as e:
            logger.warning(f"解析知乎链接失败 {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    async def _fetch_page(self, url: str) -> Optional[str]:
        """获取页面HTML"""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.text
        except Exception as e:
            logger.debug(f"获取页面失败: {e}")
            return None
    
    async def _parse_article(self, url: str, result: dict) -> dict:
        """解析知乎专栏文章"""
        html = await self._fetch_page(url)
        if not html:
            return result
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # 尝试从JSON-LD获取数据
        script_tag = soup.find('script', {'type': 'application/ld+json'})
        if script_tag:
            try:
                data = json.loads(script_tag.string)
                result['title'] = data.get('headline', '')
                result['author'] = data.get('author', {}).get('name', '')
                result['excerpt'] = data.get('description', '')[:self.max_preview_length]
            except:
                pass
        
        # 如果JSON-LD没有数据，尝试从meta标签获取
        if not result['title']:
            title_tag = soup.find('h1', class_='Post-Title')
            if title_tag:
                result['title'] = title_tag.get_text(strip=True)
        
        if not result['author']:
            author_tag = soup.find('div', class_='AuthorInfo-name')
            if author_tag:
                result['author'] = author_tag.get_text(strip=True)
        
        # 获取文章摘要
        if not result['excerpt']:
            content_tag = soup.find('div', class_='RichContent-inner')
            if content_tag:
                text = content_tag.get_text(strip=True)
                result['excerpt'] = text[:self.max_preview_length]
        
        return result
    
    async def _parse_question(self, url: str, result: dict) -> dict:
        """解析知乎问题"""
        html = await self._fetch_page(url)
        if not html:
            return result
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # 获取问题标题
        title_tag = soup.find('h1', class_='QuestionHeader-title')
        if title_tag:
            result['title'] = title_tag.get_text(strip=True)
        else:
            # 尝试从title标签获取
            title_tag = soup.find('title')
            if title_tag:
                result['title'] = title_tag.get_text(strip=True).replace(' - 知乎', '')
        
        # 获取问题描述
        detail_tag = soup.find('div', class_='QuestionRichText')
        if detail_tag:
            text = detail_tag.get_text(strip=True)
            result['excerpt'] = text[:self.max_preview_length]
        
        # 获取回答数量
        answers_tag = soup.find('h4', class_='List-header-title')
        if answers_tag:
            match = re.search(r'(\d+)', answers_tag.get_text())
            if match:
                result['comment_count'] = int(match.group(1))
        
        return result
    
    async def _parse_answer(self, url: str, result: dict) -> dict:
        """解析知乎回答"""
        html = await self._fetch_page(url)
        if not html:
            return result
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # 获取问题标题
        question_tag = soup.find('h1', class_='QuestionHeader-title')
        if question_tag:
            result['title'] = question_tag.get_text(strip=True)
        
        # 获取回答者
        author_tag = soup.find('div', class_='AuthorInfo-name')
        if author_tag:
            result['author'] = author_tag.get_text(strip=True)
        
        # 获取回答内容摘要
        content_tag = soup.find('div', class_='RichContent-inner')
        if content_tag:
            text = content_tag.get_text(strip=True)
            result['excerpt'] = text[:self.max_preview_length]
        
        # 获取点赞数
        vote_tag = soup.find('button', class_='VoteButton--up')
        if vote_tag:
            vote_text = vote_tag.get_text(strip=True)
            match = re.search(r'(\d+(?:\.\d+)?[万k]?)', vote_text)
            if match:
                vote_str = match.group(1)
                if '万' in vote_str:
                    result['vote_count'] = int(float(vote_str.replace('万', '')) * 10000)
                elif 'k' in vote_str.lower():
                    result['vote_count'] = int(float(vote_str.lower().replace('k', '')) * 1000)
                else:
                    result['vote_count'] = int(vote_str)
        
        return result
    
    async def _parse_generic(self, url: str, result: dict) -> dict:
        """通用解析方法"""
        html = await self._fetch_page(url)
        if not html:
            return result
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # 从title获取标题
        title_tag = soup.find('title')
        if title_tag:
            result['title'] = title_tag.get_text(strip=True).replace(' - 知乎', '')
        
        # 从meta获取描述
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            result['excerpt'] = meta_desc.get('content', '')[:self.max_preview_length]
        
        return result


async def parse_zhihu_url(url: str, max_preview_length: int = 500) -> dict:
    """解析知乎链接的快捷函数"""
    resolver = ZhihuResolver(max_preview_length=max_preview_length)
    return await resolver.parse(url)