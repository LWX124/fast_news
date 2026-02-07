"""
Fast News - ProductHunt 数据源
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


class ProductHuntSource(BaseSource):
    """ProductHunt 数据源 - 使用 GraphQL API"""

    name = "producthunt"
    display_name = "ProductHunt"

    GRAPHQL_URL = "https://api.producthunt.com/v2/api/graphql"

    def __init__(self, limit: int = 20):
        self.limit = limit

    def is_available(self) -> bool:
        """检查 API key 是否配置"""
        return bool(get_api_key('producthunt_api_key'))

    def get_api_name(self) -> Optional[str]:
        return get_available_api(self.name)

    def fetch(self, from_date: str, to_date: str, **kwargs) -> 'FetchResult':
        """抓取 ProductHunt 数据"""
        limit = kwargs.get('limit', self.limit)

        # 检查缓存
        cache_params = {'limit': limit, 'from': from_date, 'to': to_date}
        cached = get_cached(self.name, cache_params)
        if cached:
            items = [NewsItem.from_dict(item) for item in cached]
            return self._create_result(items, api_used="graphql (cached)")

        api_key = get_api_key('producthunt_api_key')
        if not api_key:
            # 尝试网页抓取作为降级方案
            try:
                items = self._fetch_web_scrape(limit, from_date, to_date)
                set_cached(self.name, cache_params, [item.to_dict() for item in items])
                return self._create_result(items, api_used='web_scrape')
            except Exception as e:
                return self._create_result(
                    [],
                    success=False,
                    error=f"ProductHunt API key not configured and web scrape failed: {e}"
                )

        try:
            items = self._fetch_graphql(api_key, limit, from_date, to_date)
            set_cached(self.name, cache_params, [item.to_dict() for item in items])
            return self._create_result(items, api_used='graphql')
        except Exception as e:
            return self._create_result([], success=False, error=str(e))

    def _fetch_graphql(
        self,
        api_key: str,
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """使用 GraphQL API 抓取"""
        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

        query = """
        query GetPosts($first: Int!, $postedAfter: DateTime, $postedBefore: DateTime) {
            posts(first: $first, postedAfter: $postedAfter, postedBefore: $postedBefore, order: VOTES) {
                edges {
                    node {
                        id
                        name
                        tagline
                        url
                        votesCount
                        commentsCount
                        createdAt
                        makers {
                            name
                            username
                        }
                        topics {
                            edges {
                                node {
                                    name
                                }
                            }
                        }
                    }
                }
            }
        }
        """

        variables = {
            'first': limit,
            'postedAfter': f'{from_date}T00:00:00Z',
            'postedBefore': f'{to_date}T23:59:59Z'
        }

        response = requests.post(
            self.GRAPHQL_URL,
            headers=headers,
            json={'query': query, 'variables': variables},
            timeout=15
        )
        response.raise_for_status()
        data = response.json()

        items = []
        edges = data.get('data', {}).get('posts', {}).get('edges', [])

        for edge in edges:
            node = edge.get('node', {})
            items.append(self._parse_product(node))

        return items

    def _fetch_web_scrape(
        self,
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """网页抓取降级方案"""
        # 简单的网页抓取实现
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }

        response = requests.get(
            'https://www.producthunt.com/',
            headers=headers,
            timeout=15
        )
        response.raise_for_status()

        # 这里需要解析 HTML，简化实现返回空列表
        # 实际实现需要使用 BeautifulSoup 等库
        return []

    def _parse_product(self, node: dict) -> NewsItem:
        """解析产品数据"""
        product_id = node.get('id', '')
        makers = node.get('makers', [])
        maker_names = [m.get('name', '') for m in makers[:3]]
        topics = node.get('topics', {}).get('edges', [])
        topic_names = [t.get('node', {}).get('name', '') for t in topics[:3]]

        return NewsItem(
            id=f"ph_{product_id}",
            source=self.name,
            title=node.get('name', ''),
            url=node.get('url', ''),
            date=node.get('createdAt', ''),
            author=', '.join(maker_names) if maker_names else None,
            summary=node.get('tagline', ''),
            engagement=Engagement(
                score=node.get('votesCount', 0),
                comments=node.get('commentsCount', 0)
            ),
            metadata={
                'tagline': node.get('tagline'),
                'topics': topic_names,
                'makers': maker_names
            }
        )
