"""D55 session save/rewind bundle: portable JSON/JSONL manifest + trace + recorded inputs.

The bundle is deliberately plain JSON/JSONL (no binary graph format, no retention/pruning): a
manifest fingerprints the fixture, seed, profile and prompt surface, ``trace.jsonl`` carries the
``TickReport`` records, and ``decisions.jsonl`` / ``external_events.jsonl`` carry the recorded
ingress needed for an adapter-free replay to a requested tick.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, cast
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ..domain import (
    AgentDecision,
    AgentTurnReport,
    ExternalEventRecord,
    PlayerTurn,
    System2Proposal,
    TickReport,
    WorldFixture,
)
from ..orchestrator import synthesizer as synthesizer_module
from ..orchestrator import turn as turn_module
from ..orchestrator.validators import GrammarValidator

__all__ = [
    "DECISIONS_FILE",
    "EXTERNAL_EVENTS_FILE",
    "MANIFEST_FILE",
    "SESSION_BUNDLE_VERSION",
    "SESSION_DECISIONS_FILE",
    "SESSION_EXTERNAL_EVENTS_FILE",
    "SESSION_MANIFEST_FILE",
    "SESSION_TRACE_FILE",
    "TRACE_FILE",
    "ClientBinding",
    "SessionBundle",
    "SessionError",
    "SessionIntegrityError",
    "SessionManifest",
    "SessionTickDigest",
    "TickDecisionsRecord",
    "TickExternalRecord",
    "fixture_sha256",
    "prompt_manifest_sha256",
    "read_session_bundle",
    "session_trace_path",
    "validate_session_id",
    "write_session_bundle",
]

SESSION_BUNDLE_VERSION = 1
MANIFEST_FILE = "manifest.json"
TRACE_FILE = "trace.jsonl"
DECISIONS_FILE = "decisions.jsonl"
EXTERNAL_EVENTS_FILE = "external_events.jsonl"
# Explicit aliases for hosts that prefer the prefixed names.
SESSION_MANIFEST_FILE = MANIFEST_FILE
SESSION_TRACE_FILE = TRACE_FILE
SESSION_DECISIONS_FILE = DECISIONS_FILE
SESSION_EXTERNAL_EVENTS_FILE = EXTERNAL_EVENTS_FILE

_SHA256_PATTERN = r"^[0-9a-f]{64}$"
_REPAIR_SAMPLE = '{"action":{"type":"SPEAK_TO"}}'
_MANIFEST_SESSION_ID = "session-manifest"
_MANIFEST_AGENT_ID = "kael"


class SessionError(RuntimeError):
    """A session save/rewind failure (missing bundle, incompatible profile, no saved session)."""


class SessionIntegrityError(SessionError):
    """A session bundle failed a digest chain, tick-coverage or JSON/model integrity check."""


class SessionTickDigest(BaseModel):
    """One saved tick's recorded deterministic digest."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tick_id: int = Field(ge=0)
    deterministic_digest: str = Field(pattern=_SHA256_PATTERN)


class ClientBinding(BaseModel):
    """D58-D5: one controlling client bound to one agent inside a session.

    ``client_id`` is a submission attribute, never an ``Agent``; a client that holds no binding is
    a spectator. Bindings are persisted in the session manifest and validated at ``rewind``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    client_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=80)


class SessionManifest(BaseModel):
    """Bundle manifest: everything needed to refuse an incompatible rewind before any reset."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    bundle_version: Literal[1] = 1
    fixture_sha256: str = Field(pattern=_SHA256_PATTERN)
    seed: int
    session_id: str
    profile: dict[str, Any]
    prompt_manifest_sha256: str = Field(pattern=_SHA256_PATTERN)
    last_tick: int = Field(ge=-1)
    tick_digests: tuple[SessionTickDigest, ...] = ()
    planner_fixture_refs: Any | None = None
    # D58-D5: durable client->agent control bindings (validated before any reset at rewind).
    client_bindings: tuple[ClientBinding, ...] = ()


class TickDecisionsRecord(BaseModel):
    """One tick line in ``decisions.jsonl``: recorded decisions + degraded turn reports."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tick_id: int = Field(ge=0)
    decisions: dict[str, AgentDecision] = Field(default_factory=dict)
    degraded_reports: dict[str, AgentTurnReport] = Field(default_factory=dict)
    # D59-D2/D3: human participant turns processed at this tick (dialogue/possession).
    player_turns: tuple[PlayerTurn, ...] = ()


class TickExternalRecord(BaseModel):
    """One tick line in ``external_events.jsonl``: the recorded external ingress rows."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tick_id: int = Field(ge=0)
    records: tuple[ExternalEventRecord, ...] = ()


