import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from app.settings import command_environment

ROOT = Path(__file__).resolve().parents[2]
SKIP_NOTICE = (
    "Slow tests skipped on GitHub; they run on this computer before each merge."
)

TOOL = r"""
import os
import signal
import sys
from pathlib import Path

from app.settings import setting

name = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(setting("COMMAND_LOG"), "a") as log:
    print(name, *args, file=log)

if name == "node" and args[:1] == ["-e"]:
    sys.exit(0)
if name == "uv" and args == ["run", "python", "-m", "app.seed", "--session"]:
    print("sample-session")
if name == "uv" and args == ["run", "python", "-m", "app.worker", "--probe-error"]:
    print('{"service": "worker", "operation": "alert_probe"}')
if name == "curl":
    target = args[-1]
    if target.endswith("/healthz"):
        sys.exit(0 if len(list(Path(setting("FAKE_PIDS")).iterdir())) == 3 else 1)
    if "/api/example?" in target:
        print(503)
        sys.exit(0)
    print(500)
if name in ("uvicorn", "python") or (name == "node" and "start" in args):
    print('{"operation": "alert_probe"}' if name == "uvicorn" else '{"operation":"alert_probe"}', flush=True)
    (Path(setting("FAKE_PIDS")) / name).write_text(str(os.getpid()))
    signal.pause()
if name == setting("FAIL_TOOL"):
    sys.exit(9)
if name == "npm" and "test:e2e" in args:
    sys.exit(int(setting("E2E_STATUS")))
"""


def write_executable(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source)
    path.chmod(0o700)


@pytest.fixture
def commands(tmp_path):
    tools = tmp_path / "tools"
    command = tools / "command"
    write_executable(command, f"#!{sys.executable}\n{TOOL}")
    for name in ("curl", "docker", "node", "npm", "uv"):
        (tools / name).symlink_to(command)
    for path in (
        "api/.venv/bin/python",
        "api/.venv/bin/uvicorn",
        "web/node_modules/.bin/playwright",
    ):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(command)
    pids = tmp_path / "pids"
    pids.mkdir()
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    log = tmp_path / "commands"
    env = {
        "PATH": f"{tools}{os.pathsep}{command_environment()['PATH']}",
        "PYTHONPATH": str(ROOT / "api"),
        "COMMAND_LOG": str(log),
        "FAKE_PIDS": str(pids),
        "TMPDIR": str(scratch),
        "E2E_STATUS": "0",
    }
    try:
        yield env, log, pids, scratch
    finally:
        for path in pids.iterdir():
            try:
                os.kill(int(path.read_text()), signal.SIGTERM)
            except ProcessLookupError:
                continue


def run(args, *, cwd, env=None):
    return subprocess.run(  # noqa: S603 - fixed test executables, no shell
        args, cwd=cwd, env=env, text=True, capture_output=True, timeout=20, check=False
    )


