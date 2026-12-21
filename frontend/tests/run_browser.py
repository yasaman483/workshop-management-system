"""Start isolated local services, run all browser groups, and close both on failures."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from contextlib import contextmanager
from urllib.request import urlopen
from urllib.error import URLError


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def serve(cmd, check, env):
    proc = subprocess.Popen(cmd, env=env)
    try:
        until = time.monotonic() + 50
        while proc.poll() is None and time.monotonic() < until:
            try:
                with urlopen(check, timeout=2) as res:
                    if res.status == 200:
                        break
            except (URLError, TimeoutError):
                pass
            time.sleep(0.25)
        else:
            raise RuntimeError(f"Service failed to start: {check}")
        yield
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def main():
    report = Path(sys.argv[1]).resolve()
    report.mkdir(parents=True, exist_ok=True)
    env = dict(
        os.environ,
        CI_REPORT_DIR=str(report),
        MEDIA_ROOT=str(report / "media"),
        PYTHONUNBUFFERED="1",
        VITE_API_BASE_URL="",
        VITE_API_URL="",
    )
    bp = port()
    api = f"http://127.0.0.1:{bp}"
    env["API_PROXY_TARGET"] = api
    with serve(
        [sys.executable, "tests/ci_server.py", str(bp)], api + "/health/db", env
    ):
        fp = port()
        base = f"http://127.0.0.1:{fp}"
        with serve(
            [
                "node",
                "node_modules/vite/bin/vite.js",
                "--config",
                "vite.config.js",
                "--host",
                "127.0.0.1",
                "--port",
                str(fp),
                "--strictPort",
            ],
            base,
            env,
        ):
            subprocess.run(
                [sys.executable, "tests/live_api_smoke.py", api, base],
                env=env,
                check=True,
            )
            failed = []
            for name in ("vehicles_smoke", "browser_smoke", "live_role_ui"):
                result = subprocess.run(
                    [sys.executable, f"tests/{name}.py", base], env=env
                )
                if result.returncode:
                    failed.append(name)
            if failed:
                raise SystemExit("Failed: " + ", ".join(failed))


if __name__ == "__main__":
    main()
