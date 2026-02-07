"""
Fast News - 数据模型定义
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class Engagement:
    """互动数据"""
    score: Optional[int] = None
    comments: Optional[int] = None
    likes: Optional[int] = None
    reposts: Optional[int] = None
    views: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in {
            'score': self.score,
            'comments': self.comments,
            'likes': self.likes,
            'reposts': self.reposts,
            'views': self.views
        }.items() if v is not None}


@dataclass
class NewsItem:
    """新闻条目"""
    id: str
    source: str  # x, reddit, hackernews, producthunt, toolify
    title: str
    url: str
    date: str  # ISO format YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS
    author: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    category: Optional[str] = None
    engagement: Optional[Engagement] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        result = {
            'id': self.id,
            'source': self.source,
            'title': self.title,
            'url': self.url,
            'date': self.date,
        }
        if self.author:
            result['author'] = self.author
        if self.content:
            result['content'] = self.content
        if self.summary:
            result['summary'] = self.summary
        if self.category:
            result['category'] = self.category
        if self.engagement:
            result['engagement'] = self.engagement.to_dict()
        if self.metadata:
            result['metadata'] = self.metadata
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NewsItem':
        engagement = None
        if 'engagement' in data:
            engagement = Engagement(**data['engagement'])
        return cls(
            id=data['id'],
            source=data['source'],
            title=data['title'],
            url=data['url'],
            date=data['date'],
            author=data.get('author'),
            content=data.get('content'),
            summary=data.get('summary'),
            category=data.get('category'),
            engagement=engagement,
            metadata=data.get('metadata', {})
        )


@dataclass
class FetchResult:
    """抓取结果"""
    source: str
    items: List[NewsItem]
    success: bool
    error: Optional[str] = None
    api_used: Optional[str] = None
    fetch_time: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'source': self.source,
            'items': [item.to_dict() for item in self.items],
            'success': self.success,
            'error': self.error,
            'api_used': self.api_used,
            'fetch_time': self.fetch_time,
            'count': len(self.items)
        }


@dataclass
class Report:
    """聚合报告"""
    range_from: str
    range_to: str
    generated_at: str
    results: Dict[str, FetchResult]  # source -> FetchResult
    total_items: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'range_from': self.range_from,
            'range_to': self.range_to,
            'generated_at': self.generated_at,
            'total_items': self.total_items,
            'sources': {k: v.to_dict() for k, v in self.results.items()}
        }

    def all_items(self) -> List[NewsItem]:
        """获取所有新闻条目"""
        items = []
        for result in self.results.values():
            items.extend(result.items)
        return items

    def items_by_date(self) -> Dict[str, List[NewsItem]]:
        """按日期分组"""
        by_date: Dict[str, List[NewsItem]] = {}
        for item in self.all_items():
            date = item.date[:10]  # YYYY-MM-DD
            if date not in by_date:
                by_date[date] = []
            by_date[date].append(item)
        return by_date
