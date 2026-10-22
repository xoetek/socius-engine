#!/usr/bin/env python3
"""Live tail of a socius trace.jsonl (stdlib only).

Usage:
    uv run python scripts/watch_trace.py traces/live/demo-42/trace.jsonl --follow
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def render(record: dict) -> str:
    tick = record.get("tick_id", "?")
    status = record.get("status", "?")
    active = record.get("cognitive_active", 0)
    degraded = "DEGRADED" if record.get("degraded") else "ok"
    commands = len(record.get("commands", []))
    head = f"t{int(tick):>3}  {status:<7} active={active:<2} {degraded:<8} commands={commands}"
    lines = [head]
    for agent in record.get("agents", []):
        bits = [
            f"{agent.get('agent_id', '?'):<8}",
            f"{agent.get('action_type', '?'):<13}",
            f"attempts={agent.get('attempts', '?')}",
            f"ctx={agent.get('context_tokens', '?')}",
        ]
        if agent.get("ttft_ms") is not None:
            bits.append(f"ttft={agent['ttft_ms']}ms")
        if agent.get("degraded"):
            bits.append("degraded")
            reason = agent.get("fallback_reason")
            if reason:
                bits.append(f"({reason})")
        lines.append("    " + "  ".join(bits))
        for error in agent.get("errors", []):
            lines.append(f"      ! {error}")
    for command in record.get("commands", []):
        lines.append(
            f"    -> {command.get('agent_id', '?')}:{command.get('action', {}).get('type', '?')} "
            f"({command.get('idempotency_key', '')[:8]})"
        )
    return "\n".join(lines)


def follow(path: Path, from_start: bool) -> None:
    offset = 0
    buffer = ""
    while True:
        if not path.exists():
            time.sleep(0.5)
            continue
        with path.open(encoding="utf-8") as fh:
            if not from_start:
                fh.seek(0, 2)
            else:
                fh.seek(offset)
            while True:
                line = fh.readline()
                if not line:
                    break
                if not line.endswith("\n"):
                    buffer = line
                    break
                offset = fh.tell()
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                print(render(record), flush=True)
        time.sleep(0.5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--follow", action="store_true", help="keep watching for new ticks")
    parser.add_argument(
        "--from-start",
        action="store_true",
        help="with --follow, print existing records first (default: only new ones)",
    )
    args = parser.parse_args()
    if not args.follow:
        for line in args.trace.read_text(encoding="utf-8").splitlines():
            if line.strip():
                print(render(json.loads(line)))
        return
    follow(args.trace, from_start=args.from_start)


if __name__ == "__main__":
    main()
