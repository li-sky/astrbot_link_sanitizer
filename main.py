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
from astrbot.api.event import AstrMessageEvent, filter
import astrbot.api.message_components as Comp
from astrbot.api.star import Context, Star, register

from .core.cleaners import BaseCleaner, BilibiliCleaner, XiaohongshuCleaner, ZhihuCleaner
from .core.resolvers import resolve_short_url, parse_zhihu_url
from .core.common import extract_urls, is_short_url


@register("astrbot_link_sanitizer", "assistant", "链接清理与解析插件", "1.0.0")
class LinkSanitizerPlugin(Star):
    """链接清理与解析插件主类"""
    
    def __init__(self, context: Context, config: AstrBotConfig | dict | None = None):
        super().__init__(context)
        self.config = config or {}
        self._load_config()
        
        # 初始化清理器
        self.base_cleaner = BaseCleaner(self.custom_tracking_params)
        self.bili_cleaner = BilibiliCleaner(self.custom_tracking_params)
        self.xhs_cleaner = XiaohongshuCleaner(self.custom_tracking_params)
        self.zhihu_cleaner = ZhihuCleaner(self.custom_tracking_params)
        
        logger.info(f"🔗 LinkSanitizer 插件已加载 - 清理:{self.enable_auto_clean}, 短链:{self.enable_shortlink_resolve}, 知乎:{self.enable_zhihu_parse}")
    
    def _load_config(self):
        """加载配置"""
        # 基础开关
        self.enable_auto_clean = bool(self._get_config('enable_auto_clean', True))
        self.enable_shortlink_resolve = bool(self._get_config('enable_shortlink_resolve', True))
        self.enable_zhihu_parse = bool(self._get_config('enable_zhihu_parse', True))
        self.enable_json_card_parse = bool(self._get_config('enable_json_card_parse', True))
        
        # 回复模式
        self.reply_mode = str(self._get_config('reply_mode', '合并发送'))
        self.include_original_link = bool(self._get_config('include_original_link', False))
        self.max_preview_length = int(self._get_config('max_preview_length', 500))
        
        # 自定义参数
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
        """检查是否是自己发送的消息"""
        try:
            return str(event.get_sender_id()) == str(event.get_self_id())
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
            if self.enable_zhihu_parse and 'zhihu.com' in parsed.netloc:
                result['is_zhihu'] = True
                zhihu_result = await parse_zhihu_url(url, self.max_preview_length)
                if zhihu_result.get('title'):
                    result['zhihu_info'] = zhihu_result
                    
        except Exception as e:
            logger.warning(f"处理URL失败 {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _format_result(self, results: list[dict]) -> list[str]:
        """格式化处理结果"""
        messages = []
        
        for result in results:
            parts = []
            
            # 如果是知乎，显示详细信息
            if result.get('zhihu_info'):
                zhihu = result['zhihu_info']
                parts.append(f"📝 {zhihu.get('title', '未知标题')}")
                
                if zhihu.get('author'):
                    parts.append(f"👤 作者: {zhihu['author']}")
                
                if zhihu.get('excerpt'):
                    parts.append(f"📄 {zhihu['excerpt']}")
                
                if zhihu.get('vote_count'):
                    parts.append(f"👍 {zhihu['vote_count']} 赞同")
            
            # 显示清理后的链接
            if result.get('cleaned_url') and result['cleaned_url'] != result['original_url']:
                if self.include_original_link:
                    parts.append(f"原始: {result['original_url']}")
                parts.append(f"清理后: {result['cleaned_url']}")
            
            # 显示短链接解析结果
            if result.get('is_short') and result.get('resolved_url'):
                parts.append(f"解析后: {result['resolved_url']}")
            
            if parts:
                messages.append('\n'.join(parts))
        
        return messages
    
    @filter.regex(r'https?://[^\s]+')
    async def handle_url_message(self, event: AstrMessageEvent):
        """处理包含URL的消息"""
        if self._is_self_message(event):
            return
        
        # 获取消息文本
        text = event.message_str
        if not text:
            return
        
        # 提取URL
        urls = extract_urls(text)
        if not urls:
            return
        
        logger.info(f"🔗 检测到 {len(urls)} 个链接")
        
        # 处理每个URL
        results = []
        for url in urls:
            result = await self._process_url(url)
            if result.get('changes') or result.get('zhihu_info'):
                results.append(result)
        
        if not results:
            return
        
        # 格式化并发送结果
        messages = self._format_result(results)
        if not messages:
            return
        
        # 根据回复模式发送
        if self.reply_mode == '静默':
            logger.info(f"链接处理完成: {len(results)} 个")
            return
        
        if self.reply_mode == '合并发送' and len(messages) > 1:
            # 合并转发
            chain = []
            for msg in messages:
                chain.append(Comp.Plain(msg))
            await event.send(chain)
        else:
            # 单独发送
            for msg in messages:
                await event.send(Comp.Plain(msg))
    
    @filter.regex(r'.*')
    async def handle_json_card(self, event: AstrMessageEvent):
        """处理JSON卡片消息"""
        if not self.enable_json_card_parse:
            return
        if self._is_self_message(event):
            return
        
        # 检查是否有JSON组件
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
        
        # 从JSON中提取URL
        urls = []
        for data in json_data:
            urls.extend(self._extract_urls_from_json(data))
        
        if not urls:
            return
        
        logger.info(f"🔗 从JSON卡片中提取到 {len(urls)} 个链接")
        
        # 处理URL
        results = []
        for url in urls:
            result = await self._process_url(url)
            if result.get('changes') or result.get('zhihu_info'):
                results.append(result)
        
        if not results:
            return
        
        # 发送结果
        messages = self._format_result(results)
        if not messages:
            return
        
        if self.reply_mode != '静默':
            for msg in messages:
                await event.send(Comp.Plain(msg))
    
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