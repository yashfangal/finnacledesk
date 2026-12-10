"""The business date (Module 4).

Every date rule uses APP_NOW from .env as "today", never the computer's clock.
"""

import os
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

APP_NOW_MESSAGE = (
    "APP_NOW is missing or unreadable. Add it to .env as an ISO date and time "
    "with its offset, for example APP_NOW=2026-12-09T14:45:00+05:30."
)


class AppNowError(Exception):
    """APP_NOW is missing, empty, unreadable or has no offset."""


def get_app_now() -> datetime:
    """Return APP_NOW as a datetime with its own offset, or raise AppNowError."""
    value = (os.getenv("APP_NOW") or "").strip()
    if not value:
        raise AppNowError(APP_NOW_MESSAGE)
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        raise AppNowError(APP_NOW_MESSAGE) from None
    if moment.tzinfo is None:
        raise AppNowError(APP_NOW_MESSAGE)
    return moment
