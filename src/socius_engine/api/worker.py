"""Headless worker loop for the compose ``app`` profile (no server, no UI).

Runs ticks through the public API (:func:`socius_engine.api.engine.create_engine`) and writes an
atomic readiness file after the first committed tick so a container healthcheck can probe it.
``SIGTERM``/``SIGINT`` request a graceful stop after the current tick.

D58-D2: the worker drives through ``create_engine`` -> ``SociusEngine``, which takes the session
driver lock (in-process guard + advisory ``<trace>.lock`` next to its session trace) for the whole
worker lifetime; a second driver on the same session fails fast with ``DriverLockError`` and
``engine.close()`` releases the lock on shutdown.
"""

from __future__ import annotations

import asyncio
import os
import signal
import tempfile
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from types import FrameType

from ..config import Settings
from ..simulation import BaseEnvironmentAdapter
from .engine import create_engine

__all__ = ["DEFAULT_READY_FILE", "main", "run_worker"]

DEFAULT_READY_FILE = Path("/tmp/socius-worker.ready")


def _write_ready_file(path: Path, *, tick: int) -> None:
    """Atomically publish ``tick=<n>`` to the readiness file (temp file + replace)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(f"tick={tick}\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        with suppress(FileNotFoundError):
            Path(temp_name).unlink()
        raise


def _install_stop_handlers(
    loop: asyncio.AbstractEventLoop, stop_event: asyncio.Event
) -> Callable[[], None]:
    """Install graceful-stop handlers; return a restore callback.

    Uses ``loop.add_signal_handler`` where available and falls back to ``signal.signal`` on
    platforms (e.g. Windows) where the event loop cannot register signal handlers.
    """

    def _request_stop() -> None:
        stop_event.set()

    installed_loop: list[signal.Signals] = []
    installed_signal: list[tuple[signal.Signals, object]] = []

    def _fallback_handler(signum: int, frame: FrameType | None) -> None:
        del signum, frame
        loop.call_soon_threadsafe(_request_stop)

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, _request_stop)
            installed_loop.append(sig)
        except (NotImplementedError, RuntimeError, ValueError):
            try:
                previous = signal.getsignal(sig)
                signal.signal(sig, _fallback_handler)
                installed_signal.append((sig, previous))
            except (ValueError, OSError):
                continue

    def _restore() -> None:
        for sig in installed_loop:
            with suppress(Exception):
                loop.remove_signal_handler(sig)
        for sig, previous in installed_signal:
            with suppress(ValueError, OSError, TypeError):
                signal.signal(sig, previous)  # type: ignore[arg-type]

    return _restore


async def run_worker(
    *,
    settings: Settings | None = None,
    ready_file: Path | str | None = None,
    interval_ms: int = 1000,
    max_ticks: int | None = None,
    seed: int = 42,
    adapter: str | BaseEnvironmentAdapter | object | None = None,
    trace_path: Path | str | None = None,
) -> int:
    """Run the headless worker loop until stopped, returning ``0`` on graceful shutdown."""
    engine = await create_engine(
        settings=settings,
        adapter=adapter if adapter is not None else "scripted",
        seed=seed,
        session_id=f"worker:{seed}",
        trace_path=trace_path,
        mock=True,
    )
    ready_path = Path(ready_file) if ready_file is not None else DEFAULT_READY_FILE
    effective_max_ticks = max_ticks if max_ticks is not None and max_ticks > 0 else None

    stop_event = asyncio.Event()
    restore_handlers = _install_stop_handlers(asyncio.get_running_loop(), stop_event)
    ticks_run = 0
    try:
        while True:
            if stop_event.is_set():
                break
            if effective_max_ticks is not None and ticks_run >= effective_max_ticks:
                break
            report = await engine.run_tick(engine.next_tick)
            ticks_run += 1
            if ticks_run == 1:
                _write_ready_file(ready_path, tick=report.tick_id)
            if effective_max_ticks is not None and ticks_run >= effective_max_ticks:
                break
            if stop_event.is_set():
                break
            if interval_ms > 0:
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=interval_ms / 1000)
                except TimeoutError:
                    continue
            else:
                await asyncio.sleep(0)
        return 0
    finally:
        restore_handlers()
        await engine.close()
        with suppress(FileNotFoundError):
            ready_path.unlink()


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def main() -> int:
    """Entry point for ``python -m socius_engine.api.worker``."""
    ready_file = Path(os.environ.get("SOCIUS_WORKER_READY_FILE") or str(DEFAULT_READY_FILE))
    interval_ms = _env_int("SOCIUS_WORKER_INTERVAL_MS", 1000)
    max_ticks_raw = _env_int("SOCIUS_WORKER_MAX_TICKS", 0)
    max_ticks = max_ticks_raw if max_ticks_raw > 0 else None
    seed = _env_int("SOCIUS_WORKER_SEED", 42)
    adapter = os.environ.get("SOCIUS_WORKER_ADAPTER") or "scripted"
    try:
        return asyncio.run(
            run_worker(
                ready_file=ready_file,
                interval_ms=interval_ms,
                max_ticks=max_ticks,
                seed=seed,
                adapter=adapter,
            )
        )
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
