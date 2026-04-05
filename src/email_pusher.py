# -*- coding: utf-8 -*-
"""Email pusher module for sending daily reports in Chinese."""

import smtplib
from datetime import datetime
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from src.config_manager import config_manager
from src.logger import logger
from src.report_generator import report_generator


class EmailPusher:
    """Sends daily investment reports via email."""

    def __init__(self) -> None:
        """Initialize the email pusher."""
        self.email_config = config_manager.get_email_config()

    def send_daily_report(self, report_data: dict[str, Any]) -> bool:
        """Send daily report via email.

        Args:
            report_data: Report data dictionary.

        Returns:
            True if send was successful.
        """
        try:
            subject = f"【投资监控日报】{datetime.now().strftime('%Y-%m-%d')} 持仓分析"
            body = self._build_report_body(report_data)

            return self._send_email(subject, body)

        except Exception as exc:
            logger.error(f"Failed to send email: {exc}")
            return False

    def _build_report_body(self, report_data: dict[str, Any]) -> str:
        """Build report body.

        Args:
            report_data: Report data dictionary.

        Returns:
            Report content string.
        """
        return report_generator.generate_daily_report(report_data)

    def _send_email(self, subject: str, body: str) -> bool:
        """Send email.

        Args:
            subject: Email subject.
            body: Email body.

        Returns:
            True if send was successful.
        """
        try:
            smtp_server = self.email_config.get("smtp_server", "smtp.qq.com")
            smtp_port = self.email_config.get("smtp_port", 465)
            sender_email = self.email_config.get("sender_email", "")
            sender_password = self.email_config.get("sender_password", "")
            receiver_email = self.email_config.get("receiver_email", "374186226@qq.com")

            if not sender_email or not sender_password:
                logger.warning("Email configuration incomplete")
                return False

            msg = MIMEMultipart("alternative")
            msg["From"] = sender_email
            msg["To"] = receiver_email
            msg["Subject"] = Header(subject, "utf-8")

            text_part = MIMEText(body, "plain", "utf-8")
            msg.attach(text_part)

            with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
                server.login(sender_email, sender_password)
                server.send_message(msg)

            logger.info("Email sent successfully")
            return True

        except smtplib.SMTPException as exc:
            logger.error(f"Email send failed: {exc}")
            return False


# Global email pusher instance
email_pusher = EmailPusher()
