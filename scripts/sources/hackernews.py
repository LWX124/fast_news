"""
Fast News - HackerNews 数据源
"""
import requests
from typing import List, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.schema import NewsItem, Engagement
from shared.cache import get_cached, set_cached
from .base import BaseSource


class HackerNewsSource(BaseSource):
    """HackerNews 数据源 - 使用 Firebase API"""

    name = "hackernews"
    display_name = "HackerNews"

    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    ENDPOINTS = {
        'top': 'topstories',
        'new': 'newstories',
        'best': 'beststories',
        'ask': 'askstories',
        'show': 'showstories'
    }

    def __init__(self, story_type: str = 'top', limit: int = 30):
        self.story_type = story_type
        self.limit = limit

    def is_available(self) -> bool:
        """HackerNews API 是公开的，始终可用"""
        return True

    def get_api_name(self) -> str:
        return "firebase"

    def fetch(self, from_date: str, to_date: str, **kwargs) -> 'FetchResult':
        """抓取 HackerNews 数据"""
        story_type = kwargs.get('story_type', self.story_type)
        limit = kwargs.get('limit', self.limit)

        # 检查缓存
        cache_params = {'story_type': story_type, 'limit': limit, 'from': from_date, 'to': to_date}
        cached = get_cached(self.name, cache_params)
        if cached:
            items = [NewsItem.from_dict(item) for item in cached]
            return self._create_result(items, api_used="firebase (cached)")

        try:
            items = self._fetch_stories(story_type, limit, from_date, to_date)
            # 保存缓存
            set_cached(self.name, cache_params, [item.to_dict() for item in items])
            return self._create_result(items)
        except Exception as e:
            return self._create_result([], success=False, error=str(e))

    def _fetch_stories(
        self,
        story_type: str,
        limit: int,
        from_date: str,
        to_date: str
    ) -> List[NewsItem]:
        """抓取故事列表"""
        endpoint = self.ENDPOINTS.get(story_type, 'topstories')
        url = f"{self.BASE_URL}/{endpoint}.json"

        response = requests.get(url, timeout=10)
        response.raise_for_status()
        story_ids = response.json()[:limit * 2]  # 多取一些以便过滤

        items = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {
                executor.submit(self._fetch_item, story_id): story_id
                for story_id in story_ids
            }
            for future in as_completed(futures):
                try:
                    item = future.result()
                    if item and self._is_in_range(item.date, from_date, to_date):
                        items.append(item)
                        if len(items) >= limit:
                            break
                except Exception:
                    continue

        # 按分数排序
        items.sort(key=lambda x: x.engagement.score if x.engagement else 0, reverse=True)
        return items[:limit]

    def _fetch_item(self, item_id: int) -> Optional[NewsItem]:
        """抓取单个条目"""
        url = f"{self.BASE_URL}/item/{item_id}.json"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()

        if not data or data.get('deleted') or data.get('dead'):
            return None

        # 转换时间戳
        timestamp = data.get('time', 0)
        date_str = datetime.fromtimestamp(timestamp).isoformat()

        # 构建 URL
        item_url = data.get('url', f"https://news.ycombinator.com/item?id={item_id}")

        return NewsItem(
            id=f"hn_{item_id}",
            source=self.name,
            title=data.get('title', ''),
            url=item_url,
            date=date_str,
            author=data.get('by'),
            engagement=Engagement(
                score=data.get('score', 0),
                comments=data.get('descendants', 0)
            ),
            metadata={
                'type': data.get('type'),
                'hn_id': item_id
            }
        )
