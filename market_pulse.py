"""Question selection and budget checks for the Market Pulse Challenge."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Iterable
from urllib.request import Request, urlopen

from bot_helpers import has_forecast_history

MARKET_PULSE_TOURNAMENT_ID = "market-pulse-26q4"
MIN_OPENROUTER_CREDIT = Decimal("1.50")

# Only the forecast standing at close is scored, so forecast late and once.
# Runs are 4 hours apart, which leaves many retries inside the window.
FORECAST_WINDOW = timedelta(hours=72)


def openrouter_available_credit() -> Decimal:
    request = Request(
        "https://openrouter.ai/api/v1/credits",
        headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
    )
    with urlopen(request, timeout=15) as response:
        credits = json.load(response, parse_float=Decimal, parse_int=Decimal)["data"]
    return credits["total_credits"] - credits["total_usage"]


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def select_market_pulse_questions(
    questions: Iterable[Any], now: datetime | None = None
) -> list[Any]:
    """Pick unforecast questions closing within the window, soonest first."""
    current = _as_utc(now or datetime.now(timezone.utc))
    selected = []
    for question in questions:
        if question.close_time is None:
            continue
        time_left = _as_utc(question.close_time) - current
        if not timedelta(0) < time_left <= FORECAST_WINDOW:
            continue

        if not has_forecast_history(question):
            selected.append(question)
    return sorted(selected, key=lambda q: _as_utc(q.close_time))
