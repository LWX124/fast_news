"""
Fast News - 数据源注册
"""
from typing import Dict, Type, List

from .base import BaseSource
from .x_api import XSource
from .reddit import RedditSource
from .hackernews import HackerNewsSource
from .producthunt import ProductHuntSource
from .toolify import ToolifySource


# 数据源注册表
SOURCE_REGISTRY: Dict[str, Type[BaseSource]] = {
    'x': XSource,
    'reddit': RedditSource,
    'hackernews': HackerNewsSource,
    'producthunt': ProductHuntSource,
    'toolify': ToolifySource,
}


def get_source(name: str, **kwargs) -> BaseSource:
    """获取数据源实例"""
    source_class = SOURCE_REGISTRY.get(name)
    if not source_class:
        raise ValueError(f"Unknown source: {name}")
    return source_class(**kwargs)


def get_all_sources(**kwargs) -> List[BaseSource]:
    """获取所有数据源实例"""
    return [cls(**kwargs.get(name, {})) for name, cls in SOURCE_REGISTRY.items()]


def get_available_sources() -> List[str]:
    """获取所有可用的数据源名称"""
    return list(SOURCE_REGISTRY.keys())


__all__ = [
    'BaseSource',
    'XSource',
    'RedditSource',
    'HackerNewsSource',
    'ProductHuntSource',
    'ToolifySource',
    'SOURCE_REGISTRY',
    'get_source',
    'get_all_sources',
    'get_available_sources',
]
