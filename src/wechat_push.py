# -*- coding: utf-8 -*-
"""WeChat notification module for sending alerts."""

import requests
from typing import Any

from src.config_manager import config_manager


class WechatPusher:
    """Sends alerts via WeChat using ServerChan or Enterprise WeChat bot."""

    def __init__(self) -> None:
        """Initialize the WeChat pusher."""
        self.wechat_config = config_manager.get_wechat_push()

    def push_alerts(self, alerts: list[dict[str, Any]]) -> bool:
        """Push alerts to WeChat.

        Args:
            alerts: List of alert dictionaries.

        Returns:
            True if push was successful.
        """
        if not alerts:
            return True

        message = self._build_message(alerts)

        if self._push_via_serverchan(message):
            return True

        if self._push_via_wechat_robot(message):
            return True

        return False

    def _build_message(self, alerts: list[dict[str, Any]]) -> str:
        """Build message content from alerts.

        Args:
            alerts: List of alert dictionaries.

        Returns:
            Formatted message string.
        """
        message = "📊 Investment Alerts\n\n"

        for alert in alerts:
            message += f"{alert['message']}\n\n"

        message += "Please manage your risk!"

        return message

    def _push_via_serverchan(self, message: str) -> bool:
        """Push via ServerChan.

        Args:
            message: Message content.

        Returns:
            True if push was successful.
        """
        sendkey = self.wechat_config.get("serverchan_sendkey", "")
        if not sendkey:
            return False

        try:
            url = f"https://sctapi.ftqq.com/{sendkey}.send"
            data = {"title": "Stock Monitor Alerts", "desp": message}

            response = requests.post(url, data=data, timeout=10)
            result = response.json()

            if result.get("code") == 0:
                logger.info("ServerChan push successful")
                return True
            else:
                logger.warning(f"ServerChan push failed: {result.get('message')}")
                return False

        except requests.RequestException as exc:
            logger.warning(f"ServerChan push exception: {exc}")
            return False

    def _push_via_wechat_robot(self, message: str) -> bool:
        """Push via Enterprise WeChat robot.

        Args:
            message: Message content.

        Returns:
            True if push was successful.
        """
        webhook = self.wechat_config.get("wechat_robot_webhook", "")
        if not webhook:
            return False

        try:
            data = {"msgtype": "text", "text": {"content": message}}

            response = requests.post(webhook, json=data, timeout=10)
            result = response.json()

            if result.get("errcode") == 0:
                logger.info("Enterprise WeChat bot push successful")
                return True
            else:
                logger.warning(f"Enterprise WeChat bot push failed: {result.get('errmsg')}")
                return False

        except requests.RequestException as exc:
            logger.warning(f"Enterprise WeChat bot push exception: {exc}")
            return False


# Global WeChat pusher instance
wechat_pusher = WechatPusher()


def push_alerts(alerts: list[dict[str, Any]]) -> bool:
    """Push alerts via WeChat.

    Args:
        alerts: List of alert dictionaries.

    Returns:
        True if push was successful.
    """
    return wechat_pusher.push_alerts(alerts)
