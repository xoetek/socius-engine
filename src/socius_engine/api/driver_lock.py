"""D58-D2: one writer per session — in-process guard + advisory lock file.

The lock is taken by every driver of a session trace (``SociusEngine`` / ``socius run`` /
``worker`` via ``create_engine``) and released on ``close()``. Two guards run together:

1. **In-process guard** — a module-level registry keyed by the resolved lock-file path, guarded by
   a ``threading.Lock``. Check-and-set is atomic and never awaits, so two concurrent ``asyncio``
   drivers in the same interpreter cannot both win.
2. **Advisory lock file** — ``<trace>.lock`` next to the session trace, created atomically with
   ``O_CREAT | O_EXCL`` and carrying JSON metadata (PID, host, session id, token, created_at).

Stale-lock rule (documented contract):

* A lock file whose recorded host matches this host and whose recorded PID is no longer alive
  (``os.kill(pid, 0)`` raises ``ProcessLookupError`` / the Windows ``OpenProcess`` probe fails) is
  **stale** and is reclaimed (unlinked and recreated).
* A lock file held by a **live** PID is never stale, regardless of age (a long-running worker
  keeps its lock for its whole lifetime).
* A lock file with unreadable/malformed metadata is reclaimed only after
  :data:`MALFORMED_LOCK_STALE_SECONDS` seconds since its last modification (covers a crash between
  create and write without stealing a lock mid-write).
* A lock file recorded on a different host is treated as **held** (shared filesystems across hosts
  are out of scope for D58; the local filesystem is the transport boundary).

A lock file left behind by a crashed process is reclaimed by the rule above; releasing a lock
verifies our token before unlinking so a racing driver's fresh lock is never deleted.
"""

from __future__ import annotations

import json
import os
import socket
import threading
import time
from contextlib import suppress
from pathlib import Path
from typing import Any
from uuid import uuid4

from .session import SessionError

__all__ = [
    "DRIVER_LOCK_SUFFIX",
    "MALFORMED_LOCK_STALE_SECONDS",
    "DriverLock",
    "DriverLockError",
    "driver_lock_path",
]

DRIVER_LOCK_SUFFIX = ".lock"
MALFORMED_LOCK_STALE_SECONDS = 300

_THREAD_GUARD = threading.Lock()
_IN_PROCESS_LOCKS: dict[str, str] = {}


class DriverLockError(SessionError):
    """A second driver tried to drive a session that already has a live writer (D58-D2)."""

    def __init__(self, message: str, *, lock_path: Path, session_id: str) -> None:
        self.lock_path = lock_path
        self.session_id = session_id
        super().__init__(message)


def driver_lock_path(trace_path: Path | str) -> Path:
    """Return the advisory lock-file path next to ``trace_path`` (``<trace>.lock``)."""
    path = Path(trace_path)
    return path.parent / f"{path.name}{DRIVER_LOCK_SUFFIX}"


