from unittest.mock import patch

import pytest
from flask import session, url_for

from app import create_app
from app.session_management import invalidate_existing_session


@pytest.fixture
def app():
    return create_app("config.Test")


def test_sets_version_for_session_without_one_and_preserves_existing_data(app):
    with app.test_request_context("/"):
        session["form_data"] = {"some-key": "some-value"}

        result = invalidate_existing_session()

        assert result is None
        assert (
            session["_session_invalidation_version"]
            == app.config["SESSION_INVALIDATION_VERSION"]
        )
        assert session["form_data"] == {"some-key": "some-value"}


def test_preserves_session_when_version_matches(app):
    with app.test_request_context("/"):
        session["_session_invalidation_version"] = app.config[
            "SESSION_INVALIDATION_VERSION"
        ]
        session["form_data"] = {"some-key": "some-value"}

        invalidate_existing_session()

        assert (
            session["_session_invalidation_version"]
            == app.config["SESSION_INVALIDATION_VERSION"]
        )
        assert session["form_data"] == {"some-key": "some-value"}


def test_clears_outdated_session_and_redirects_to_start(app):
    with app.test_request_context("/"):
        session["_session_invalidation_version"] = (
            app.config["SESSION_INVALIDATION_VERSION"] - 1
        )
        session["form_data"] = {"some-key": "some-value"}

        with patch("app.session_management.redirect") as mock_redirect:
            invalidate_existing_session()

        assert session.get("form_data") is None
        assert (
            session["_session_invalidation_version"]
            == app.config["SESSION_INVALIDATION_VERSION"]
        )
        mock_redirect.assert_called_once_with(url_for("main.start"))


def test_does_not_change_session_for_excluded_endpoint(app):
    with app.test_request_context("/healthcheck/live/"):
        session["_session_invalidation_version"] = (
            app.config["SESSION_INVALIDATION_VERSION"] - 1
        )
        session["form_data"] = {"some-key": "some-value"}

        result = invalidate_existing_session()

        assert result is None
        assert session["_session_invalidation_version"] == (
            app.config["SESSION_INVALIDATION_VERSION"] - 1
        )
        assert session["form_data"] == {"some-key": "some-value"}
