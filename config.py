import json
import os
import tomllib

from flask import current_app
from redis import Redis

from app.lib.util import strtobool


class Features:
    """Feature flags shared by all environments."""


class Production(Features):
    ENVIRONMENT_NAME: str = os.environ.get("ENVIRONMENT_NAME", "production")
    CONTAINER_IMAGE: str = os.environ.get("CONTAINER_IMAGE", "")
    BUILD_VERSION: str = os.environ.get("BUILD_VERSION", "")
    TNA_FRONTEND_VERSION: str = ""
    try:
        package_lock_json_path = os.path.join(
            os.path.realpath(os.path.dirname(__file__)),
            "package-lock.json",
        )
        with open(package_lock_json_path) as package_json:
            data = json.load(package_json)
            TNA_FRONTEND_VERSION: str = (
                data.get("packages", {})
                .get("node_modules/@nationalarchives/frontend", {})
                .get("version", "")
            )
    except Exception:
        current_app.logger.exception("Error reading the version of TNA Frontend")
    TNA_FRONTEND_JINJA_VERSION = ""
    try:
        poetry_lock_toml_path = os.path.join(
            os.path.realpath(os.path.dirname(__file__)),
            "poetry.lock",
        )
        with open(poetry_lock_toml_path, "rb") as poetry_lock_toml:
            data = tomllib.load(poetry_lock_toml)
            for package in data.get("package", []):
                if package.get("name") == "tna-frontend-jinja":
                    TNA_FRONTEND_JINJA_VERSION = package.get("version", "")
                    break
    except Exception:
        current_app.logger.exception("Error reading the version of TNA Frontend Jinja")

    PROXY_DEPTH: int = int(os.environ.get("PROXY_DEPTH", "0"))

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "")

    DEBUG: bool = False

    SENTRY_DSN: str = os.getenv("SENTRY_DSN", "")
    SENTRY_SAMPLE_RATE: float = float(os.getenv("SENTRY_SAMPLE_RATE", "0.1"))

    SERVICE_URL_PREFIX: str = "/request-a-military-service-record"

    COOKIE_DOMAIN: str = os.environ.get("COOKIE_DOMAIN", ".nationalarchives.gov.uk")
    COOKIE_PREFERENCES_URL: str = os.environ.get("COOKIE_PREFERENCES_URL", "/cookies/")

    CSP_REPORT_URI: str = os.environ.get("CSP_REPORT_URI", "")
    if CSP_REPORT_URI and BUILD_VERSION:
        CSP_REPORT_URI += f"&sentry_release={BUILD_VERSION}" if BUILD_VERSION else ""
    CONTENT_SECURITY_POLICY = {  # noqa: RUF012
        "connect-src": os.environ.get("CSP_CONNECT_SRC", "").split(","),
        "font-src": os.environ.get("CSP_FONT_SRC", "").split(","),
        "form-action": os.environ.get("CSP_FORM_ACTION", "'self'").split(","),
        "frame-src": os.environ.get("CSP_FRAME_SRC", "").split(","),
        "img-src": os.environ.get("CSP_IMG_SRC", "").split(","),
        "media-src": os.environ.get("CSP_MEDIA_SRC", "").split(","),
        "report-uri": CSP_REPORT_URI,
        "script-src": os.environ.get("CSP_SCRIPT_SRC", "").split(","),
        "style-src": os.environ.get("CSP_STYLE_SRC", "").split(","),
        "worker-src": os.environ.get("CSP_WORKER_SRC", "").split(","),
    }
    FORCE_HTTPS: bool = strtobool(os.getenv("FORCE_HTTPS", "False"))

    CACHE_TYPE: str = "FileSystemCache"
    CACHE_DEFAULT_TIMEOUT: int = int(os.environ.get("CACHE_DEFAULT_TIMEOUT", "300"))
    CACHE_IGNORE_ERRORS: bool = True
    CACHE_DIR: str = os.environ.get("CACHE_DIR", "/tmp")
    CACHE_REDIS_URL: str = os.environ.get("CACHE_REDIS_URL", "")

    WAGTAIL_API_URL: str = os.environ.get("WAGTAIL_API_URL", "")
    WAGTAIL_API_KEY: str = os.environ.get("WAGTAIL_API_KEY", "")
    WAGTAIL_API_CACHE_TIMEOUT: int = int(
        os.environ.get("WAGTAIL_API_CACHE_TIMEOUT", "900")
    )

    GA4_ID: str = os.environ.get("GA4_ID", "")

    GOV_UK_PAY_API_KEY: str = os.environ.get("GOV_UK_PAY_API_KEY", "")
    GOV_UK_PAY_API_URL: str = os.environ.get("GOV_UK_PAY_API_URL", "")
    GOV_UK_PAY_RETURN_URL_SCHEME: str = "https"

    SQLALCHEMY_DATABASE_URI: str = os.environ.get("SQLALCHEMY_DATABASE_URI", "")
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = strtobool(
        os.environ.get("SQLALCHEMY_TRACK_MODIFICATIONS", "False")
    )

    PERMANENT_SESSION_LIFETIME: int = int(
        os.environ.get("PERMANENT_SESSION_LIFETIME", "86400")
    )

    # Session settings
    #
    # Increment SESSION_INVALIDATION_VERSION to invalidate existing user
    # sessions. The new value becomes the current version for all users.
    #
    # This static value is intentionally maintained in code rather than an
    # environment variable, so that the intended feature/release change triggers
    # session invalidation wihout changing environment variables through the
    # deployment process in the AWS parameter store.
    #
    # IMPORTANT: Increment this value to invalidate all existing user sessions.
    # Only change when required as part of a feature/release.
    SESSION_INVALIDATION_VERSION = 1

    SESSION_COOKIE_NAME: str = "ds_request_service_record_session_v1"
    SESSION_COOKIE_PATH: str = SERVICE_URL_PREFIX
    SESSION_COOKIE_SECURE: bool = True
    SESSION_REDIS_URL: str = os.environ.get("SESSION_REDIS_URL", "")
    if SESSION_REDIS_URL:
        SESSION_TYPE: str = "redis"
        SESSION_REDIS = Redis.from_url(SESSION_REDIS_URL)

    AWS_DEFAULT_REGION: str = os.environ.get("AWS_DEFAULT_REGION", "eu-west-2")
    S3_ENDPOINT: str = os.environ.get("S3_ENDPOINT", "")
    S3_ACCESS_KEY_ID: str = os.environ.get("S3_ACCESS_KEY_ID", "")
    S3_SECRET_ACCESS_KEY: str = os.environ.get("S3_SECRET_ACCESS_KEY", "")
    PROOF_OF_DEATH_BUCKET_NAME: str = os.environ.get("PROOF_OF_DEATH_BUCKET_NAME", "")
    PROOF_OF_DEATH_HOLDING_PREFIX: str = os.environ.get(
        "PROOF_OF_DEATH_HOLDING_PREFIX", "holding/"
    )
    PROOF_OF_DEATH_SUBMITTED_PREFIX: str = os.environ.get(
        "PROOF_OF_DEATH_SUBMITTED_PREFIX", "submitted/"
    )
    MAX_UPLOAD_ATTEMPTS: int = int(os.environ.get("MAX_UPLOAD_ATTEMPTS", "3"))

    EMAIL_FROM: str = os.environ.get("EMAIL_FROM", "")
    EMAIL_FROM_NAME: str = os.environ.get("EMAIL_FROM_NAME", "")
    DYNAMICS_INBOX: str = os.environ.get("DYNAMICS_INBOX", "")

    DELIVERY_FEE_API_URL: str = (
        os.environ.get("RECORD_COPYING_SERVICE_API_URL", "") + "GetDeliveryPrice"
    )
    COUNTRY_API_URL: str = (
        os.environ.get("RECORD_COPYING_SERVICE_API_URL", "") + "GetCountry"
    )
    MOD_COPYING_API_URL: str = os.environ.get("MOD_COPYING_API_URL", "")