@pytest.mark.parametrize(
    ("choice", "github", "skip", "e2e_status"),
    [
        ("GitHub", "true", False, 0),
        ("this computer", "true", True, 0),
        ("this computer", "TRUE", False, 0),
        ("this computer", None, False, 0),
        ("GitHub", None, False, 7),
    ],
)
def test_root_check_skip_and_cleanup(
    tmp_path, commands, choice, github, skip, e2e_status
):
    env, log, pids, scratch = commands
    if github is not None:
        env["GITHUB_ACTIONS"] = github
    env["E2E_STATUS"] = str(e2e_status)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/spec.md").write_text(f"Full tests on: {choice}\n")
    write_executable(tmp_path / "checks/test", (ROOT / "checks/test").read_text())
    write_executable(
        tmp_path / "bin/setup",
        "#!/usr/bin/env bash\n"
        'case "$1" in\n'
        '  env) echo "export APP_HOST=http://localhost:1 API_HOST=http://localhost:2 WEB_PORT=1 API_PORT=2" ;;\n'
        '  *) if [[ $1 != tools ]]; then printf "bin/setup %s\\n" "$*" >>"$COMMAND_LOG"; fi ;;\n'
        "esac\n",
    )

    result = run(["bash", "checks/test"], cwd=tmp_path, env=env)
    assert result.returncode == e2e_status, result.stderr
    assert (SKIP_NOTICE in result.stdout.splitlines()) is skip
    invocations = log.read_text().splitlines()
    teardown = "bin/setup test-down"
    build = "npm --prefix web run build"
    e2e = "npm --prefix web run test:e2e"
    assert invocations[:12] == [
        f"{teardown} test-development",
        "bin/setup setup test-development",
        "uv run pytest tests/test_skeleton.py::test_setup_hooks_and_actual_database_revision",
        f"{teardown} test-development",
        teardown,
        "bin/setup test-up",
        "uv run alembic upgrade head",
        "uv run alembic downgrade base",
        "uv run alembic upgrade head",
        "uv run pytest",
        "node --test tools/verifier/**/*.test.mjs tests/vectors/**/*.test.mjs",
        build,
    ]
    assert invocations[-1] == teardown
    assert (e2e in invocations) is not skip
    assert (
        any(line.startswith("playwright install ") for line in invocations) is not skip
    )
    assert {file.name for file in pids.iterdir()} == (
        set() if skip else {"node", "python", "uvicorn"}
    )
    for file in pids.iterdir():
        with pytest.raises(ProcessLookupError):
            os.kill(int(file.read_text()), 0)
    assert not list(scratch.iterdir())


@pytest.mark.parametrize("failed_tool", ["uv", "npm"])
def test_setup_stops_on_dependency_install_failure(tmp_path, commands, failed_tool):
    env, log, _, _ = commands
    env["FAIL_TOOL"] = failed_tool
    assert run(["git", "init", "-q"], cwd=tmp_path, env=env).returncode == 0
    write_executable(tmp_path / "bin/setup", (ROOT / "bin/setup").read_text())
    result = run(["bash", "bin/setup"], cwd=tmp_path, env=env)
    assert result.returncode == 9
    assert not any(line.startswith("docker ") for line in log.read_text().splitlines())


def test_setup_enables_hooks_installs_dependencies_and_migrates(tmp_path, commands):
    env, log, _, _ = commands
    assert run(["git", "init", "-q"], cwd=tmp_path, env=env).returncode == 0
    write_executable(tmp_path / "bin/setup", (ROOT / "bin/setup").read_text())
    result = run(["bash", "bin/setup"], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    hooks = run(["git", "config", "--get", "core.hooksPath"], cwd=tmp_path, env=env)
    assert hooks.stdout.strip() == "hooks"
    assert log.read_text().splitlines()[1:] == [
        "uv python install 3.14",
        "uv sync --locked",
        "npm --prefix web ci --no-audit",
        "docker compose up -d --wait postgres",
        "uv run alembic upgrade head",
    ]


def test_rules_reject_direct_api_fetches_in_tracked_and_untracked_files(tmp_path):
    assert run(["git", "init", "-q"], cwd=tmp_path).returncode == 0
    python = tmp_path / "api/.venv/bin/python"
    python.parent.mkdir(parents=True)
    python.symlink_to(sys.executable)
    write_executable(tmp_path / "bin/rules", (ROOT / "bin/rules").read_text())
    web = tmp_path / "web"
    web.mkdir()
    tracked = web / "tracked.ts"
    tracked.write_text('fetch("/api/example");\n')
    assert run(["git", "add", "web/tracked.ts"], cwd=tmp_path).returncode == 0
    (web / "absolute.ts").write_text('fetch("https://lots.market.com/api/example");\n')
    (web / "protocol-relative.ts").write_text(
        "fetch('//lots.market.com/api/example');\n"
    )
    (web / "template.ts").write_text("fetch(`${origin}/api/example`);\n")
    (web / "url.ts").write_text('fetch(new URL("/api/example", origin));\n')
    (web / "asset.ts").write_text(
        'fetch("https://lots.market.com/images/sample.png");\n'
    )

    result = run(["bash", "bin/rules"], cwd=tmp_path)
    assert result.returncode == 1
    assert set(result.stdout.splitlines()) == {
        f"web/{name}.ts:1: Use the generated API client"
        for name in ("tracked", "absolute", "protocol-relative", "template", "url")
    }
    assert not result.stderr
