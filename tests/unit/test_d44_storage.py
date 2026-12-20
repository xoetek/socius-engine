"""D44 create_task storage contract tests (no Neo4j required)."""

from __future__ import annotations

import json
import re
from typing import Any, get_args

import pytest

from socius_engine.domain import (
    AgentDecision,
    ErrorCode,
    TurnRejected,
    ValidatedAction,
    ValidatedTurn,
    WriteActionKind,
)
from socius_engine.graph.queries import write_query
from socius_engine.graph.writer import (
    _GUARD_BY_KIND,
    _LEASE_GUARDED,
    _VERSION_GUARDED,
    TEMPLATE_BY_KIND,
    Writer,
)


class _ForbiddenTx:
    """A transaction that fails the test if the writer touches it before validating."""

    async def run(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("tx must not be used when params are invalid")


def _turn(
    actions: tuple[ValidatedAction, ...] = (),
    *,
    agent_key: str = "kael",
    expected_versions: dict[str, int] | None = None,
) -> ValidatedTurn:
    return ValidatedTurn(
        turn_id="d44-turn",
        session_id="s",
        tick=1,
        agent_key=agent_key,
        graph_version=0,
        expected_versions=expected_versions or {},
        actions=actions,
    )


def _writer() -> Writer:
    return Writer.__new__(Writer)


def _base_params() -> dict[str, Any]:
    return {
        "task_key": "daily:1:kael:0",
        "assignee": "kael",
        "title": "Porozmawiaj z barris",
        "priority": 5,
        "due_tick": 19,
    }


def _template_code() -> str:
    text = write_query("T15_create_task")
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))


def _flat_template() -> str:
    return " ".join(_template_code().split())


# --------------------------------------------------------------------------- template / maps


def test_t15_template_contract():
    code = _template_code()
    flat = _flat_template()
    assert "MATCH (a:Entity:Agent {key: $assignee})" in code
    assert "MERGE (t:Entity:Task {key: $task_key})" in code
    assert "ON CREATE SET" in code
    for fragment in (
        "t.id = 'task_' + $task_key",
        "t.label = 'Task'",
        "t.title = $title",
        "t.description = $description",
        "t.status = 'open'",
        "t.priority = $priority",
        "t.assignee_key = $assignee",
        "t.created_by = $created_by",
        "t.due_tick = $due_tick",
        "t.progress = 0.0",
        "t.location_key = $location_key",
        "t.source = $source",
        "t.confidence = $confidence",
        "t.visibility = 'PUBLIC'",
        "t.schema_version = 1",
        "t.created_tick = $tick",
        "t.updated_tick = $tick",
        "t.version = 1",
    ):
        assert fragment in flat, f"missing task field assignment: {fragment}"
    assert "MERGE (a)-[r:ASSIGNED_TO]->(t)" in code
    for fragment in (
        "r.role = 'assignee'",
        "r.assigned_tick = $tick",
        "r.valid_from_tick = $tick",
        "r.valid_to_tick = NULL",
        "r.source = $source",
        "r.version = 1",
    ):
        assert fragment in flat, f"missing ASSIGNED_TO edge assignment: {fragment}"
    assert "RETURN t.key AS key, t.version AS version" in code
    # MERGE-create: no prior node version -> no optimistic guard in the template.
    assert "$expected_version" not in code


def test_t15_template_creates_no_event_or_fact():
    code = _template_code()
    assert "Event" not in code
    assert "Fact" not in code
    assert "MERGE (e:" not in code
    assert "UPDATES" not in code
    assert "PARTICIPATED_IN" not in code
    assert "PRODUCED" not in code


def test_template_and_guard_maps_route_create_task_to_t15():
    assert TEMPLATE_BY_KIND["create_task"] == "T15_create_task"
    assert "create_task" in get_args(WriteActionKind)
    # MERGE-create: no version guard, no per-agent lease, no node guard mapping.
    assert "create_task" not in _VERSION_GUARDED
    assert "create_task" not in _LEASE_GUARDED
    assert "create_task" not in _GUARD_BY_KIND


def test_create_task_is_not_exposed_in_the_llm_action_schema():
    schema = AgentDecision.model_json_schema(mode="validation")
    rendered = json.dumps(schema)
    assert "create_task" not in rendered
    assert "CREATE_TASK" not in rendered
    assert "CreateTask" not in set(schema.get("$defs", {}))


# --------------------------------------------------------------------------- params


def test_valid_params_are_normalised_and_defaulted():
    params = Writer._create_task_params(_base_params())
    assert params["task_key"] == "daily:1:kael:0"
    assert params["assignee"] == "kael"
    assert params["title"] == "Porozmawiaj z barris"
    assert params["priority"] == 5
    assert params["due_tick"] == 19
    assert params["created_by"] == "planner"
    assert params["description"] is None
    assert params["location_key"] is None
    assert params["confidence"] == 1.0
    assert isinstance(params["confidence"], float)
    assert params["source"] == "system"


