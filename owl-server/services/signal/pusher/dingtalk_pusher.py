"""钉钉推送渠道 — 通过 Webhook 发送"""

import httpx
from typing import Dict, Any

from services.signal.pusher.base import BasePusher


class DingTalkPusher(BasePusher):
    """钉钉推送"""

    channel_name = "dingtalk"

    async def send(self, recipient: str, title: str, content: str, config: Dict[str, Any]) -> bool:
        """通过钉钉 Webhook 发送消息"""
        webhook = config.get("webhook", "")
        if not webhook:
            return False

        payload = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"### {title}\n\n{content}",
            },
        }

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(webhook, json=payload)
                data = resp.json()
                return data.get("errcode") == 0
        except Exception:
            return False