@dataclass(frozen=True)
class SessionBundle:
    """Read-back session bundle (manifest, reports, recorded decisions and external ingress)."""

    manifest: SessionManifest
    reports: tuple[TickReport, ...]
    decisions: dict[int, dict[str, AgentDecision]]
    degraded_reports: dict[int, dict[str, AgentTurnReport]]
    external: dict[int, tuple[ExternalEventRecord, ...]]
    player_turns: dict[int, tuple[PlayerTurn, ...]] = field(default_factory=dict)


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_json(value: Any) -> str:
    return _sha256_text(_canonical_json(value))


def fixture_sha256(fixture: WorldFixture) -> str:
    """SHA-256 over the canonical JSON of the fixture (aliases included, deterministic)."""
    payload = fixture.model_dump(mode="json", by_alias=True)
    return _sha256_json(payload)


class _CapabilityStub:
    """Minimal inference stub for the prompt-surface fingerprint (no network, no DB)."""

    def __init__(self, *, supports_json_schema: bool) -> None:
        self._supports_json_schema = supports_json_schema

    async def probe(self) -> Any:
        return _Capabilities(supports_json_schema=self._supports_json_schema)


class _Capabilities:
    def __init__(self, *, supports_json_schema: bool) -> None:
        self.supports_json_schema = supports_json_schema


def _schema_hash(model: type[BaseModel]) -> str:
    return _sha256_json(model.model_json_schema(mode="validation"))


async def prompt_manifest_sha256() -> str:
    """Deterministic package-contained fingerprint of the prompt/schema/repair surface (D55).

    Stable across calls and processes; uses no network and no database. The individual hashes
    are canonical-JSON-hashed into one manifest digest recorded on every session bundle manifest.
    """
    structured: dict[str, str] = {}
    for label, supports in (("json_schema", True), ("json_object", False)):
        runner = turn_module.TurnRunner(
            retriever=cast(Any, object()),
            inference=cast(Any, _CapabilityStub(supports_json_schema=supports)),
            gatekeeper=cast(Any, object()),
            executor=cast(Any, object()),
            session_id=_MANIFEST_SESSION_ID,
        )
        structured[label] = _sha256_text(await runner._structured_hint())

    validator = GrammarValidator()
    validated = validator.validate(
        _REPAIR_SAMPLE,
        context_id=UUID(int=0),
        agent_id=_MANIFEST_AGENT_ID,
        attempt=1,
    )
    if validated.report is None:  # pragma: no cover - the sample payload is invalid by construction
        raise RuntimeError("representative repair sample unexpectedly validated")
    repair_hash = _sha256_text(turn_module._repair_instruction(0, validated.report, "SPEAK_TO"))

    hashes = {
        "agent_decision_schema_sha256": _schema_hash(AgentDecision),
        "repeat_repair_hint_sha256": _sha256_text(str(turn_module._REPEAT_REPAIR_HINT)),
        "repair_instruction_sha256": repair_hash,
        "s1_system_prompt_sha256": _sha256_text(str(turn_module.SYSTEM_PROMPT)),
        "s2_system_prompt_sha256": _sha256_text(str(synthesizer_module.S2_SYSTEM_PROMPT)),
        "structured_hint_sha256": dict(sorted(structured.items())),
        "system2_proposal_schema_sha256": _schema_hash(System2Proposal),
    }
    return _sha256_json(hashes)


def validate_session_id(session_id: object) -> str:
    """Validate a session id (non-empty, <=128 chars, no surrounding whitespace)."""
    if not isinstance(session_id, str):
        raise ValueError("session_id must be a non-empty string")
    if session_id != session_id.strip():
        raise ValueError("session_id must not have surrounding whitespace")
    if not session_id or len(session_id) > 128:
        raise ValueError("session_id must be 1..128 characters")
    return session_id


def session_trace_path(
    base_dir: Path | str,
    *,
    scenario: str,
    seed: int,
    session_id: str,
    legacy_default: bool = False,
) -> Path:
    """Resolve the session-scoped trace path under ``base_dir`` (D58-D2).

    Every session writes ``<base>/<scenario>-<seed>/sessions/<slug>-<sha256[:8]>/trace.jsonl`` so
    two sessions with the same scenario+seed never share one trace file (and therefore never share
    one driver lock); the JSONL row format is unchanged. ``legacy_default=True`` keeps the
    historical ``<base>/<scenario>-<seed>/trace.jsonl`` layout for the CLI's default ``run:<seed>``
    session (existing `socius run --out` paths and pinned tests stay compatible).
    """
    validated = validate_session_id(session_id)
    scenario_name = scenario if scenario in {"demo", "scale"} else Path(scenario).stem
    scenario_dir = Path(base_dir) / f"{scenario_name}-{seed}"
    if legacy_default and validated == f"run:{seed}":
        return scenario_dir / "trace.jsonl"
    digest = hashlib.sha256(validated.encode("utf-8")).hexdigest()[:8]
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", validated).strip("-._")[:48] or "session"
    return scenario_dir / "sessions" / f"{slug}-{digest}" / "trace.jsonl"


