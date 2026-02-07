"""
Fast News - 缓存管理
"""
import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Any, Dict

from .config import get_cache_path, get_sources_config


def get_cache_key(source: str, params: Dict[str, Any]) -> str:
    """生成缓存键"""
    param_str = json.dumps(params, sort_keys=True)
    hash_str = hashlib.md5(f"{source}:{param_str}".encode()).hexdigest()[:12]
    return f"{source}_{hash_str}"


def get_cache_file(cache_key: str) -> Path:
    """获取缓存文件路径"""
    return get_cache_path() / f"{cache_key}.json"


def get_cache_ttl(source: str) -> int:
    """获取缓存 TTL（分钟）"""
    sources_config = get_sources_config()
    source_config = sources_config.get(source, {})
    return source_config.get('cache_ttl_minutes', 30)


def is_cache_valid(cache_file: Path, ttl_minutes: int) -> bool:
    """检查缓存是否有效"""
    if not cache_file.exists():
        return False

    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        cached_at = data.get('cached_at')
        if not cached_at:
            return False

        cached_time = datetime.fromisoformat(cached_at)
        expiry_time = cached_time + timedelta(minutes=ttl_minutes)
        return datetime.now() < expiry_time
    except (json.JSONDecodeError, ValueError):
        return False


def get_cached(source: str, params: Dict[str, Any]) -> Optional[Any]:
    """获取缓存数据"""
    cache_key = get_cache_key(source, params)
    cache_file = get_cache_file(cache_key)
    ttl = get_cache_ttl(source)

    if is_cache_valid(cache_file, ttl):
        with open(cache_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('data')

    return None


def set_cached(source: str, params: Dict[str, Any], data: Any) -> None:
    """设置缓存"""
    cache_key = get_cache_key(source, params)
    cache_file = get_cache_file(cache_key)

    cache_data = {
        'source': source,
        'params': params,
        'cached_at': datetime.now().isoformat(),
        'data': data
    }

    with open(cache_file, 'w', encoding='utf-8') as f:
        json.dump(cache_data, f, ensure_ascii=False, indent=2)


def clear_cache(source: Optional[str] = None) -> int:
    """清理缓存，返回清理的文件数"""
    cache_path = get_cache_path()
    count = 0

    for cache_file in cache_path.glob('*.json'):
        if source:
            if cache_file.name.startswith(f"{source}_"):
                cache_file.unlink()
                count += 1
        else:
            cache_file.unlink()
            count += 1

    return count


def clear_expired_cache() -> int:
    """清理过期缓存"""
    cache_path = get_cache_path()
    sources_config = get_sources_config()
    count = 0

    for cache_file in cache_path.glob('*.json'):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            source = data.get('source', '')
            ttl = sources_config.get(source, {}).get('cache_ttl_minutes', 30)

            if not is_cache_valid(cache_file, ttl):
                cache_file.unlink()
                count += 1
        except (json.JSONDecodeError, ValueError):
            cache_file.unlink()
            count += 1

    return count
