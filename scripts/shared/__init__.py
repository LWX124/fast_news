"""
Fast News - Shared utilities
"""
from .schema import NewsItem, Engagement, FetchResult, Report
from .config import (
    get_skill_path,
    get_settings,
    get_sources_config,
    get_categories_config,
    get_obsidian_config,
    get_api_key,
    is_source_available,
    get_available_api,
    get_data_path,
    load_state,
    save_state
)
from .cache import (
    get_cached,
    set_cached,
    clear_cache,
    clear_expired_cache
)

__all__ = [
    'NewsItem',
    'Engagement',
    'FetchResult',
    'Report',
    'get_skill_path',
    'get_settings',
    'get_sources_config',
    'get_categories_config',
    'get_obsidian_config',
    'get_api_key',
    'is_source_available',
    'get_available_api',
    'get_data_path',
    'load_state',
    'save_state',
    'get_cached',
    'set_cached',
    'clear_cache',
    'clear_expired_cache',
]