def _resolve_lock_path(trace_path: Path | str) -> Path:
    return driver_lock_path(trace_path).expanduser().resolve(strict=False)


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":  # pragma: no cover - Windows-only probe
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return False
            kernel32.CloseHandle(handle)
            return True
        except Exception:
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _read_lock_info(lock_path: Path) -> dict[str, Any] | None:
    try:
        raw = lock_path.read_text(encoding="utf-8")
        parsed = json.loads(raw)
    except (OSError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _malformed_lock_age_stale(lock_path: Path) -> bool | None:
    """Return whether a malformed lock is stale, or ``None`` if the lock file is missing."""
    try:
        age = time.time() - lock_path.stat().st_mtime
    except OSError:
        return None
    return age >= MALFORMED_LOCK_STALE_SECONDS


def _lock_is_stale(lock_path: Path, info: dict[str, Any] | None) -> tuple[bool, str]:
    """Return ``(stale, holder_description)`` according to the documented stale-lock rule."""
    if info is None:
        malformed_stale = _malformed_lock_age_stale(lock_path)
        if malformed_stale is None:
            return True, "missing"
        if malformed_stale:
            return True, "malformed stale lock file"
        return False, "malformed lock file (recent; treated as held)"
    pid_raw = info.get("pid")
    host = info.get("host")
    holder = f"pid={pid_raw} host={host} session={info.get('session_id')}"
    if not isinstance(host, str) or not host:
        malformed_stale = _malformed_lock_age_stale(lock_path)
        if malformed_stale is None:
            return True, "missing"
        return malformed_stale, holder
    if host != socket.gethostname():
        return False, holder
    if not isinstance(pid_raw, int) or isinstance(pid_raw, bool):
        malformed_stale = _malformed_lock_age_stale(lock_path)
        if malformed_stale is None:
            return True, "missing"
        return malformed_stale, holder
    if _pid_is_alive(pid_raw):
        return False, holder
    return True, holder


class DriverLock:
    """An acquired session driver lock; call :meth:`release` (or use as a context manager)."""

    def __init__(
        self,
        *,
        trace_path: Path,
        lock_path: Path,
        session_id: str,
        token: str,
    ) -> None:
        self.trace_path = trace_path
        self.lock_path = lock_path
        self.session_id = session_id
        self.token = token
        self._released = False

    @classmethod
    def acquire(cls, trace_path: Path | str, *, session_id: str) -> DriverLock:
        """Acquire the exclusive driver lock for ``trace_path`` or raise :class:`DriverLockError`."""
        trace = Path(trace_path)
        lock_path = _resolve_lock_path(trace)
        key = str(lock_path)
        token = uuid4().hex
        with _THREAD_GUARD:
            if key in _IN_PROCESS_LOCKS:
                raise DriverLockError(
                    f"session {session_id!r} trace {trace} is already driven by another "
                    f"in-process driver (lock file {lock_path})",
                    lock_path=lock_path,
                    session_id=session_id,
                )
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            for _attempt in range(5):
                try:
                    fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
                except FileExistsError:
                    info = _read_lock_info(lock_path)
                    stale, holder = _lock_is_stale(lock_path, info)
                    if not stale:
                        raise DriverLockError(
                            f"session {session_id!r} trace {trace} is already driven "
                            f"({holder}; lock file {lock_path})",
                            lock_path=lock_path,
                            session_id=session_id,
                        ) from None
                    with suppress(FileNotFoundError):
                        lock_path.unlink()
                    continue
                try:
                    payload = {
                        "pid": os.getpid(),
                        "host": socket.gethostname(),
                        "session_id": session_id,
                        "token": token,
                        "created_at": time.time(),
                    }
                    with os.fdopen(fd, "w", encoding="utf-8") as handle:
                        handle.write(json.dumps(payload, sort_keys=True))
                        handle.flush()
                        os.fsync(handle.fileno())
                except BaseException:
                    with suppress(FileNotFoundError):
                        lock_path.unlink()
                    raise
                _IN_PROCESS_LOCKS[key] = token
                return cls(
                    trace_path=trace, lock_path=lock_path, session_id=session_id, token=token
                )
            raise DriverLockError(
                f"could not acquire driver lock for session {session_id!r} at {lock_path}",
                lock_path=lock_path,
                session_id=session_id,
            )

    def release(self) -> None:
        """Release the lock (idempotent); only our own token is removed."""
        if self._released:
            return
        self._released = True
        key = str(self.lock_path)
        with _THREAD_GUARD:
            if _IN_PROCESS_LOCKS.get(key) != self.token:
                return
            _IN_PROCESS_LOCKS.pop(key, None)
            info = _read_lock_info(self.lock_path)
            if info is not None and info.get("token") == self.token:
                with suppress(FileNotFoundError):
                    self.lock_path.unlink()

    def __enter__(self) -> DriverLock:
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()
