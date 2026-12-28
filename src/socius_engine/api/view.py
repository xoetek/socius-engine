"""D58-D3: read-only fan-out view over a session's append-only JSONL trace.

One writer (:class:`~socius_engine.api.engine.SociusEngine` / ``socius run``) appends one
``TickReport`` per tick to the session trace; any number of readers open :class:`TraceView` over
the same path and read bounded pages with a cursor ``(session_id, tick_id)``. Reading is
non-blocking and structural: no tick path ever awaits a consumer, and a missing or slow reader
cannot stall a tick.

Semantics (documented in ``docs/engineering/API.md``):

* a row is visible only after its newline-terminated line is flushed (an incomplete trailing line
  is ignored as not-yet-flushed);
* reads are bounded by ``limit`` rows and never load the whole trace into memory;
* the cursor advances to the last returned row's ``tick_id``; the next read uses
  ``tick_id > cursor.tick_id`` so pages never overlap and a reconnect resumes exactly where the
  previous reader stopped;
* the row key is ``TickReport.trace_id`` (``"<session>:tick:<n>"``);
* a reader over a rewrite (``rewind`` unlinks and recreates the trace) notices the inode change,
  re-opens the stream and keeps reading by cursor;
* ``world_state()`` is the latest visible snapshot (``tick``, ``graph_version``) from the trace,
  plus the read-only D96 clock-view fields derived from the last tick + clock config.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from ..domain import TickReport
from ..domain.day_clock import ClockConfig, clock_for

__all__ = [
    "TraceCursor",
    "TraceView",
    "TraceViewError",
    "TraceViewPage",
    "WorldStateSnapshot",
    "iter_trace_reports",
]


class TraceViewError(RuntimeError):
    """Typed read-view failure (invalid cursor/limit, session mismatch, corrupt trace row)."""


@dataclass(frozen=True)
class TraceCursor:
    """Cursor into a session trace: ``(session_id, tick_id)`` (last seen tick; ``-1`` = start)."""

    session_id: str
    tick_id: int = -1

    def __post_init__(self) -> None:
        if not isinstance(self.session_id, str) or not self.session_id:
            raise TraceViewError("cursor session_id must be a non-empty string")
        if isinstance(self.tick_id, bool) or not isinstance(self.tick_id, int):
            raise TraceViewError("cursor tick_id must be an int")
        if self.tick_id < -1:
            raise TraceViewError("cursor tick_id must be >= -1")


@dataclass(frozen=True)
class TraceViewPage:
    """One bounded read: rows after the input cursor plus the next cursor."""

    rows: tuple[TickReport, ...]
    cursor: TraceCursor
    has_more: bool = False
    inode: int | None = None
    reopened: bool = False

    @property
    def row_keys(self) -> tuple[str, ...]:
        return tuple(row.trace_id for row in self.rows)


@dataclass(frozen=True)
class WorldStateSnapshot:
    """Snapshot read from the trace: latest visible tick, graph version and D96 clock view."""

    tick: int
    graph_version: int
    session_id: str | None = None
    trace_id: str | None = None
    day: int = 1
    year: int = 1
    day_of_year: int = 1
    season: str = "wiosna"
    holiday: str | None = None
    phase: str = "rano"
    hour_of_day: int = 0
    is_night: bool = False


def _coerce_cursor(cursor: TraceCursor | tuple[str, int]) -> TraceCursor:
    if isinstance(cursor, TraceCursor):
        return cursor
    if isinstance(cursor, (tuple, list)) and len(cursor) == 2:
        session_id, tick_id = cursor
        return TraceCursor(session_id=session_id, tick_id=tick_id)
    raise TraceViewError("cursor must be a TraceCursor or a (session_id, tick_id) pair")


def _validate_limit(limit: object, *, allow_zero: bool = False) -> int:
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TraceViewError("limit must be an int")
    minimum = 0 if allow_zero else 1
    if limit < minimum:
        raise TraceViewError(f"limit must be >= {minimum}")
    return limit


def _parse_line(raw: str, *, line_number: int) -> TickReport:
    try:
        record = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise TraceViewError(f"malformed JSON on trace line {line_number}: {exc}") from exc
    try:
        return TickReport.model_validate(record)
    except Exception as exc:
        raise TraceViewError(f"invalid trace record on line {line_number}: {exc}") from exc


def iter_trace_reports(
    path: Path | str,
    *,
    from_tick: int | None = None,
    after_tick: int | None = None,
    limit: int | None = None,
) -> Iterator[TickReport]:
    """Stream ``TickReport`` rows from ``path`` line by line (bounded, no whole-file read).

    Only newline-terminated lines are visible (a partial trailing line is treated as not yet
    flushed). ``from_tick`` is inclusive; ``after_tick`` is exclusive (cursor semantics); at most
    ``limit`` rows are yielded and reading stops immediately after the limit is reached.
    """
    if limit is not None:
        _validate_limit(limit, allow_zero=True)
        if limit == 0:
            return
    yielded = 0
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.endswith("\n"):
                break
            if not raw.strip():
                continue
            report = _parse_line(raw, line_number=line_number)
            if after_tick is not None and report.tick_id <= after_tick:
                continue
            if from_tick is not None and report.tick_id < from_tick:
                continue
            yield report
            yielded += 1
            if limit is not None and yielded >= limit:
                return


class TraceView:
    """Public read-only, cursor-based view over one session trace JSONL file."""

    def __init__(
        self,
        path: Path | str,
        *,
        session_id: str | None = None,
        clock_config: ClockConfig | None = None,
    ) -> None:
        self._path = Path(path)
        self._session_id = session_id
        self._clock_config = clock_config
        self._handle: IO[str] | None = None
        self._identity: tuple[int, int] | None = None
        self._inode: int | None = None
        self._reopened = False
        self._reopen_count = 0

    @property
    def path(self) -> Path:
        return self._path

    @property
    def session_id(self) -> str | None:
        return self._session_id

    @property
    def reopened(self) -> bool:
        """True when the most recent read had to reopen the stream (inode change/rewind)."""
        return self._reopened

    @property
    def reopen_count(self) -> int:
        return self._reopen_count

    def _stat_identity(self) -> tuple[int, int] | None:
        try:
            stat = self._path.stat()
        except FileNotFoundError:
            return None
        return (int(stat.st_dev), int(stat.st_ino))

    def _ensure_stream(self) -> bool:
        identity = self._stat_identity()
        if identity is None:
            self._close_handle()
            self._identity = None
            self._inode = None
            self._reopened = False
            return False
        changed = self._identity is not None and identity != self._identity
        if self._handle is None or identity != self._identity:
            self._close_handle()
            self._handle = self._path.open("r", encoding="utf-8")
            self._identity = identity
            self._inode = identity[1]
            if changed:
                self._reopen_count += 1
        # ``reopened`` describes this read only; a later read on the same inode is not reopened.
        self._reopened = changed
        return True

    def _close_handle(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None

    def _check_session(self, report: TickReport) -> None:
        if self._session_id is not None and report.session_id != self._session_id:
            raise TraceViewError(
                f"trace row session_id {report.session_id!r} does not match view session "
                f"{self._session_id!r}"
            )

    def read_after(
        self,
        cursor: TraceCursor | tuple[str, int],
        *,
        limit: int = 100,
    ) -> TraceViewPage:
        """Read at most ``limit`` rows with ``tick_id > cursor.tick_id`` (non-blocking)."""
        resolved = _coerce_cursor(cursor)
        _validate_limit(limit)
        if self._session_id is None:
            self._session_id = resolved.session_id
        elif resolved.session_id != self._session_id:
            raise TraceViewError(
                f"cursor session_id {resolved.session_id!r} does not match view session "
                f"{self._session_id!r}"
            )
        if not self._ensure_stream() or self._handle is None:
            return TraceViewPage(
                rows=(),
                cursor=resolved,
                has_more=False,
                inode=None,
                reopened=False,
            )
        self._handle.seek(0)
        rows: list[TickReport] = []
        has_more = False
        for line_number, raw in enumerate(self._handle, start=1):
            if not raw.endswith("\n"):
                break
            if not raw.strip():
                continue
            if len(rows) >= limit:
                # Bounded read: do not parse (or validate) the row past the requested page.
                has_more = True
                break
            report = _parse_line(raw, line_number=line_number)
            self._check_session(report)
            if report.session_id != resolved.session_id:
                raise TraceViewError(
                    f"trace row session_id {report.session_id!r} does not match cursor session "
                    f"{resolved.session_id!r}"
                )
            if report.tick_id <= resolved.tick_id:
                continue
            rows.append(report)
        next_tick = rows[-1].tick_id if rows else resolved.tick_id
        return TraceViewPage(
            rows=tuple(rows),
            cursor=TraceCursor(session_id=resolved.session_id, tick_id=next_tick),
            has_more=has_more,
            inode=self._inode,
            reopened=self._reopened,
        )

    def world_state(self) -> WorldStateSnapshot:
        """Latest visible trace snapshot: ``tick``, ``graph_version`` (empty trace -> -1, 0)."""
        if not self._ensure_stream() or self._handle is None:
            return WorldStateSnapshot(
                tick=-1, graph_version=0, session_id=self._session_id, trace_id=None
            )
        self._handle.seek(0)
        last: TickReport | None = None
        for line_number, raw in enumerate(self._handle, start=1):
            if not raw.endswith("\n"):
                break
            if not raw.strip():
                continue
            report = _parse_line(raw, line_number=line_number)
            self._check_session(report)
            last = report
        if last is None:
            return WorldStateSnapshot(
                tick=-1, graph_version=0, session_id=self._session_id, trace_id=None
            )
        graph_version = (
            last.graph_version_after
            if last.graph_version_after is not None
            else last.graph_version_before
        )
        config = (
            self._clock_config
            if self._clock_config is not None
            else ClockConfig(ticks_per_day=last.ticks_per_day)
        )
        clock = clock_for(last.tick_id, config)
        return WorldStateSnapshot(
            tick=last.tick_id,
            graph_version=int(graph_version),
            session_id=last.session_id,
            trace_id=last.trace_id,
            day=clock.day,
            year=clock.year,
            day_of_year=clock.day_of_year,
            season=clock.season,
            holiday=clock.holiday,
            phase=clock.phase,
            hour_of_day=clock.hour_of_day,
            is_night=clock.is_night,
        )

    def close(self) -> None:
        self._close_handle()

    def __enter__(self) -> TraceView:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
