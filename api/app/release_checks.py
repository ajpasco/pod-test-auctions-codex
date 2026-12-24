import argparse
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from app.settings import ConfigurationError, setting


class ReleaseCheckError(RuntimeError):
    pass


def hosts() -> tuple[str, str]:
    web = setting("APP_HOST")
    api = setting("API_HOST")
    if not web or not api:
        raise ConfigurationError("Set APP_HOST and API_HOST before probing a release")
    return web.rstrip("/"), api.rstrip("/")


def deployed_commit(client: httpx.Client) -> str:
    def sha(origin: str) -> str:
        response = client.get(f"{origin}/version")
        data = response.raise_for_status().json()
        value = data.get("sha") if isinstance(data, dict) else None
        if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40}", value):
            raise ReleaseCheckError("A service returned an invalid built SHA")
        return value

    web, api = hosts()
    deployed = sha(web)
    if deployed != sha(api):
        raise ReleaseCheckError("Web and API disagree on the built SHA")
    return deployed


def live_check(client: httpx.Client) -> None:
    for origin in hosts():
        if client.get(f"{origin}/healthz").status_code != 200:
            raise ReleaseCheckError("Web or API health did not return 200")
    newest_url = setting("CLOSED_LOG_URL")
    if not newest_url:
        return
    with client.stream("GET", newest_url) as response:
        if response.status_code == 404:
            return
        if response.status_code != 200:
            raise ReleaseCheckError("Newest closed log could not be inspected")
        verifier = Path(
            setting("CLOSED_LOG_VERIFIER") or "tools/verifier/verify.mjs"
        ).resolve()
        if not verifier.is_file():
            raise ReleaseCheckError("Configure the verifier for published closed logs")
        command = (
            ["node", str(verifier)] if verifier.suffix == ".mjs" else [str(verifier)]
        )
        with TemporaryDirectory(prefix="lotline-verify-") as directory:
            path = Path(directory) / "newest.json"
            with path.open("wb") as evidence:
                received = 0
                for chunk in response.iter_bytes():
                    received += len(chunk)
                    if received > 64 * 1024 * 1024:
                        raise ReleaseCheckError(
                            "Newest closed log exceeds the probe size limit"
                        )
                    evidence.write(chunk)
            subprocess.run([*command, str(path)], check=True, timeout=60)  # noqa: S603 - operator-configured verifier


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["version", "live"])
    args = parser.parse_args()
    try:
        with httpx.Client(timeout=10) as transport:
            if args.action == "version":
                print(deployed_commit(transport))
            else:
                live_check(transport)
    except (ReleaseCheckError, ConfigurationError) as error:
        raise SystemExit(str(error)) from None
    except httpx.HTTPError, ValueError, OSError, subprocess.SubprocessError:
        raise SystemExit("Release probe failed") from None
