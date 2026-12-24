"""Make a production dump and confirm it is stored in a private R2 bucket."""

import hashlib
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import uuid4

import boto3
import httpx
from botocore.exceptions import BotoCoreError, ClientError
from psycopg import ProgrammingError
from psycopg.conninfo import conninfo_to_dict

from app.db.engine import database_url
from app.settings import (
    ConfigurationError,
    Settings,
    command_environment,
    required,
    setting,
)


class BackupError(RuntimeError):
    pass


def _result(response: dict[str, Any]) -> dict[str, Any]:
    result = response.get("result")
    if response.get("success") is not True or not isinstance(result, dict):
        raise BackupError("R2 bucket privacy could not be confirmed")
    return result


def confirm_private(
    managed_domain: dict[str, Any], custom_domains: dict[str, Any]
) -> None:
    managed = _result(managed_domain)
    domains = _result(custom_domains).get("domains")
    if (
        managed.get("enabled") is not False
        or not isinstance(domains, list)
        or any(
            not isinstance(domain, dict) or domain.get("enabled") is not False
            for domain in domains
        )
    ):
        raise BackupError("R2 bucket is public or its privacy could not be confirmed")


def confirm_upload(head: dict[str, Any], size: int, digest: str) -> None:
    if (
        size <= 0
        or head.get("ContentLength") != size
        or head.get("Metadata", {}).get("sha256") != digest
    ):
        raise BackupError("Uploaded dump size or digest could not be confirmed")


def dump_environment(settings: Settings, service_file: Path) -> dict[str, str]:
    service = "lotline-backup"
    connection = database_url(settings, "postgresql")
    try:
        parameters = conninfo_to_dict(connection.render_as_string(hide_password=False))
    except ProgrammingError:
        raise BackupError("Invalid PostgreSQL backup connection settings") from None

    lines = [f"[{service}]"]
    for name, parameter in parameters.items():
        if parameter is None:
            continue
        value = str(parameter)
        line = f"{name}={value}"
        # libpq reads one parameter per line and strips trailing whitespace.
        if (
            name == "service"
            or value != value.rstrip()
            or any(character in value for character in "\r\n\0")
            or len(line.encode()) > 1021
        ):
            raise BackupError("Unsupported PostgreSQL backup connection setting")
        lines.append(line)
    service_file.touch(mode=0o600, exist_ok=False)
    service_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    environment = command_environment(
        PGSERVICE=service, PGSERVICEFILE=str(service_file)
    )
    environment.pop("DATABASE_URL", None)
    return environment


def backup(settings: Settings) -> str:
    if not settings.production:
        raise BackupError("The operator backup requires APP_ENV=production")
    account = required(setting, "R2_ACCOUNT_ID", r"[a-fA-F0-9]{32}")
    bucket = required(setting, "R2_BUCKET", r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")
    token = required(setting, "R2_BUCKET_READ_TOKEN")
    control = f"https://api.cloudflare.com/client/v4/accounts/{account}/r2/buckets/{bucket}/domains"
    upload = boto3.client(
        "s3",
        endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
        region_name="auto",
        aws_access_key_id=required(setting, "R2_ACCESS_KEY_ID"),
        aws_secret_access_key=required(setting, "R2_SECRET_ACCESS_KEY"),
    )
    pg_dump = shutil.which("pg_dump")
    if pg_dump is None:
        raise BackupError(
            "Install pg_dump matching the production PostgreSQL major version"
        )
    key = f"postgres/{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{uuid4().hex}.dump"
    with httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=15) as api:

        def verify_privacy() -> None:
            managed = api.get(f"{control}/managed").raise_for_status().json()
            custom = api.get(f"{control}/custom").raise_for_status().json()
            if not isinstance(managed, dict) or not isinstance(custom, dict):
                raise BackupError("Invalid R2 privacy response")
            confirm_private(managed, custom)

        verify_privacy()
        with TemporaryDirectory(prefix="lotline-backup-") as directory:
            dump = Path(directory) / "database.dump"
            dump_env = dump_environment(settings, Path(directory) / "pg_service.conf")
            subprocess.run(  # noqa: S603 - absolute pg_dump executable, no shell, credentials in a private service file
                [
                    pg_dump,
                    "--no-password",
                    "--format=custom",
                    "--file",
                    str(dump),
                ],
                env=dump_env,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            with dump.open("rb") as contents:
                digest = hashlib.file_digest(contents, "sha256").hexdigest()
            upload.upload_file(
                str(dump), bucket, key, ExtraArgs={"Metadata": {"sha256": digest}}
            )
            head = upload.head_object(Bucket=bucket, Key=key)
            confirm_upload(dict(head), dump.stat().st_size, digest)
        verify_privacy()
    return key


if __name__ == "__main__":
    try:
        print(backup(Settings.load()))
    except (BackupError, ConfigurationError) as error:
        raise SystemExit(str(error)) from None
    except (
        BotoCoreError,
        ClientError,
        httpx.HTTPError,
        ValueError,
        OSError,
        subprocess.CalledProcessError,
    ):
        raise SystemExit(
            "Production backup failed before private storage could be confirmed"
        ) from None
