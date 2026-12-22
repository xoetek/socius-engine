"""D55 integration: host-paced API, D54 host ingress, interactive profile and save/rewind."""

from __future__ import annotations

import json
import shutil
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, timedelta
from pathlib import Path
from typing import Any

import pytest

from socius_engine.api import SessionIntegrityError, create_engine
from socius_engine.api.mock import AgentMockInference
from socius_engine.cli.commands.common import load_world_fixture
from socius_engine.config import Settings
from socius_engine.graph import MigrationRunner, Neo4jConnection, load_fixture
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.provisioning import provision_role_users
from socius_engine.orchestrator.tick_engine import EXTERNAL_EVENT_EPOCH
from socius_engine.simulation import Observation, ScriptedAdapter, WorldSnapshot, deterministic_uuid

SEED = 42
AGENTS = ["kael", "barris", "marta"]


def _settings(uri: str) -> Settings:
    return Settings(
        neo4j_uri=uri,
        neo4j_user="neo4j",
        neo4j_password="testpass",
        neo4j_database="neo4j",
        batch_size=16,
        interactive=False,
        interactive_system2_every=None,
        _env_file=None,
    )


async def _reseed(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)
        await MigrationRunner(conn.driver).apply()
        await provision_role_users(
            conn.driver,
            read_user="socius_ro",
            read_password="socius_ro",
            write_user="socius_rw",
            write_password="socius_rw",
        )
        await load_fixture(conn.driver, load_world_fixture("demo"))


async def _cleanup(uri: str) -> None:
    conn = Neo4jConnection(uri, "neo4j", "testpass")
    async with conn:
        await reset_world(conn.driver)


class _CountingScriptedAdapter(ScriptedAdapter):
    """ScriptedAdapter that counts every protocol call and can emit one row per tick."""

    def __init__(self, *, emit_external: bool = False) -> None:
        super().__init__()
        self.calls: Counter[str] = Counter()
        self._emit_external = emit_external
        self.rows_by_tick: dict[int, list[dict[str, Any]]] = {}

    async def initialize_world(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot:
        self.calls["initialize_world"] += 1
        return await super().initialize_world(world, seed=seed)

    async def get_observations(
        self, tick: int, *, agent_ids: Sequence[str] | None = None
    ) -> Sequence[Observation]:
        self.calls["get_observations"] += 1
        return await super().get_observations(tick, agent_ids=agent_ids)

    async def apply_actions(self, tick: int, commands: Sequence[Any]) -> Sequence[str]:
        self.calls["apply_actions"] += 1
        return await super().apply_actions(tick, commands)

    async def get_world_snapshot(self) -> WorldSnapshot:
        self.calls["get_world_snapshot"] += 1
        return await super().get_world_snapshot()

    async def drain_external_events(self, tick: int) -> Sequence[Mapping[str, Any]]:
        self.calls["drain_external_events"] += 1
        rows = list(await super().drain_external_events(tick))
        if self._emit_external:
            row = {
                "agent_id": "kael",
                "summary": f"adapter sygnał {tick}",
                "target_ids": ["marta"],
                "location_id": "karczma",
            }
            rows.append(row)
            self.rows_by_tick.setdefault(tick, []).append(row)
        return rows

    async def on_tick_end(self, tick: int, *, committed: Sequence[Any]) -> None:
        self.calls["on_tick_end"] += 1
        await super().on_tick_end(tick, committed=committed)

    async def close(self) -> None:
        self.calls["close"] += 1
        await super().close()


class _RecordingMockInference(AgentMockInference):
    """AgentMockInference that records every prompt for host-ingress visibility checks."""

    def __init__(self, agents: Sequence[str]) -> None:
        super().__init__(agents)
        self.prompts: list[list[Mapping[str, str]]] = []

    async def generate(self, messages: Any, **kwargs: Any) -> Any:
        self.prompts.append([dict(message) for message in messages])
        return await super().generate(messages, **kwargs)


def test_host_paced_api_step_submit_external_event_and_interactive_profile(
    neo4j_container: Any, tmp_path: Path
) -> None:
    import asyncio

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)

    async def _run() -> None:
        await _reseed(uri)
        adapter = _CountingScriptedAdapter()
        inference = _RecordingMockInference(AGENTS)
        trace_path = tmp_path / "host-paced-trace.jsonl"
        engine = await create_engine(
            settings=settings,
            adapter=adapter,
            inference=inference,
            scenario="demo",
            seed=SEED,
            trace_path=trace_path,
            interactive=True,
            batch_size=1,
        )
        async with engine:
            assert engine.interactive is True
            assert engine.seed == SEED
            assert engine.next_tick == 0

            engine.submit_external_event(
                summary="Sekretny sygnał od gospoda",
                actor_id="kael",
                target_ids=("marta",),
                location_id="karczma",
            )
            first = await engine.step()
            assert first.tick_id == 0
            assert engine.next_tick == 1
            assert first.status == "COMMIT"
            assert len(first.external_events) == 1
            record = first.external_events[0]
            assert record.ordinal == 0
            assert record.payload == {"summary": "Sekretny sygnał od gospoda"}
            assert record.actor_id == "kael"
            assert record.target_ids == ("marta",)
            assert record.location_id == "karczma"
            assert record.occurred_at == EXTERNAL_EVENT_EPOCH + timedelta(seconds=0)
            assert record.occurred_at.tzinfo == UTC
            canonical = json.dumps(
                {
                    "actor_id": "kael",
                    "location_id": "karczma",
                    "summary": "Sekretny sygnał od gospoda",
                    "target_ids": ["marta"],
                },
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
            )
            assert str(record.event_id) == deterministic_uuid(
                engine.session_id, "0", "0", canonical
            )

            # The host input reached the tick prompt through the recorded ingress (obeyed next tick).
            assert any(
                "Sekretny sygnał od gospoda" in str(message.get("content", ""))
                for messages in inference.prompts
                for message in messages
            )

            # Per-tick reports and dispatched commands are readable from the host surface.
            assert engine.commands == tuple(
                command for report in engine.reports for command in report.commands
            )
            reports = await engine.run(2)
            assert [report.tick_id for report in reports] == [1, 2]
            assert engine.next_tick == 3
            assert [report.tick_id for report in engine.reports] == [0, 1, 2]
            assert engine.world_commands
            assert all(command.tick < 3 for command in engine.world_commands)

            # Trace JSONL records the host ingress with the deterministic id.
            trace_rows = [
                json.loads(line)
                for line in trace_path.read_text(encoding="utf-8").splitlines()
                if line
            ]
            assert len(trace_rows) == 3
            assert trace_rows[0]["external_events"][0]["payload"] == {
                "summary": "Sekretny sygnał od gospoda"
            }

    try:
        asyncio.run(_run())
    finally:
        asyncio.run(_cleanup(uri))


