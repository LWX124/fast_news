"""
Fast News - 配置和环境管理
"""
import os
import json
from pathlib import Path
from typing import Dict, Any, Optional


def get_skill_path() -> Path:
    """获取 skill 根目录"""
    return Path(__file__).parent.parent.parent


def load_json_config(filename: str) -> Dict[str, Any]:
    """加载 JSON 配置文件"""
    config_path = get_skill_path() / 'config' / filename
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def get_settings() -> Dict[str, Any]:
    """获取主配置"""
    return load_json_config('settings.json')


def get_sources_config() -> Dict[str, Any]:
    """获取数据源配置"""
    return load_json_config('sources.json')


def get_categories_config() -> Dict[str, Any]:
    """获取分类配置"""
    return load_json_config('categories.json')


def get_obsidian_config() -> Dict[str, Any]:
    """获取 Obsidian 配置"""
    return load_json_config('obsidian.json')


def get_api_key(key_name: str) -> Optional[str]:
    """
    获取 API Key
    优先级: 环境变量 > 配置文件
    """
    # 环境变量名转换: xai_api_key -> XAI_API_KEY
    env_name = key_name.upper()
    env_value = os.environ.get(env_name)
    if env_value:
        return env_value

    # 从配置文件读取
    settings = get_settings()
    api_keys = settings.get('api_keys', {})
    config_value = api_keys.get(key_name)
    if config_value:
        return config_value

    return None


def is_source_available(source: str) -> bool:
    """检查数据源是否可用（API key 已配置）"""
    sources_config = get_sources_config()
    source_config = sources_config.get(source, {})
    apis = source_config.get('apis', {})

    for api_name, api_config in apis.items():
        requires = api_config.get('requires', [])
        if not requires:
            # 不需要 API key
            return True
        # 检查是否所有必需的 key 都已配置
        if all(get_api_key(key) for key in requires):
            return True

    return False


def get_available_api(source: str) -> Optional[str]:
    """获取可用的 API（按优先级）"""
    sources_config = get_sources_config()
    source_config = sources_config.get(source, {})
    apis = source_config.get('apis', {})

    # 按优先级排序
    sorted_apis = sorted(
        apis.items(),
        key=lambda x: x[1].get('priority', 999)
    )

    for api_name, api_config in sorted_apis:
        requires = api_config.get('requires', [])
        if not requires:
            return api_name
        if all(get_api_key(key) for key in requires):
            return api_name

    return None


def get_data_path() -> Path:
    """获取数据目录"""
    data_path = get_skill_path() / 'data'
    data_path.mkdir(exist_ok=True)
    return data_path


def get_cache_path() -> Path:
    """获取缓存目录"""
    cache_path = get_data_path() / 'cache'
    cache_path.mkdir(exist_ok=True)
    return cache_path


def get_state_file() -> Path:
    """获取状态文件路径"""
    return get_data_path() / 'state.json'


def load_state() -> Dict[str, Any]:
    """加载状态"""
    state_file = get_state_file()
    if state_file.exists():
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'seen_urls': [], 'last_fetch': {}}


def save_state(state: Dict[str, Any]) -> None:
    """保存状态"""
    state_file = get_state_file()
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
