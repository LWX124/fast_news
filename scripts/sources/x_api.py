"""
Fast News - X (Twitter) 数据源
"""
import requests
from typing import List, Optional
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.schema import NewsItem, Engagement
from shared.config import get_api_key, get_available_api
from shared.cache import get_cached, set_cached
from .base import BaseSource


class XSource(BaseSource):
    """X (Twitter) 数据源 - 支持 xAI API 和 Twitter API v2"""

    name = "x"
    display_name = "X (Twitter)"

    XAI_BASE_URL = "https://api.x.ai/v1"
    TWITTER_BASE_URL = "https://api.twitter.com/2"

    def __init__(self, query: Optional[str] = None, limit: int = 20):
        self.query = query or "AI OR LLM OR Claude OR GPT"
        self.limit = limit

    def is_available(self) -> bool:
        """检查是否有可用的 API"""
        return bool(get_api_key('xai_api_key') or get_api_key('twitter_bearer_token'))

    def get_api_name(self) -> Optional[str]:
        return get_available_api(self.name)

    def fetch(self, from_date: str, to_date: str, **kwargs) -> 'FetchResult':
        """抓取 X 数据"""
        query = kwargs.get('query', self.query)
        limit = kwargs.get('limit', self.limit)

        # 检查缓存
        cache_params = {'query': query, 'limit': limit, 'from': from_date, 'to': to_date}
        cached = get_cached(self.name, cache_params)
        if cached:
            items = [NewsItem.from_dict(item) for item in cached]
            return self._create_result(items, api_used="cached")

        api = self.get_api_name()

        try:
            if api == 'xai':
                items = self._fetch_xai(query, limit, from_date, to_date)
            elif api == 'twitter_v2':
                items = self._fetch_twitter_v2(query, limit, from_date, to_date)
            else:
                return self._create_result(
                    [],
                    success=False,
                    error="No X/Twitter API configured. Set XAI_API_KEY or TWITTER_BEARER_TOKEN."
                )

            # 保存缓存
            set_cached(self.name, cache_params, [item.to_dict() for item in items])
            return self._create_result(items, api_used=api)
        except Exception as e:
            # 尝试降级
            if api == 'xai' and get_api_key('twitter_bearer_token'):
                try:
                    items = self._fetch_twitter_v2(query, limit, from_date, to_date)
                    set_cached(self.name, cache_params, [item.to_dict() for item in items])
                    return self._create_result(items, api_used='twitter_v2 (fallback)')
                except Exception as e2:
                    return self._create_result([], success=False, error=f"xAI failed: {e}, Twitter failed: {e2}")
            return self._create_result([], success=False, error=str(e))

    def _fetch_xai(
        self,
        query: str,
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """使用 xAI API 抓取（通过 x_search 工具）"""
        api_key = get_api_key('xai_api_key')
        if not api_key:
            raise ValueError("xAI API key not configured")

        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

        # xAI 的 chat completions with x_search tool
        payload = {
            'model': 'grok-3',
            'messages': [
                {
                    'role': 'user',
                    'content': f'Search X/Twitter for recent posts about: {query}. Return the top {limit} most relevant posts from {from_date} to {to_date}. For each post, provide: tweet ID, author username, text content, date, likes count, retweet count, reply count.'
                }
            ],
            'tools': [
                {
                    'type': 'function',
                    'function': {
                        'name': 'x_search',
                        'description': 'Search X/Twitter posts'
                    }
                }
            ]
        }

        response = requests.post(
            f"{self.XAI_BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()

        # 解析响应（这里需要根据实际 xAI API 响应格式调整）
        items = self._parse_xai_response(data, from_date, to_date)
        return items[:limit]

    def _fetch_twitter_v2(
        self,
        query: str,
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """使用 Twitter API v2 抓取"""
        bearer_token = get_api_key('twitter_bearer_token')
        if not bearer_token:
            raise ValueError("Twitter bearer token not configured")

        headers = {
            'Authorization': f'Bearer {bearer_token}'
        }

        params = {
            'query': f'{query} -is:retweet lang:en',
            'max_results': min(limit, 100),
            'start_time': f'{from_date}T00:00:00Z',
            'end_time': f'{to_date}T23:59:59Z',
            'tweet.fields': 'created_at,public_metrics,author_id',
            'expansions': 'author_id',
            'user.fields': 'username,name'
        }

        response = requests.get(
            f"{self.TWITTER_BASE_URL}/tweets/search/recent",
            headers=headers,
            params=params,
            timeout=15
        )
        response.raise_for_status()
        data = response.json()

        return self._parse_twitter_response(data)

    def _parse_xai_response(self, data: dict, from_date: str, to_date: str) -> List[NewsItem]:
        """解析 xAI API 响应"""
        items = []
        # 根据实际 xAI 响应格式解析
        # 这里是示例实现，需要根据实际 API 调整
        choices = data.get('choices', [])
        if choices:
            content = choices[0].get('message', {}).get('content', '')
            # 解析内容中的推文信息
            # 实际实现需要根据 xAI 返回格式调整

        return items

    def _parse_twitter_response(self, data: dict) -> List[NewsItem]:
        """解析 Twitter API v2 响应"""
        items = []
        tweets = data.get('data', [])
        users = {u['id']: u for u in data.get('includes', {}).get('users', [])}

        for tweet in tweets:
            tweet_id = tweet.get('id')
            author_id = tweet.get('author_id')
            author = users.get(author_id, {})
            metrics = tweet.get('public_metrics', {})

            items.append(NewsItem(
                id=f"x_{tweet_id}",
                source=self.name,
                title=tweet.get('text', '')[:100],
                url=f"https://twitter.com/{author.get('username', 'i')}/status/{tweet_id}",
                date=tweet.get('created_at', ''),
                author=f"@{author.get('username', '')}",
                content=tweet.get('text', ''),
                engagement=Engagement(
                    likes=metrics.get('like_count', 0),
                    reposts=metrics.get('retweet_count', 0),
                    comments=metrics.get('reply_count', 0)
                ),
                metadata={
                    'author_name': author.get('name'),
                    'author_id': author_id
                }
            ))

        return items
