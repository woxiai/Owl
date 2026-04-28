"""推送渠道基类"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BasePusher(ABC):
    """推送渠道基类"""

    channel_name: str = "base"

    @abstractmethod
    async def send(self, recipient: str, title: str, content: str, config: Dict[str, Any]) -> bool:
        """发送推送消息"""
        ...

    async def is_in_dnd(self, dnd_start: Optional[str], dnd_end: Optional[str]) -> bool:
        """判断当前是否在免打扰时段"""
        if not dnd_start or not dnd_end:
            return False

        from datetime import datetime, time
        now = datetime.now().time()
        start = time.fromisoformat(dnd_start)
        end = time.fromisoformat(dnd_end)

        if start <= end:
            return start <= now <= end
        else:
            return now >= start or now <= end
