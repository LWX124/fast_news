"""
Fast News - Reddit 数据源
"""
import requests
from typing import List, Optional
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.schema import NewsItem, Engagement
from shared.config import get_api_key, get_available_api, get_sources_config
from shared.cache import get_cached, set_cached
from .base import BaseSource


class RedditSource(BaseSource):
    """Reddit 数据源 - 支持多种 API"""

    name = "reddit"
    display_name = "Reddit"

    DEFAULT_SUBREDDITS = [
        "technology",
        "programming",
        "MachineLearning",
        "artificial",
        "LocalLLaMA",
        "ChatGPT",
        "ClaudeAI"
    ]

    def __init__(self, subreddits: Optional[List[str]] = None, limit: int = 25):
        self.subreddits = subreddits or self.DEFAULT_SUBREDDITS
        self.limit = limit
        self._access_token = None

    def is_available(self) -> bool:
        """Reddit 公开 JSON API 始终可用"""
        return True

    def get_api_name(self) -> Optional[str]:
        return get_available_api(self.name)

    def fetch(self, from_date: str, to_date: str, **kwargs) -> 'FetchResult':
        """抓取 Reddit 数据"""
        subreddits = kwargs.get('subreddits', self.subreddits)
        limit = kwargs.get('limit', self.limit)

        # 检查缓存
        cache_params = {'subreddits': subreddits, 'limit': limit, 'from': from_date, 'to': to_date}
        cached = get_cached(self.name, cache_params)
        if cached:
            items = [NewsItem.from_dict(item) for item in cached]
            return self._create_result(items, api_used="cached")

        api = self.get_api_name()

        try:
            if api == 'oauth':
                items = self._fetch_oauth(subreddits, limit, from_date, to_date)
            else:
                # 默认使用公开 JSON API
                items = self._fetch_public_json(subreddits, limit, from_date, to_date)

            # 保存缓存
            set_cached(self.name, cache_params, [item.to_dict() for item in items])
            return self._create_result(items, api_used=api or 'public_json')
        except Exception as e:
            # 尝试降级到公开 API
            if api == 'oauth':
                try:
                    items = self._fetch_public_json(subreddits, limit, from_date, to_date)
                    set_cached(self.name, cache_params, [item.to_dict() for item in items])
                    return self._create_result(items, api_used='public_json (fallback)')
                except Exception as e2:
                    return self._create_result([], success=False, error=f"OAuth failed: {e}, Public JSON failed: {e2}")
            return self._create_result([], success=False, error=str(e))

    def _fetch_public_json(
        self,
        subreddits: List[str],
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """使用公开 JSON API 抓取"""
        items = []
        per_sub_limit = max(5, limit // len(subreddits))

        for subreddit in subreddits:
            try:
                url = f"https://www.reddit.com/r/{subreddit}/hot.json"
                headers = {'User-Agent': 'FastNews/0.1'}
                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()
                data = response.json()

                for post in data.get('data', {}).get('children', [])[:per_sub_limit]:
                    post_data = post.get('data', {})
                    item = self._parse_post(post_data, subreddit)
                    if item and self._is_in_range(item.date, from_date, to_date):
                        items.append(item)
            except Exception:
                continue

        # 按分数排序
        items.sort(key=lambda x: x.engagement.score if x.engagement else 0, reverse=True)
        return items[:limit]

    def _fetch_oauth(
        self,
        subreddits: List[str],
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """使用 OAuth API 抓取"""
        if not self._access_token:
            self._authenticate()

        items = []
        per_sub_limit = max(5, limit // len(subreddits))

        headers = {
            'Authorization': f'Bearer {self._access_token}',
            'User-Agent': 'FastNews/0.1'
        }

        for subreddit in subreddits:
            try:
                url = f"https://oauth.reddit.com/r/{subreddit}/hot"
                response = requests.get(
                    url,
                    headers=headers,
                    params={'limit': per_sub_limit},
                    timeout=10
                )
                response.raise_for_status()
                data = response.json()

                for post in data.get('data', {}).get('children', []):
                    post_data = post.get('data', {})
                    item = self._parse_post(post_data, subreddit)
                    if item and self._is_in_range(item.date, from_date, to_date):
                        items.append(item)
            except Exception:
                continue

        items.sort(key=lambda x: x.engagement.score if x.engagement else 0, reverse=True)
        return items[:limit]

    def _authenticate(self) -> None:
        """OAuth 认证"""
        client_id = get_api_key('reddit_client_id')
        client_secret = get_api_key('reddit_client_secret')

        if not client_id or not client_secret:
            raise ValueError("Reddit OAuth credentials not configured")

        auth = requests.auth.HTTPBasicAuth(client_id, client_secret)
        data = {'grant_type': 'client_credentials'}
        headers = {'User-Agent': 'FastNews/0.1'}

        response = requests.post(
            'https://www.reddit.com/api/v1/access_token',
            auth=auth,
            data=data,
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        self._access_token = response.json().get('access_token')

    def _parse_post(self, post_data: dict, subreddit: str) -> Optional[NewsItem]:
        """解析帖子数据"""
        post_id = post_data.get('id')
        if not post_id:
            return None

        # 转换时间戳
        created_utc = post_data.get('created_utc', 0)
        date_str = datetime.fromtimestamp(created_utc).isoformat()

        # 构建 URL
        permalink = post_data.get('permalink', '')
        url = f"https://reddit.com{permalink}" if permalink else post_data.get('url', '')

        return NewsItem(
            id=f"reddit_{post_id}",
            source=self.name,
            title=post_data.get('title', ''),
            url=url,
            date=date_str,
            author=post_data.get('author'),
            content=post_data.get('selftext', '')[:500] if post_data.get('selftext') else None,
            engagement=Engagement(
                score=post_data.get('score', 0),
                comments=post_data.get('num_comments', 0),
                likes=post_data.get('ups', 0)
            ),
            metadata={
                'subreddit': subreddit,
                'is_self': post_data.get('is_self', False),
                'link_flair_text': post_data.get('link_flair_text')
            }
        )
