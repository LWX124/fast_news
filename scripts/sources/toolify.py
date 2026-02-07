"""
Fast News - Toolify 数据源
"""
import requests
import re
from typing import List, Optional
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.schema import NewsItem, Engagement
from shared.cache import get_cached, set_cached
from .base import BaseSource


class ToolifySource(BaseSource):
    """Toolify 数据源 - 网页抓取"""

    name = "toolify"
    display_name = "Toolify"

    BASE_URL = "https://www.toolify.ai"
    CATEGORIES = ['trending', 'new', 'top-rated']

    def __init__(self, category: str = 'trending', limit: int = 20):
        self.category = category
        self.limit = limit

    def is_available(self) -> bool:
        """Toolify 网页抓取始终可用"""
        return True

    def get_api_name(self) -> str:
        return "web_scrape"

    def fetch(self, from_date: str, to_date: str, **kwargs) -> 'FetchResult':
        """抓取 Toolify 数据"""
        category = kwargs.get('category', self.category)
        limit = kwargs.get('limit', self.limit)

        # 检查缓存
        cache_params = {'category': category, 'limit': limit, 'from': from_date, 'to': to_date}
        cached = get_cached(self.name, cache_params)
        if cached:
            items = [NewsItem.from_dict(item) for item in cached]
            return self._create_result(items, api_used="web_scrape (cached)")

        try:
            items = self._fetch_tools(category, limit)
            # 保存缓存
            set_cached(self.name, cache_params, [item.to_dict() for item in items])
            return self._create_result(items)
        except Exception as e:
            return self._create_result([], success=False, error=str(e))

    def _fetch_tools(self, category: str, limit: int) -> List[NewsItem]:
        """抓取工具列表"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5'
        }

        # 根据分类构建 URL
        if category == 'trending':
            url = f"{self.BASE_URL}/best-ai-tools"
        elif category == 'new':
            url = f"{self.BASE_URL}/new-ai-tools"
        else:
            url = f"{self.BASE_URL}/best-ai-tools"

        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        html = response.text

        items = self._parse_html(html, category)
        return items[:limit]

    def _parse_html(self, html: str, category: str) -> List[NewsItem]:
        """解析 HTML 提取工具信息"""
        items = []

        # 简单的正则解析（实际应使用 BeautifulSoup）
        # 查找工具卡片
        tool_pattern = r'<a[^>]*href="(/tool/[^"]+)"[^>]*>.*?<h[23][^>]*>([^<]+)</h[23]>.*?</a>'
        matches = re.findall(tool_pattern, html, re.DOTALL)

        for i, (path, name) in enumerate(matches[:50]):
            tool_url = f"{self.BASE_URL}{path}"
            items.append(NewsItem(
                id=f"toolify_{i}_{path.replace('/', '_')}",
                source=self.name,
                title=name.strip(),
                url=tool_url,
                date=datetime.now().strftime('%Y-%m-%d'),
                metadata={
                    'category': category,
                    'path': path
                }
            ))

        # 如果正则没匹配到，尝试其他模式
        if not items:
            # 备用解析逻辑
            title_pattern = r'class="[^"]*tool[^"]*"[^>]*>.*?<[^>]*>([^<]+)<'
            titles = re.findall(title_pattern, html, re.DOTALL)
            for i, title in enumerate(titles[:30]):
                title = title.strip()
                if title and len(title) > 2:
                    items.append(NewsItem(
                        id=f"toolify_{i}",
                        source=self.name,
                        title=title,
                        url=self.BASE_URL,
                        date=datetime.now().strftime('%Y-%m-%d'),
                        metadata={'category': category}
                    ))

        return items