def test_valid_optional_overrides_are_kept():
    raw = _base_params()
    raw.update(
        {
            "created_by": "narrator",
            "description": "Odwiedź karczmę",
            "location_key": "karczma",
            "confidence": 0.5,
            "source": "llm",
        }
    )
    params = Writer._create_task_params(raw)
    assert params["created_by"] == "narrator"
    assert params["description"] == "Odwiedź karczmę"
    assert params["location_key"] == "karczma"
    assert params["confidence"] == 0.5
    assert params["source"] == "llm"


def test_params_hook_binds_every_template_parameter():
    action = ValidatedAction(kind="create_task", params=_base_params())
    turn = _turn((action,))
    params = _writer()._params(turn, action, 0)
    assert params["tick"] == 1
    assert params["task_key"] == "daily:1:kael:0"
    assert params["assignee"] == "kael"
    assert params["title"] == "Porozmawiaj z barris"
    assert params["priority"] == 5
    assert params["due_tick"] == 19
    assert params["created_by"] == "planner"
    assert params["description"] is None
    assert params["location_key"] is None
    assert params["confidence"] == 1.0
    assert params["source"] == "system"
    # The writer never emits an optimistic guard for create_task.
    assert "expected_version" not in params

    referenced = set(re.findall(r"\$([A-Za-z_][A-Za-z0-9_]*)", write_query("T15_create_task")))
    assert referenced, "expected parameters in T15_create_task.cypher"
    missing = referenced - params.keys()
    assert not missing, f"params hook does not bind T15 parameters: {sorted(missing)}"


@pytest.mark.parametrize("missing", ["task_key", "assignee", "title", "priority", "due_tick"])
def test_missing_required_param_raises_typed_missing_field(missing: str):
    raw = _base_params()
    del raw[missing]
    with pytest.raises(TurnRejected) as exc:
        Writer._create_task_params(raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


@pytest.mark.parametrize("missing", ["task_key", "assignee", "title", "priority", "due_tick"])
def test_none_required_param_raises_typed_missing_field(missing: str):
    raw = _base_params()
    raw[missing] = None
    with pytest.raises(TurnRejected) as exc:
        Writer._create_task_params(raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD


_INVALID_VALUES: list[tuple[str, Any]] = [
    ("task_key", ""),
    ("task_key", "ab"),
    ("task_key", "Bad:1:kael:0"),
    ("task_key", "bad key"),
    ("task_key", "d" * 81),
    ("task_key", 123),
    ("assignee", ""),
    ("assignee", "Kael"),
    ("assignee", "bad key"),
    ("assignee", "x"),
    ("assignee", 5),
    ("title", ""),
    ("title", "   "),
    ("title", "x" * 81),
    ("title", 123),
    ("title", ["title"]),
    ("priority", True),
    ("priority", False),
    ("priority", "5"),
    ("priority", 5.0),
    ("priority", -1),
    ("priority", 11),
    ("due_tick", True),
    ("due_tick", -1),
    ("due_tick", "19"),
    ("due_tick", 19.0),
    ("created_by", ""),
    ("created_by", 123),
    ("created_by", None),
    ("description", 123),
    ("description", "x" * 401),
    ("location_key", ""),
    ("location_key", "BAD KEY"),
    ("location_key", 123),
    ("confidence", True),
    ("confidence", 1.5),
    ("confidence", -0.1),
    ("confidence", "0.5"),
    ("confidence", float("nan")),
    ("confidence", float("inf")),
    ("confidence", None),
    ("source", ""),
    ("source", 123),
    ("source", None),
]


@pytest.mark.parametrize("field,bad", _INVALID_VALUES)
def test_invalid_param_raises_typed_schema_type(field: str, bad: Any):
    raw = _base_params()
    raw[field] = bad
    with pytest.raises(TurnRejected) as exc:
        Writer._create_task_params(raw)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


async def test_apply_rejects_invalid_params_before_touching_transaction():
    action = ValidatedAction(
        kind="create_task",
        params={**_base_params(), "priority": 99},
    )
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_TYPE


async def test_apply_rejects_missing_param_before_touching_transaction():
    raw = _base_params()
    del raw["task_key"]
    action = ValidatedAction(kind="create_task", params=raw)
    turn = _turn((action,))
    with pytest.raises(TurnRejected) as exc:
        await Writer._apply(_writer(), _ForbiddenTx(), turn, action, 0)
    assert exc.value.code is ErrorCode.E_SCHEMA_MISSING_FIELD
