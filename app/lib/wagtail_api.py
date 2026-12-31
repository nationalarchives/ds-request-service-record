import logging

from flask import current_app
from requests import RequestException
from tna_utilities.api import ApiError
from tna_utilities.wagtail.notifications import TNAWagtailNotifications

from app.lib.cache import cache

logger = logging.getLogger(__name__)

WAGTAIL_NOTIFICATIONS_CACHE_KEY = "request_service_record_wagtail_notifications"
FAILURE_CACHE_TIMEOUT = 30


def get_wagtail_api_notifications() -> dict | None:
    """Fetch Wagtail notifications, caching successful responses and failures."""
    cached = cache.get(WAGTAIL_NOTIFICATIONS_CACHE_KEY)
    if cached is not None:
        return cached["data"]

    try:
        data = TNAWagtailNotifications(
            current_app.config["WAGTAIL_API_URL"],
            current_app.config["WAGTAIL_API_KEY"],
        ).get_all()
    except (ApiError, RequestException, ValueError) as exc:
        logger.error("Failed to fetch Wagtail API notifications: %s", exc)
        cache.set(
            WAGTAIL_NOTIFICATIONS_CACHE_KEY,
            {"data": None},
            timeout=FAILURE_CACHE_TIMEOUT,
        )
        return None

    cache.set(
        WAGTAIL_NOTIFICATIONS_CACHE_KEY,
        {"data": data},
        timeout=current_app.config["WAGTAIL_API_CACHE_TIMEOUT"],
    )
    return data
