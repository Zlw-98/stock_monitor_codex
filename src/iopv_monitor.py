# -*- coding: utf-8 -*-
"""ETF IOPV (Indicative Optimized Portfolio Value) premium/discount monitor."""

import requests
from dataclasses import dataclass
from typing import Any, Optional

from src.config_manager import config_manager


@dataclass
class PremiumResult:
    """Result of IOPV premium check."""

    code: str
    name: str
    premium_percent: Optional[float]
    threshold_percent: float
    should_pause_investment: bool
    reason: str


class IOPVMonitor:
    """Monitors ETF IOPV premium/discount status."""

    def __init__(self) -> None:
        """Initialize the IOPV monitor."""
        self.cfg = config_manager.get_iopv_monitor_config()

    @staticmethod
    def _normalize_percent(raw: Any) -> Optional[float]:
        """Normalize percentage value from various formats.

        Args:
            raw: Raw value from API.

        Returns:
            Normalized percentage or None.
        """
        if raw is None:
            return None

        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None

        abs_value = abs(value)
        if abs_value <= 30:
            return value
        if abs_value <= 3000:
            return value / 100
        if abs_value <= 300000:
            return value / 10000
        return None

    @staticmethod
    def _normalize_price(raw: Any) -> Optional[float]:
        """Normalize price value from various formats.

        Args:
            raw: Raw value from API.

        Returns:
            Normalized price or None.
        """
        if raw is None:
            return None

        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None

        if value <= 0:
            return None
        if value > 10000:
            return value / 10000
        if value > 1000:
            return value / 1000
        if value > 100:
            return value / 100
        return value

    @staticmethod
    def _secid(code: str) -> str:
        """Convert stock code to East Money secid format.

        Args:
            code: Stock code.

        Returns:
            East Money secid.
        """
        return f"1.{code}" if code.startswith("5") or code.startswith("6") else f"0.{code}"

    def _fetch_raw_quote(self, code: str) -> dict[str, Any]:
        """Fetch raw quote from East Money API.

        Args:
            code: Stock code.

        Returns:
            Raw quote data dictionary.
        """
        fields = [
            "f43",  # last price
            "f60",  # pre close
            "f292",
            "f293",
            "f294",
            "f295",
            "f296",  # possible premium/iopv related fields
            "f428",
            "f429",
            "f430",
            "f431",  # possible premium/iopv fields
        ]
        params = {"secid": self._secid(code), "fields": ",".join(fields)}
        url = "https://push2.eastmoney.com/api/qt/stock/get"

        try:
            resp = requests.get(url, params=params, timeout=10)
            return resp.json().get("data") or {}
        except requests.RequestException:
            return {}

    def get_premium_status(
        self, code: Optional[str] = None, name: Optional[str] = None
    ) -> PremiumResult:
        """Get premium/discount status for an ETF.

        Args:
            code: ETF code.
            name: ETF name.

        Returns:
            PremiumResult with status.
        """
        code = code or str(self.cfg.get("symbol", "513650"))
        name = name or str(self.cfg.get("name", "标普500ETF南方"))
        threshold = float(self.cfg.get("premium_threshold", 3.0))
        enabled = bool(self.cfg.get("enabled", True))
        pause_on_high = bool(self.cfg.get("pause_on_high_premium", True))

        if not enabled:
            return PremiumResult(code, name, None, threshold, False, "IOPV monitoring disabled")

        try:
            raw = self._fetch_raw_quote(code)
            premium_candidates = [
                raw.get("f292"),
                raw.get("f293"),
                raw.get("f294"),
                raw.get("f295"),
                raw.get("f296"),
                raw.get("f428"),
                raw.get("f429"),
                raw.get("f430"),
                raw.get("f431"),
            ]

            premium: Optional[float] = None
            for candidate in premium_candidates:
                normalized = self._normalize_percent(candidate)
                if normalized is not None and -30 <= normalized <= 30:
                    premium = normalized
                    break

            if premium is None:
                price = self._normalize_price(raw.get("f43"))
                possible_iopv = [self._normalize_price(raw.get("f293")), self._normalize_price(raw.get("f429"))]
                iopv = next((v for v in possible_iopv if v is not None and v > 0), None)
                if price and iopv:
                    premium = (price - iopv) / iopv * 100

            if premium is None:
                return PremiumResult(
                    code, name, None, threshold, False, "Failed to get reliable IOPV premium data"
                )

            should_pause = pause_on_high and premium >= threshold
            if should_pause:
                reason = (
                    f"{name} current premium ~{premium:.2f}% >= {threshold:.2f}%, "
                    "recommend pausing monthly investment and switching to cash management"
                )
            else:
                reason = f"{name} current premium ~{premium:.2f}% < {threshold:.2f}%, proceed as planned"

            return PremiumResult(code, name, round(premium, 2), threshold, should_pause, reason)

        except Exception as exc:
            return PremiumResult(code, name, None, threshold, False, f"IOPV fetch failed: {exc}")


# Global IOPV monitor instance
iopv_monitor = IOPVMonitor()
