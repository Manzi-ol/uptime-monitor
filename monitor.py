#!/usr/bin/env python3
"""Check website uptime and alert on state changes.

Project #38 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def check_target(target: dict, timeout: float = 10) -> dict:
    """Request one target and return a result dictionary."""
    url = target["url"]
    expected = int(target.get("expected_status", 200))
    started = time.perf_counter()
    status: int | None = None
    error: str | None = None

    request = urllib.request.Request(
        url, method="GET", headers={"User-Agent": "ManziUptimeMonitor/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
    except urllib.error.HTTPError as exc:
        status = exc.code
    except Exception as exc:  # network, DNS, TLS, timeout
        error = str(exc)

    elapsed = int((time.perf_counter() - started) * 1000)
    ok = status == expected
    return {
        "name": target.get("name", url),
        "url": url,
        "ok": ok,
        "status": status,
        "expected": expected,
        "error": error,
        "ms": elapsed,
    }


def transitions(previous: dict[str, bool], results: list[dict]) -> list[dict]:
    """Return results whose up/down state changed since the last run."""
    changed = []
    for result in results:
        was = previous.get(result["url"])
        if was is not None and was != result["ok"]:
            changed.append(result)
    return changed


def notify(webhook: str | None, result: dict) -> None:
    if not webhook:
        return
    label = "UP" if result["ok"] else "DOWN"
    detail = f"status {result['status']}" if result["status"] is not None else result["error"]
    payload = json.dumps({"text": f"[{label}] {result['name']} - {result['url']} ({detail})"}).encode()
    request = urllib.request.Request(
        webhook,
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(request, timeout=8).close()
    except Exception as exc:
        print(f"Webhook failed: {exc}", file=sys.stderr)


def load_state(path: Path) -> dict[str, bool]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}


def save_state(path: Path, state: dict[str, bool]) -> None:
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def print_results(results: list[dict]) -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"\n{stamp}")
    for result in results:
        state = "OK  " if result["ok"] else "FAIL"
        status = result["status"] if result["status"] is not None else "ERR"
        print(f"  [{state}] {result['name']:<24} {str(status):<5} {result['ms']:>5} ms  {result['url']}")
        if result["error"]:
            print(f"         {result['error']}")


def run(config_path: str, once: bool, interval: int | None, state_path: str) -> int:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    targets = config.get("targets", [])
    if not targets:
        print("No targets configured.", file=sys.stderr)
        return 2

    timeout = float(config.get("timeout", 10))
    interval = interval or int(config.get("interval", 60))
    webhook = config.get("webhook") or None
    state_file = Path(state_path)
    previous = load_state(state_file)

    while True:
        results = [check_target(target, timeout=timeout) for target in targets]
        print_results(results)

        for result in transitions(previous, results):
            notify(webhook, result)

        previous = {result["url"]: result["ok"] for result in results}
        save_state(state_file, previous)

        if once:
            return 0 if all(result["ok"] for result in results) else 1
        time.sleep(max(5, interval))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Monitor website uptime.")
    parser.add_argument("--config", default="config.json", help="Path to the JSON config")
    parser.add_argument("--state", default="state.json", help="Path to the state file")
    parser.add_argument("--interval", type=int, help="Seconds between checks")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args.config, args.once, args.interval, args.state)
    except FileNotFoundError:
        print(f"Config not found: {args.config}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())