def _atomic_write_lines(path: Path, lines: Sequence[str]) -> None:
    """Write ``lines`` as newline-terminated text atomically (temp file + fsync + rename)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            for line in lines:
                handle.write(f"{line}\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except BaseException:
        with suppress(FileNotFoundError):
            temp_path.unlink()
        raise


def _write_jsonl(path: Path, lines: Sequence[str]) -> None:
    _atomic_write_lines(path, lines)


def write_session_bundle(
    directory: Path | str,
    *,
    manifest: SessionManifest,
    reports: Sequence[TickReport],
    decisions: Mapping[int, Mapping[str, AgentDecision]],
    degraded_reports: Mapping[int, Mapping[str, AgentTurnReport]],
    external: Mapping[int, Sequence[ExternalEventRecord]],
    player_turns: Mapping[int, Sequence[PlayerTurn]] | None = None,
) -> Path:
    """Write a fresh session bundle directory (manifest + trace + decisions + external ingress)."""
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    ordered_reports = sorted(reports, key=lambda report: report.tick_id)
    manifest_text = json.dumps(
        manifest.model_dump(mode="json"),
        sort_keys=True,
        ensure_ascii=False,
        indent=2,
    )
    # D58-D6: every bundle file is written atomically (temp file + fsync + rename) and the
    # manifest is replaced last, so a concurrent reader never sees a partial JSON/JSONL file.
    _write_jsonl(
        root / TRACE_FILE,
        [
            json.dumps(report.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"))
            for report in ordered_reports
        ],
    )
    last_tick = manifest.last_tick
    decision_lines: list[str] = []
    external_lines: list[str] = []
    for tick_id in range(last_tick + 1):
        decision_record = TickDecisionsRecord(
            tick_id=tick_id,
            decisions=dict(decisions.get(tick_id, {})),
            degraded_reports=dict(degraded_reports.get(tick_id, {})),
            player_turns=tuple((player_turns or {}).get(tick_id, ())),
        )
        decision_lines.append(
            json.dumps(
                decision_record.model_dump(mode="json"),
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )
        external_record = TickExternalRecord(
            tick_id=tick_id,
            records=tuple(external.get(tick_id, ())),
        )
        external_lines.append(
            json.dumps(
                external_record.model_dump(mode="json"),
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )
    _write_jsonl(root / DECISIONS_FILE, decision_lines)
    _write_jsonl(root / EXTERNAL_EVENTS_FILE, external_lines)
    _atomic_write_lines(root / MANIFEST_FILE, manifest_text.splitlines())
    return root


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SessionError(f"cannot read session bundle file {path}: {exc}") from exc


def _load_json(path: Path) -> Any:
    text = _read_text(path)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SessionIntegrityError(f"malformed JSON in {path.name}: {exc}") from exc


def _load_jsonl(path: Path) -> list[Any]:
    text = _read_text(path)
    rows: list[Any] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SessionIntegrityError(
                f"malformed JSON in {path.name}:{line_number}: {exc}"
            ) from exc
    return rows


def read_session_bundle(directory: Path | str) -> SessionBundle:
    """Read and validate a session bundle directory into a :class:`SessionBundle`."""
    root = Path(directory)
    manifest_raw = _load_json(root / MANIFEST_FILE)
    try:
        manifest = SessionManifest.model_validate(manifest_raw)
    except Exception as exc:
        raise SessionIntegrityError(f"invalid session manifest: {exc}") from exc

    reports: list[TickReport] = []
    for index, row in enumerate(_load_jsonl(root / TRACE_FILE), start=1):
        try:
            reports.append(TickReport.model_validate(row))
        except Exception as exc:
            raise SessionIntegrityError(f"invalid trace record {index}: {exc}") from exc

    decisions: dict[int, dict[str, AgentDecision]] = {}
    degraded: dict[int, dict[str, AgentTurnReport]] = {}
    player_turns: dict[int, tuple[PlayerTurn, ...]] = {}
    for index, row in enumerate(_load_jsonl(root / DECISIONS_FILE), start=1):
        try:
            record = TickDecisionsRecord.model_validate(row)
        except Exception as exc:
            raise SessionIntegrityError(f"invalid decisions record {index}: {exc}") from exc
        decisions[record.tick_id] = dict(record.decisions)
        degraded[record.tick_id] = dict(record.degraded_reports)
        player_turns[record.tick_id] = tuple(record.player_turns)

    external: dict[int, tuple[ExternalEventRecord, ...]] = {}
    for index, row in enumerate(_load_jsonl(root / EXTERNAL_EVENTS_FILE), start=1):
        try:
            external_record = TickExternalRecord.model_validate(row)
        except Exception as exc:
            raise SessionIntegrityError(f"invalid external-events record {index}: {exc}") from exc
        external[external_record.tick_id] = external_record.records

    return SessionBundle(
        manifest=manifest,
        reports=tuple(reports),
        decisions=decisions,
        degraded_reports=degraded,
        external=external,
        player_turns=player_turns,
    )
