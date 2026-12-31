import unittest

import requests
import requests_mock

from app import create_app
from app.lib.cache import cache
from app.lib.wagtail_api import (
    WAGTAIL_NOTIFICATIONS_CACHE_KEY,
    get_wagtail_api_notifications,
)


class WagtailNotificationsTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("config.Test")
        self.app.config.update(
            WAGTAIL_API_URL="https://wagtail.example/api",
            WAGTAIL_API_KEY="test-key",
            WAGTAIL_API_CACHE_TIMEOUT=60,
        )
        with self.app.app_context():
            cache.delete(WAGTAIL_NOTIFICATIONS_CACHE_KEY)

    def tearDown(self):
        with self.app.app_context():
            cache.delete(WAGTAIL_NOTIFICATIONS_CACHE_KEY)

    def test_fetches_and_caches_notifications(self):
        data = {"global_alert": {"title": "Alert"}}
        with requests_mock.Mocker() as mock:
            endpoint = mock.get(
                "https://wagtail.example/api/globals/notifications",
                json=data,
            )

            with self.app.app_context():
                self.assertEqual(get_wagtail_api_notifications(), data)
                self.assertEqual(get_wagtail_api_notifications(), data)

            self.assertEqual(endpoint.call_count, 1)
            self.assertEqual(
                endpoint.last_request.headers["Authorization"], "Token test-key"
            )

    def test_api_failure_is_logged_and_cached_briefly(self):
        with requests_mock.Mocker() as mock:
            endpoint = mock.get(
                "https://wagtail.example/api/globals/notifications",
                [
                    {"exc": requests.Timeout("timeout")},
                    {"json": {}},
                ],
            )

            with (
                self.app.app_context(),
                self.assertLogs("app.lib.wagtail_api", level="ERROR"),
            ):
                self.assertIsNone(get_wagtail_api_notifications())
                self.assertIsNone(get_wagtail_api_notifications())
                self.assertEqual(endpoint.call_count, 1)
                cache.delete(WAGTAIL_NOTIFICATIONS_CACHE_KEY)
                self.assertEqual(get_wagtail_api_notifications(), {})
                self.assertEqual(get_wagtail_api_notifications(), {})

            self.assertEqual(endpoint.call_count, 2)

    def test_api_errors_do_not_break_pages(self):
        prefix = self.app.config["SERVICE_URL_PREFIX"]
        for api_response in ({"status_code": 500}, {"text": "invalid JSON"}):
            with (
                self.subTest(api_response=api_response),
                requests_mock.Mocker() as mock,
            ):
                with self.app.app_context():
                    cache.delete(WAGTAIL_NOTIFICATIONS_CACHE_KEY)
                mock.get(
                    "https://wagtail.example/api/globals/notifications",
                    **api_response,
                )
                with self.assertLogs("app.lib.wagtail_api", level="ERROR"):
                    response = self.app.test_client().get(f"{prefix}/")
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("tna-notification-banner", response.text)

    def test_missing_api_url_is_logged(self):
        self.app.config["WAGTAIL_API_URL"] = ""
        with (
            self.app.app_context(),
            self.assertLogs("app.lib.wagtail_api", level="ERROR"),
        ):
            self.assertIsNone(get_wagtail_api_notifications())

    def test_api_key_is_optional(self):
        self.app.config["WAGTAIL_API_KEY"] = ""
        with requests_mock.Mocker() as mock:
            endpoint = mock.get(
                "https://wagtail.example/api/globals/notifications",
                json={},
            )
            with self.app.app_context():
                self.assertEqual(get_wagtail_api_notifications(), {})
            self.assertNotIn("Authorization", endpoint.last_request.headers)