def test_non_interactive_default_profile_keeps_identical_mock_digests(
    neo4j_container: Any, tmp_path: Path
) -> None:
    import asyncio

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)

    async def _run_digests(*, interactive: bool, name: str) -> list[str]:
        await _reseed(uri)
        engine = await create_engine(
            settings=settings,
            adapter=_CountingScriptedAdapter(),
            scenario="demo",
            seed=SEED,
            trace_path=tmp_path / f"{name}.jsonl",
            mock=True,
            batch_size=1,
            interactive=interactive,
        )
        async with engine:
            assert engine.interactive is interactive
            reports = await engine.run(3)
            return [report.deterministic_digest() for report in reports]

    async def _run() -> None:
        default_digests = await _run_digests(interactive=False, name="default")
        interactive_digests = await _run_digests(interactive=True, name="interactive")
        # Interactive profile is explicit and default-off: without S2/repairs the mock digest
        # chain is identical, and the default path is unchanged.
        assert default_digests == interactive_digests
        assert len(default_digests) == 3

    try:
        asyncio.run(_run())
    finally:
        asyncio.run(_cleanup(uri))


def test_save_session_rewind_roundtrip_is_adapter_free_and_verifies_digest_chain(
    neo4j_container: Any, tmp_path: Path
) -> None:
    import asyncio

    uri = neo4j_container.get_connection_url()
    settings = _settings(uri)

    async def _run() -> None:
        await _reseed(uri)
        adapter = _CountingScriptedAdapter(emit_external=True)
        engine = await create_engine(
            settings=settings,
            adapter=adapter,
            scenario="demo",
            seed=SEED,
            trace_path=tmp_path / "live-trace.jsonl",
            mock=True,
            batch_size=16,
            interactive=True,
        )
        async with engine:
            original = [await engine.step()]
            engine.submit_external_event(
                summary="host sygnał", actor_id="kael", target_ids=("marta",)
            )
            for _ in range(4):
                original.append(await engine.step())
            assert [report.tick_id for report in original] == [0, 1, 2, 3, 4]
            original_digests = [report.deterministic_digest() for report in original]

            adapter.calls.clear()
            save_dir = tmp_path / "session"
            saved_path = await engine.save_session(save_dir)
            assert saved_path == save_dir
            for name in (
                "manifest.json",
                "trace.jsonl",
                "decisions.jsonl",
                "external_events.jsonl",
            ):
                assert (save_dir / name).is_file(), name

            manifest = json.loads((save_dir / "manifest.json").read_text(encoding="utf-8"))
            assert manifest["bundle_version"] == 1
            assert manifest["seed"] == SEED
            assert manifest["session_id"] == "run:42"
            assert manifest["last_tick"] == 4
            assert manifest["profile"]["interactive"] is True
            assert manifest["profile"]["batch_size"] == 16
            assert len(manifest["fixture_sha256"]) == 64
            assert len(manifest["prompt_manifest_sha256"]) == 64
            assert [entry["tick_id"] for entry in manifest["tick_digests"]] == [0, 1, 2, 3, 4]
            assert [entry["deterministic_digest"] for entry in manifest["tick_digests"]] == (
                original_digests
            )
            assert len((save_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines()) == 5
            assert len((save_dir / "decisions.jsonl").read_text(encoding="utf-8").splitlines()) == 5
            assert (
                len((save_dir / "external_events.jsonl").read_text(encoding="utf-8").splitlines())
                == 5
            )
            external_rows = [
                json.loads(line)
                for line in (save_dir / "external_events.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
            ]
            # Tick 1 carried both the adapter row and the queued host event.
            assert len(external_rows[1]["records"]) == 2
            assert external_rows[1]["records"][1]["payload"] == {"summary": "host sygnał"}

            # Rewind to tick 2: world reset + recorded replay, adapter never called.
            rewind_report = await engine.rewind(2)
            assert adapter.calls == {}
            assert rewind_report.tick_id == 2
            assert rewind_report.deterministic_digest() == original_digests[2]
            assert engine.next_tick == 3
            assert [report.tick_id for report in engine.reports] == [0, 1, 2]
            assert [report.deterministic_digest() for report in engine.reports] == (
                original_digests[:3]
            )

            # Hands the session back to the host: the next live step reproduces tick 3.
            resumed = await engine.step()
            assert resumed.tick_id == 3
            assert resumed.deterministic_digest() == original_digests[3]
            assert adapter.calls  # live stepping calls the adapter again after the rewind

            # Tampered manifest digest is refused (before any reset/adapter call).
            tampered_manifest = tmp_path / "tampered-manifest"
            shutil.copytree(save_dir, tampered_manifest)
            manifest_data = json.loads(
                (tampered_manifest / "manifest.json").read_text(encoding="utf-8")
            )
            manifest_data["tick_digests"][1]["deterministic_digest"] = "0" * 64
            (tampered_manifest / "manifest.json").write_text(
                json.dumps(manifest_data), encoding="utf-8"
            )
            calls_before = dict(adapter.calls)
            with pytest.raises(SessionIntegrityError):
                await engine.rewind(2, session_dir=tampered_manifest)
            assert dict(adapter.calls) == calls_before

            # Tampered trace digest is refused too.
            tampered_trace = tmp_path / "tampered-trace"
            shutil.copytree(save_dir, tampered_trace)
            trace_lines = (tampered_trace / "trace.jsonl").read_text(encoding="utf-8").splitlines()
            record = json.loads(trace_lines[2])
            record["recorded_digest"] = "f" * 64
            trace_lines[2] = json.dumps(record)
            (tampered_trace / "trace.jsonl").write_text(
                "\n".join(trace_lines) + "\n", encoding="utf-8"
            )
            with pytest.raises(SessionIntegrityError):
                await engine.rewind(2, session_dir=tampered_trace)
            assert dict(adapter.calls) == calls_before

    try:
        asyncio.run(_run())
    finally:
        asyncio.run(_cleanup(uri))