class Staging(Production):
    DEBUG: bool = strtobool(os.getenv("DEBUG", "False"))

    SENTRY_SAMPLE_RATE: float = float(os.getenv("SENTRY_SAMPLE_RATE", "1"))

    CACHE_DEFAULT_TIMEOUT: int = int(os.environ.get("CACHE_DEFAULT_TIMEOUT", "60"))


class Develop(Production):
    DEBUG: bool = strtobool(os.getenv("DEBUG", "False"))

    SENTRY_SAMPLE_RATE: float = float(os.getenv("SENTRY_SAMPLE_RATE", "0"))

    CACHE_DEFAULT_TIMEOUT: int = int(os.environ.get("CACHE_DEFAULT_TIMEOUT", "1"))

    SESSION_COOKIE_SECURE: bool = strtobool(os.getenv("SESSION_COOKIE_SECURE", "True"))

    GOV_UK_PAY_RETURN_URL_SCHEME: str = os.getenv(
        "GOV_UK_PAY_RETURN_URL_SCHEME", "https"
    )


class Test(Production):
    ENVIRONMENT_NAME = "test"

    PROOF_OF_DEATH_BUCKET_NAME: str = "test-proof-of-death"

    SECRET_KEY: str = "abc123"
    DEBUG: bool = True
    TESTING: bool = True
    EXPLAIN_TEMPLATE_LOADING: bool = True

    SENTRY_DSN: str = ""
    SENTRY_SAMPLE_RATE: float = 0

    CACHE_TYPE: str = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT: int = 1

    FORCE_HTTPS: bool = False

    COUNTRY_API_URL: str = "http://mock-record-copying-service-api:8080/GetCountry"
    DELIVERY_FEE_API_URL: str = (
        "http://mock-record-copying-service-api:8080/GetDeliveryPrice"
    )
