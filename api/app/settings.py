"""Server-side settings shared by the API, worker and operator commands."""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from email_validator import EmailNotValidError, validate_email

ReadSetting = Callable[[str], str | None]
PLACEHOLDER = re.compile(r"example|placeholder|replace.?me|changeme|your[-_]", re.I)


class ConfigurationError(ValueError):
    """Settings cannot be used without operator correction."""


def setting(name: str) -> str | None:
    return os.getenv(name)


def required(read: ReadSetting, name: str, pattern: str | None = None) -> str:
    value = (read(name) or "").strip()
    if (
        not value
        or PLACEHOLDER.search(value)
        or (pattern and not re.fullmatch(pattern, value))
    ):
        raise ConfigurationError(f"Invalid or missing {name}")
    return value


def email(value: str, name: str, *, production: bool) -> str:
    try:
        return validate_email(
            value, check_deliverability=False, test_environment=not production
        ).normalized
    except EmailNotValidError:
        raise ConfigurationError(f"Invalid or missing {name}") from None


def web_url(value: str, name: str, *, origin: bool = False, dsn: bool = False) -> str:
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or "." not in parsed.hostname
            or parsed.hostname.endswith((".test", ".local", ".invalid"))
            or parsed.query
            or parsed.fragment
            or parsed.password
            or bool(parsed.username) != dsn
            or (origin and parsed.path not in ("", "/"))
            or (dsn and not re.fullmatch(r"/\d+", parsed.path))
        ):
            raise ValueError
        _ = parsed.port
    except ValueError:
        raise ConfigurationError(f"Invalid or missing {name}") from None
    return value.rstrip("/")


@dataclass(frozen=True)
class Settings:
    environment: str
    app_host: str
    database_url: str = field(repr=False)
    build_sha: str
    admin_email: str = field(repr=False)
    csrf_secret: str = field(repr=False)
    sentry_dsn: str | None = field(default=None, repr=False)
    worker_deployment_id: str | None = None
    mail_from: str | None = field(default=None, repr=False)
    stripe_secret_key: str | None = field(default=None, repr=False)
    stripe_webhook_secret: str = field(default="", repr=False)
    api_host: str = "http://127.0.0.1:8000"
    postmark_token: str | None = field(default=None, repr=False)

    seal_key: bytes = field(default=bytes(32), repr=False)

    @property
    def production(self) -> bool:
        return self.environment == "production"

    @property
    def worker_heartbeat_key(self) -> str:
        if self.worker_deployment_id is None:
            return self.build_sha
        return f"{self.build_sha}:{self.worker_deployment_id}"

    def require_local(self) -> None:
        if self.production:
            raise ConfigurationError(
                "This command is available only in development or test"
            )

    @classmethod
    def load(cls, read: ReadSetting = setting) -> Settings:
        environment = read("APP_ENV")
        if environment is None or environment not in {
            "development",
            "test",
            "production",
        }:
            raise ConfigurationError("Invalid APP_ENV")
        production = environment == "production"
        worker_deployment_id = None
        if production or read("WORKER_DEPLOYMENT_ID") is not None:
            worker_deployment_id = required(
                read, "WORKER_DEPLOYMENT_ID", r"[A-Za-z0-9_-]{22}"
            )
        for name, prefix in (
            ("STRIPE_SECRET_KEY", r"(?:sk|rk)_test_[A-Za-z0-9]{16,}"),
            ("STRIPE_WEBHOOK_SECRET", r"whsec_[A-Za-z0-9]{16,}"),
        ):
            if production or read(name) is not None:
                required(read, name, prefix)
        database = (
            required(read, "DATABASE_URL")
            if production
            else (
                read("DATABASE_URL")
                or "postgresql://lotline:lotline@127.0.0.1:5432/lotline"
            )
        )
        try:
            parsed = urlsplit(database)
            if parsed.scheme not in {
                "postgres",
                "postgresql",
                "postgresql+psycopg",
            } or not (parsed.hostname and parsed.path.strip("/")):
                raise ValueError
            _ = parsed.port
        except ValueError:
            raise ConfigurationError("Invalid DATABASE_URL") from None
        if not production:
            return cls(
                environment,
                (read("APP_HOST") or "http://127.0.0.1:3000").rstrip("/"),
                database,
                read("BUILD_SHA") or "development",
                email(
                    read("ADMIN_EMAIL") or "admin@lotline.test",
                    "ADMIN_EMAIL",
                    production=False,
                ),
                read("CSRF_SECRET") or "local-development-csrf-key",
                stripe_webhook_secret=(
                    read("STRIPE_WEBHOOK_SECRET") or "local-payment-fixture"
                ).strip(),
                api_host=(read("API_HOST") or "http://127.0.0.1:8000").rstrip("/"),
                seal_key=bytes.fromhex(read("SEAL_KEY") or "00" * 32),
                worker_deployment_id=worker_deployment_id,
            )

        for name in ("ADMIN_EMAIL", "SUPPORT_EMAIL", "SENTRY_ALERT_EMAIL"):
            email(required(read, name), name, production=True)
        for name in (
            "FINGERPRINT_REPO_TOKEN",
            "R2_ACCESS_KEY_ID",
            "R2_SECRET_ACCESS_KEY",
        ):
            required(read, name)
        seal_key = required(read, "SEAL_KEY", r"[a-fA-F0-9]{64}")
        required(read, "R2_ACCOUNT_ID", r"[a-fA-F0-9]{32}")
        private_bucket = required(read, "R2_BUCKET", r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")
        if private_bucket == required(
            read, "R2_PUBLIC_BUCKET", r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]"
        ):
            raise ConfigurationError("R2_BUCKET must be separate from R2_PUBLIC_BUCKET")
        required(read, "FINGERPRINT_REPO", r"[\w.-]+/[\w.-]+")
        app_host = web_url(required(read, "APP_HOST"), "APP_HOST", origin=True)
        web_url(required(read, "R2_PUBLIC_BASE_URL"), "R2_PUBLIC_BASE_URL")
        return cls(
            environment,
            app_host,
            database,
            required(read, "BUILD_SHA", r"[a-f0-9]{40}"),
            email(required(read, "ADMIN_EMAIL"), "ADMIN_EMAIL", production=True),
            required(read, "CSRF_SECRET", r"[a-fA-F0-9]{64}"),
            web_url(required(read, "SENTRY_DSN_API"), "SENTRY_DSN_API", dsn=True),
            worker_deployment_id=worker_deployment_id,
            seal_key=bytes.fromhex(seal_key),
            mail_from=email(required(read, "MAIL_FROM"), "MAIL_FROM", production=True),
            api_host=web_url(required(read, "API_HOST"), "API_HOST", origin=True),
            stripe_webhook_secret=required(read, "STRIPE_WEBHOOK_SECRET"),
            stripe_secret_key=required(read, "STRIPE_SECRET_KEY"),
            postmark_token=required(read, "POSTMARK_API_TOKEN"),
        )


def command_environment(**updates: str) -> dict[str, str]:
    return {**os.environ, **updates}
