"""D55 session save/rewind bundle: portable JSON/JSONL manifest + trace + recorded inputs.

The bundle is deliberately plain JSON/JSONL (no binary graph format, no retention/pruning): a
manifest fingerprints the fixture, seed, profile and prompt surface, ``trace.jsonl`` carries the
``TickReport`` records, and ``decisions.jsonl`` / ``external_events.jsonl`` carry the recorded
ingress needed for an adapter-free replay to a requested tick.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ..domain import (
    AgentDecision,
    AgentTurnReport,
    ExternalEventRecord,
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


class TickDecisionsRecord(BaseModel):
    """One tick line in ``decisions.jsonl``: recorded decisions + degraded turn reports."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tick_id: int = Field(ge=0)
    decisions: dict[str, AgentDecision] = Field(default_factory=dict)
    degraded_reports: dict[str, AgentTurnReport] = Field(default_factory=dict)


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


def _write_jsonl(path: Path, lines: Sequence[str]) -> None:
    path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def write_session_bundle(
    directory: Path | str,
    *,
    manifest: SessionManifest,
    reports: Sequence[TickReport],
    decisions: Mapping[int, Mapping[str, AgentDecision]],
    degraded_reports: Mapping[int, Mapping[str, AgentTurnReport]],
    external: Mapping[int, Sequence[ExternalEventRecord]],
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
    (root / MANIFEST_FILE).write_text(manifest_text + "\n", encoding="utf-8")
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
    for index, row in enumerate(_load_jsonl(root / DECISIONS_FILE), start=1):
        try:
            record = TickDecisionsRecord.model_validate(row)
        except Exception as exc:
            raise SessionIntegrityError(f"invalid decisions record {index}: {exc}") from exc
        decisions[record.tick_id] = dict(record.decisions)
        degraded[record.tick_id] = dict(record.degraded_reports)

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
    )
