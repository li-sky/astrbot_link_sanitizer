# core/cleaners/base_cleaner.py
"""基础链接清理器 - 移除追踪参数"""
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from typing import Optional


class BaseCleaner:
    """基础清理器：移除常见的追踪参数"""
    
    TRACKING_PARAMS = [
        # UTM tracking
        'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
        'utm_ref', 'utm_psn',
        # ITM tracking  
        'itm_source', 'itm_medium', 'itm_campaign', 'itm_term', 'itm_content',
        # Referrer
        'ref_src', 'ref_url', 'ref_name', 'ref_type', 'ref_id', 'ref_page',
        'ref_page_id', 'ref_page_name', 'ref_page_type', 'ref', 'ref_',
        '_ref', 'referrer', '_from', 'from',
        # Click tracking
        'fbclid', 'gclid', 'msclkid', 'dclid', 'zanpid', 'igshid',
        'affiliate', 'aff', 'aff_id', 'trackId', 'pvid', 'spm', 'scm',
        'app_platform', 'app_version', 'app_time', 'appuid', 'click_id',
        'click_time', 'enterid', 'exportkey', 'wx_header', 'xtrack',
        'pass_ticket', 'sentry_key', 'sentry_version', 'sourceid',
        '_openstat', 'cmpid', '_ga', '_gl', 'tracking_source',
        'unique_k', 'unique', 'apptime',
        # More tracking
        '__hsfp', '__hstc', '__hssc', 'fb_action_ids', 'tracking',
        'tt_medium', 'tt_content', 'trkid', 'si',
        # Share parameters
        'share_relation', 'share_medium', 'sharesource', 'share_source',
        'shareuid', 'share_plat', 'share_from', 'share_from_user_hidden',
        'xhsshare', 'author_share', 'xsec_source', 'share_type',
        'share_id', 'share_tag', 'share_token',
        # Device info
        'device', 'device_id', 'device_type', 'device_model',
        'device_brand', 'device_os', 'devicetype', 'nettype',
        'client_type', 'device_platform', 'client_version',
        # Other common
        'timestamp', 'sign', 'signature', 'token', 'access_token',
    ]
    
    def __init__(self, custom_params: Optional[list[str]] = None):
        self.params_to_remove = self.TRACKING_PARAMS.copy()
        if custom_params:
            self.params_to_remove.extend(custom_params)
    
    def clean(self, url: str) -> dict:
        """
        清理URL中的追踪参数
        
        Args:
            url: 原始URL
            
        Returns:
            dict: {
                'original_url': 原始URL,
                'cleaned_url': 清理后的URL,
                'removed_params': 被移除的参数列表,
                'is_changed': 是否有变化
            }
        """
        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query, keep_blank_values=True)
            
            removed = []
            new_params = {}
            
            for key, values in query_params.items():
                if key.lower() in [p.lower() for p in self.params_to_remove]:
                    removed.append(key)
                else:
                    new_params[key] = values
            
            new_query = urlencode(new_params, doseq=True)
            cleaned_url = urlunparse((
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                parsed.params,
                new_query,
                parsed.fragment
            ))
            
            return {
                'original_url': url,
                'cleaned_url': cleaned_url,
                'removed_params': removed,
                'is_changed': bool(removed)
            }
        except Exception as e:
            return {
                'original_url': url,
                'cleaned_url': url,
                'removed_params': [],
                'is_changed': False,
                'error': str(e)
            }


def clean_url(url: str, custom_params: Optional[list[str]] = None) -> dict:
    """清理URL的快捷函数"""
    cleaner = BaseCleaner(custom_params)
    return cleaner.clean(url)