"""邮件推送渠道"""

import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any

from services.signal.pusher.base import BasePusher
from config.settings import settings


class EmailPusher(BasePusher):
    """邮件推送"""

    channel_name = "email"

    async def send(self, recipient: str, title: str, content: str, config: Dict[str, Any]) -> bool:
        """发送邮件"""
        smtp_config = {
            "host": config.get("smtp_host") or settings.email.smtp_host,
            "port": int(config.get("smtp_port") or settings.email.smtp_port),
            "username": config.get("smtp_user") or settings.email.smtp_user,
            "password": config.get("smtp_password") or settings.email.smtp_password,
            "use_tls": config.get("use_tls", settings.email.smtp_use_tls),
        }

        if not smtp_config["host"] or not smtp_config["username"]:
            return False

        message = MIMEMultipart()
        message["From"] = smtp_config["username"]
        message["To"] = recipient
        message["Subject"] = title
        message.attach(MIMEText(content, "html", "utf-8"))

        try:
            await aiosmtplib.send(
                message,
                hostname=smtp_config["host"],
                port=smtp_config["port"],
                username=smtp_config["username"],
                password=smtp_config["password"],
                use_tls=smtp_config["use_tls"],
            )
            return True
        except Exception:
            return False
