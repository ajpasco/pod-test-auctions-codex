"""Stamp the Python release artifact and load its revision at startup."""

import re
from dataclasses import replace
from pathlib import Path

from app.settings import ConfigurationError, Settings, required, setting

REVISION_FILE = Path(__file__).with_name("_built_revision.txt")
REVISION_PATTERN = r"[a-f0-9]{40}"


def load_artifact_settings() -> Settings:
    settings = Settings.load()
    if not settings.production:
        return settings
    error = "Missing or invalid API build revision"
    try:
        revision = REVISION_FILE.read_text(encoding="ascii").strip()
    except OSError, UnicodeError:
        raise ConfigurationError(error) from None
    if not re.fullmatch(REVISION_PATTERN, revision):
        raise ConfigurationError(error)
    return replace(settings, build_sha=revision)


if __name__ == "__main__":
    try:
        revision = required(setting, "BUILD_SHA", REVISION_PATTERN)
        REVISION_FILE.write_text(f"{revision}\n", encoding="ascii")
    except ConfigurationError as error:
        raise SystemExit(str(error)) from None
    except OSError:
        raise SystemExit("Could not write the API build revision") from None
