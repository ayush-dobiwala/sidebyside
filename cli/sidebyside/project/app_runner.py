import os
import signal
import socket
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path

import httpx

from sidebyside.project.config import Settings
from sidebyside.secret_filter import hide_secrets

STARTUP_TIMEOUT_SECONDS = 120.0
STOP_TIMEOUT_SECONDS = 10.0
LOG_TAIL_LINES = 20


class AppError(Exception):
    pass


@dataclass
class RunningApp:
    name: str
    base_url: str
    log_path: Path


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def build_app(name: str, command: str, folder: Path, log_path: Path) -> None:
    with log_path.open("a", encoding="utf-8") as log:
        completed = subprocess.run(command, shell=True, cwd=folder, stdout=log, stderr=subprocess.STDOUT, check=False)
    if completed.returncode != 0:
        raise AppError(
            f"Building the {name} version failed (exit code {completed.returncode}).\n{read_log_tail(log_path)}"
        )


@contextmanager
def running_app(
    name: str,
    settings: Settings,
    folder: Path,
    log_path: Path,
    startup_timeout: float = STARTUP_TIMEOUT_SECONDS,
) -> Iterator[RunningApp]:
    if settings.build is not None:
        build_app(name, settings.build, folder, log_path)

    port = find_free_port()
    env = {**os.environ, settings.port_variable: str(port)}
    with log_path.open("a", encoding="utf-8") as log:
        process = subprocess.Popen(
            settings.start,
            shell=True,
            cwd=folder,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    try:
        app = RunningApp(name=name, base_url=f"http://127.0.0.1:{port}", log_path=log_path)
        wait_until_ready(app, process, settings.health_check, startup_timeout)
        yield app
    finally:
        stop_process(process)


def wait_until_ready(app: RunningApp, process: subprocess.Popen[bytes], health_check: str, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    url = app.base_url + health_check
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AppError(
                f"The {app.name} version stopped while starting (exit code {process.returncode}).\n"
                f"{read_log_tail(app.log_path)}"
            )
        try:
            httpx.get(url, timeout=2.0)
            return
        except httpx.TransportError:
            time.sleep(0.5)
    raise AppError(
        f"The {app.name} version did not answer {health_check} within {timeout:.0f} seconds.\n"
        f"{read_log_tail(app.log_path)}"
    )


def stop_process(process: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def read_log_tail(log_path: Path, lines: int = LOG_TAIL_LINES) -> str:
    if not log_path.exists():
        return ""
    tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]
    return "Last lines of the log:\n" + hide_secrets("\n".join(tail))