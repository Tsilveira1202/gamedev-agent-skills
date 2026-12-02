#!/usr/bin/env python3
"""Deterministic smoke check for web/Three.js games: HTTP 200 check + non-hanging headless screenshot."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import urllib.request


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


def find_browser() -> str | None:
    for name in ("msedge", "chrome", "chromium", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    if os.name == "nt":
        for candidate in (
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ):
            if Path(candidate).is_file():
                return candidate
    return None


def find_local_refs(html_path: Path) -> list[str]:
    txt = html_path.read_text(encoding="utf-8", errors="replace")
    refs = []
    for attr in re.findall(r'(?:src|href)=["\']([^"\']+)["\']', txt):
        if not attr.startswith(("http://", "https://", "//", "data:", "#")):
            refs.append(attr.lstrip("./"))
    return list(dict.fromkeys(refs))


def _kill_process_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        else:
            proc.kill()
    except Exception:
        pass


def _capture_screenshot(browser: str, url: str, out_png: Path, timeout_sec: int = 15) -> dict:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="webgame-browser-") as profile_dir:
        cmd = [
            browser,
            "--headless=new",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-background-networking",
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-webgl",
            "--disable-gpu-sandbox",
            f"--user-data-dir={profile_dir}",
            "--window-size=1280,720",
            "--virtual-time-budget=2500",
            f"--screenshot={out_png.resolve()}",
            url,
        ]
        # Redirect stdout/stderr to DEVNULL so child browser processes never deadlock pipes on Windows
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            rc = proc.wait(timeout=timeout_sec)
        except subprocess.TimeoutExpired:
            _kill_process_tree(proc)
            return {"captured": False, "browser": browser, "reason": "BROWSER_SCREENSHOT_TIMEOUT", "timeout_sec": timeout_sec}

        captured = out_png.is_file() and out_png.stat().st_size > 0
        return {
            "captured": captured,
            "browser": browser,
            "path": str(out_png.resolve()),
            "bytes": out_png.stat().st_size if captured else 0,
            "returncode": rc,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_dir", type=Path, help="Directory containing index.html")
    parser.add_argument("--entry", default="index.html")
    parser.add_argument("--assets", nargs="*", default=[], help="Extra relative paths to verify via HTTP 200 (e.g. assets/knight.glb)")
    parser.add_argument("--screenshot", type=Path, default=None, help="Optional PNG path for headless browser WebGL screenshot")
    parser.add_argument("--browser-timeout", type=int, default=15, help="Max seconds for headless browser screenshot (default 15)")
    args = parser.parse_args()

    game_dir = args.game_dir.resolve()
    entry_path = game_dir / args.entry
    if not entry_path.is_file():
        print(json.dumps({"ok": False, "errors": [f"MISSING_ENTRY:{entry_path}"]}, indent=2))
        return 1

    refs = list(dict.fromkeys([args.entry, *find_local_refs(entry_path), *args.assets]))
    missing_disk = [r for r in refs if not (game_dir / r).is_file()]
    if missing_disk:
        print(json.dumps({"ok": False, "errors": [f"MISSING_LOCAL_FILES:{','.join(missing_disk)}"]}, indent=2))
        return 1

    handler = functools.partial(QuietHandler, directory=str(game_dir))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()

    http_results = {}
    errors = []
    screenshot_info = None
    try:
        for r in refs:
            url = f"http://127.0.0.1:{port}/{r}"
            try:
                with urllib.request.urlopen(url, timeout=5) as resp:
                    body = resp.read()
                    http_results[r] = {"status": resp.status, "bytes": len(body)}
                    if resp.status != 200 or len(body) == 0:
                        errors.append(f"HTTP_ERROR:{r}:{resp.status}")
            except Exception as exc:
                http_results[r] = {"status": 0, "error": str(exc)}
                errors.append(f"HTTP_FAIL:{r}:{exc}")

        if args.screenshot is not None and not errors:
            browser = find_browser()
            if not browser:
                screenshot_info = {"captured": False, "reason": "NO_BROWSER_BINARY_FOUND"}
            else:
                screenshot_info = _capture_screenshot(
                    browser,
                    f"http://127.0.0.1:{port}/{args.entry}",
                    args.screenshot,
                    timeout_sec=args.browser_timeout,
                )
    finally:
        httpd.shutdown()
        httpd.server_close()

    report = {
        "ok": len(errors) == 0,
        "http": http_results,
        "screenshot": screenshot_info,
        "errors": errors,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
