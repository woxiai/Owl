"""微信推送渠道 — 通过 Server酱 推送"""

import httpx
from typing import Dict, Any

from services.signal.pusher.base import BasePusher


class WeChatPusher(BasePusher):
    """微信推送（Server酱）"""

    channel_name = "wechat"
    server_chan_url = "https://sctapi.ftqq.com/{sendkey}.send"

    async def send(self, recipient: str, title: str, content: str, config: Dict[str, Any]) -> bool:
        """通过 Server酱 发送微信推送"""
        sendkey = config.get("key", "")
        if not sendkey:
            return False

        url = self.server_chan_url.format(sendkey=sendkey)
        payload = {
            "title": title,
            "desp": content,
        }

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(url, json=payload)
                return resp.status_code == 200
        except Exception:
            return False
