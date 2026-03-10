# main.py
"""
AstrBot 链接清理与解析插件
功能：
1. 自动清理链接中的追踪参数
2. 解析短链接为原始链接
3. 解析知乎链接获取标题摘要
4. 支持从JSON卡片中提取链接
"""
import re
import json
import asyncio
from typing import Optional
from urllib.parse import urlparse

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter, MessageChain
import astrbot.api.message_components as Comp
from astrbot.api.star import Context, Star, register

from .core.cleaners import BaseCleaner, BilibiliCleaner, XiaohongshuCleaner, ZhihuCleaner
from .core.resolvers import resolve_short_url, parse_zhihu_url
from .core.resolvers.zhihu_resolver import ZhihuResolver
from .core.common import extract_urls, is_short_url


@register("astrbot_link_sanitizer", "assistant", "链接清理与解析插件", "1.0.1")
class LinkSanitizerPlugin(Star):
    """链接清理与解析插件主类"""
    
    def __init__(self, context: Context, config: AstrBotConfig | dict | None = None):
        super().__init__(context)
        self.config = config or {}
        self._load_config()
        
        self.base_cleaner = BaseCleaner(self.custom_tracking_params)
        self.bili_cleaner = BilibiliCleaner(self.custom_tracking_params)
        self.xhs_cleaner = XiaohongshuCleaner(self.custom_tracking_params)
        self.zhihu_cleaner = ZhihuCleaner(self.custom_tracking_params)
        
        logger.info(f"🔗 LinkSanitizer 插件已加载 - 清理:{self.enable_auto_clean}, 短链:{self.enable_shortlink_resolve}, 知乎:{self.enable_zhihu_parse}, 补档:{self.enable_zhihu_archive}")
    
    def _load_config(self):
        """加载配置"""
        self.enable_auto_clean = bool(self._get_config('enable_auto_clean', True))
        self.enable_shortlink_resolve = bool(self._get_config('enable_shortlink_resolve', True))
        self.enable_zhihu_parse = bool(self._get_config('enable_zhihu_parse', True))
        self.enable_json_card_parse = bool(self._get_config('enable_json_card_parse', True))
        self.enable_zhihu_archive = bool(self._get_config('enable_zhihu_archive', False))
        
        self.reply_mode = str(self._get_config('reply_mode', '合并发送'))
        self.include_original_link = bool(self._get_config('include_original_link', False))
        self.max_preview_length = int(self._get_config('max_preview_length', 500))
        
        self.only_reply_on_change = bool(self._get_config('only_reply_on_change', True))
        
        blacklist_str = str(self._get_config('user_blacklist', ''))
        self.user_blacklist = set()
        if blacklist_str.strip():
            for uid in blacklist_str.split(','):
                uid = uid.strip()
                if uid:
                    self.user_blacklist.add(uid)
        
        custom_params_str = str(self._get_config('custom_tracking_params', ''))
        self.custom_tracking_params = []
        if custom_params_str.strip():
            self.custom_tracking_params = [p.strip() for p in custom_params_str.split(',') if p.strip()]
    
    def _get_config(self, key: str, default):
        """获取配置值"""
        if isinstance(self.config, dict):
            return self.config.get(key, default)
        return default
    
    @staticmethod
    def _is_self_message(event: AstrMessageEvent) -> bool:
        try:
            return str(event.get_sender_id()) == str(event.get_self_id())
        except:
            return False
    
    def _is_user_blacklisted(self, event: AstrMessageEvent) -> bool:
        try:
            sender_id = str(event.get_sender_id())
            return sender_id in self.user_blacklist
        except:
            return False
    
    def _get_cleaner_for_url(self, url: str) -> BaseCleaner:
        """根据URL选择合适的清理器"""
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        if any(d in domain for d in ['bilibili.com', 'b23.tv']):
            return self.bili_cleaner
        elif any(d in domain for d in ['xiaohongshu.com', 'xhslink.com']):
            return self.xhs_cleaner
        elif 'zhihu.com' in domain:
            return self.zhihu_cleaner
        else:
            return self.base_cleaner
    
    async def _process_url(self, url: str) -> dict:
        """处理单个URL"""
        result = {
            'original_url': url,
            'cleaned_url': url,
            'resolved_url': None,
            'zhihu_info': None,
            'is_short': False,
            'is_zhihu': False,
            'changes': []
        }
        
        try:
            # 1. 解析短链接
            if self.enable_shortlink_resolve and is_short_url(url):
                resolve_result = await resolve_short_url(url)
                if resolve_result.get('is_resolved'):
                    result['resolved_url'] = resolve_result['resolved_url']
                    result['is_short'] = True
                    result['changes'].append(f"短链接解析: {url}")
                    url = resolve_result['resolved_url']  # 使用解析后的URL继续处理
            
            # 2. 清理追踪参数
            if self.enable_auto_clean:
                cleaner = self._get_cleaner_for_url(url)
                clean_result = cleaner.clean(url)
                result['cleaned_url'] = clean_result['cleaned_url']
                
                if clean_result.get('is_changed'):
                    removed = clean_result.get('removed_params', [])
                    result['changes'].append(f"移除参数: {', '.join(removed[:5])}")
            
            # 3. 解析知乎
            parsed = urlparse(url)
            netloc = parsed.netloc.lower()
            is_zhihu = netloc == 'zhihu.com' or netloc.endswith('.zhihu.com')
            if is_zhihu and (self.enable_zhihu_parse or self.enable_zhihu_archive):
                result['is_zhihu'] = True
            if self.enable_zhihu_parse and is_zhihu:
                zhihu_result = await parse_zhihu_url(url, self.max_preview_length)
                if zhihu_result.get('title'):
                    result['zhihu_info'] = zhihu_result
            
            # 4. 知乎内容补档
            if self.enable_zhihu_archive and result.get('is_zhihu'):
                archive_target = result.get('cleaned_url') or url
                result['zhihu_archive_url'] = ZhihuResolver.get_archive_url(archive_target)
                    
        except Exception as e:
            logger.warning(f"处理URL失败 {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _format_result(self, results: list[dict]) -> list[str]:
        messages = []
        
        for result in results:
            parts = []
            has_content = False
            
            if result.get('zhihu_info'):
                zhihu = result['zhihu_info']
                parts.append(f"📝 {zhihu.get('title', '未知标题')}")
                has_content = True
                
                if zhihu.get('author'):
                    parts.append(f"👤 作者: {zhihu['author']}")
                
                if zhihu.get('excerpt'):
                    parts.append(f"📄 {zhihu['excerpt']}")
                
                if zhihu.get('vote_count'):
                    parts.append(f"👍 {zhihu['vote_count']} 赞同")
            
            if result.get('zhihu_archive_url'):
                has_content = True
                parts.append(f"🗃️ 补档: {result['zhihu_archive_url']}")
            
            if result.get('cleaned_url') and result['cleaned_url'] != result['original_url']:
                has_content = True
                if self.include_original_link:
                    parts.append(f"原始: {result['original_url']}")
                parts.append(f"清理后: {result['cleaned_url']}")
            
            if result.get('is_short') and result.get('resolved_url') and not has_content:
                has_content = True
                parts.append(f"解析后: {result['resolved_url']}")
            
            if has_content and parts:
                messages.append('\n'.join(parts))
        
        return messages
    
    @filter.regex(r'https?://[^\s]+')
    async def handle_url_message(self, event: AstrMessageEvent):
        if self._is_self_message(event):
            return
        if self._is_user_blacklisted(event):
            logger.debug(f"用户 {event.get_sender_id()} 在黑名单中，跳过处理")
            return
        
        text = event.message_str
        if not text:
            return
        
        urls = extract_urls(text)
        if not urls:
            return
        
        logger.info(f"🔗 检测到 {len(urls)} 个链接")
        
        results = []
        for url in urls:
            result = await self._process_url(url)
            if result.get('changes') or result.get('zhihu_info'):
                results.append(result)
        
        if not results:
            return
        
        messages = self._format_result(results)
        if not messages:
            return
        
        if self.reply_mode == '静默':
            logger.info(f"链接处理完成: {len(results)} 个")
            return
        
        if self.reply_mode == '合并发送' and len(messages) > 1:
            combined = '\n\n'.join(messages)
            await event.send(MessageChain([Comp.Plain(combined)]))
        else:
            for msg in messages:
                await event.send(MessageChain([Comp.Plain(msg)]))
    
    @filter.regex(r'.*')
    async def handle_json_card(self, event: AstrMessageEvent):
        if not self.enable_json_card_parse:
            return
        if self._is_self_message(event):
            return
        if self._is_user_blacklisted(event):
            return
        
        has_json = False
        json_data = []
        
        if hasattr(event, 'message_obj') and hasattr(event.message_obj, 'message'):
            for component in event.message_obj.message:
                if isinstance(component, Comp.Json):
                    has_json = True
                    try:
                        data = component.data
                        if isinstance(data, str):
                            data = json.loads(data)
                        json_data.append(data)
                    except:
                        pass
                elif isinstance(component, dict):
                    if component.get('type') == 'json':
                        has_json = True
                        json_data.append(component.get('data', {}))
        
        if not has_json:
            return
        
        urls = []
        for data in json_data:
            urls.extend(self._extract_urls_from_json(data))
        
        if not urls:
            return
        
        logger.info(f"🔗 从JSON卡片中提取到 {len(urls)} 个链接")
        
        results = []
        for url in urls:
            result = await self._process_url(url)
            if result.get('changes') or result.get('zhihu_info'):
                results.append(result)
        
        if not results:
            return
        
        messages = self._format_result(results)
        if not messages:
            return
        
        if self.reply_mode != '静默':
            for msg in messages:
                await event.send(MessageChain([Comp.Plain(msg)]))
    
    def _extract_urls_from_json(self, data, depth: int = 0) -> list[str]:
        """递归从JSON中提取URL"""
        if depth > 10:
            return []
        
        urls = []
        
        if isinstance(data, str):
            urls.extend(extract_urls(data))
        elif isinstance(data, dict):
            # 特殊处理QQ卡片格式
            meta = data.get('meta', {})
            if meta:
                detail_1 = meta.get('detail_1', {})
                for key in ['qqdocurl', 'url']:
                    if detail_1.get(key):
                        urls.extend(extract_urls(detail_1[key]))
            
            # 递归处理所有值
            for value in data.values():
                urls.extend(self._extract_urls_from_json(value, depth + 1))
        elif isinstance(data, list):
            for item in data:
                urls.extend(self._extract_urls_from_json(item, depth + 1))
        
        return list(set(urls))  # 去重