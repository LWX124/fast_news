"""
Fast News - 数据源基类
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.schema import NewsItem, FetchResult


class BaseSource(ABC):
    """数据源基类"""

    name: str = "base"
    display_name: str = "Base Source"

    @abstractmethod
    def fetch(self, from_date: str, to_date: str, **kwargs) -> FetchResult:
        """
        抓取数据

        Args:
            from_date: 开始日期 (YYYY-MM-DD)
            to_date: 结束日期 (YYYY-MM-DD)
            **kwargs: 额外参数

        Returns:
            FetchResult 对象
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """检查数据源是否可用（API key 等）"""
        pass

    def get_api_name(self) -> Optional[str]:
        """获取当前使用的 API 名称"""
        return None

    def _create_result(
        self,
        items: List[NewsItem],
        success: bool = True,
        error: Optional[str] = None,
        api_used: Optional[str] = None
    ) -> FetchResult:
        """创建抓取结果"""
        return FetchResult(
            source=self.name,
            items=items,
            success=success,
            error=error,
            api_used=api_used or self.get_api_name(),
            fetch_time=datetime.now().isoformat()
        )

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串"""
        return datetime.strptime(date_str, '%Y-%m-%d')

    def _is_in_range(self, item_date: str, from_date: str, to_date: str) -> bool:
        """检查日期是否在范围内"""
        try:
            item_dt = datetime.fromisoformat(item_date[:10])
            from_dt = self._parse_date(from_date)
            to_dt = self._parse_date(to_date)
            return from_dt <= item_dt <= to_dt
        except ValueError:
            return True  # 无法解析时默认包含
