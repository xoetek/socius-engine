"""Entity model validation (INV-01, INV-06, INV-08 shape)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    Agent,
    Event,
    Fact,
    Item,
    Source,
    Task,
    Truth,
    Visibility,
)


def test_agent_defaults():
    a = Agent(key="kael", name="Kael", gender="female", birth_tick=0)
    assert a.label == "Agent"
    assert a.status == "alive"
    assert a.cognitive_state == "ACTIVE"
    assert a.mood == 0.5 and a.energy == 1.0
    assert a.id  # UUIDv7 string generated


def test_agent_key_validated():
    with pytest.raises(ValidationError):
        Agent(key="Kael", name="Kael", gender="female", birth_tick=0)


def test_fact_requires_xor_object():
    with pytest.raises(ValidationError):
        Fact(key="f_x", subject_key="kael", predicate="LUBI", statement="x")  # neither object
    with pytest.raises(ValidationError):
        Fact(
            key="f_x",
            subject_key="kael",
            predicate="LUBI",
            object_key="marta",
            object_literal="marta",
            statement="x",
        )  # both


def test_fact_whitelisted_predicate():
    with pytest.raises(ValidationError):
        Fact(key="f_x", subject_key="kael", predicate="DROP", object_key="marta", statement="x")


def test_owner_visibility_requires_owner_id():
    with pytest.raises(ValidationError):
        Fact(
            key="f_x",
            subject_key="kael",
            predicate="LUBI",
            object_key="marta",
            statement="x",
            visibility=Visibility.OWNER,
        )


def test_secret_visibility_ok_without_owner():
    f = Fact(
        key="f_x",
        subject_key="kael",
        predicate="LUBI",
        object_key="marta",
        statement="x",
        visibility=Visibility.SECRET,
    )
    assert f.visibility is Visibility.SECRET


def test_item_defaults_public_unless_owned():
    i = Item(key="i_noz", name="nóż", kind="weapon")
    assert i.visibility is Visibility.PUBLIC  # unowned items are location-visible
    owned = Item(
        key="i_noz", name="nóż", kind="weapon", visibility=Visibility.OWNER, owner_id="barris"
    )
    assert owned.visibility is Visibility.OWNER


def test_event_visibility_guard():
    with pytest.raises(ValidationError):
        Event(
            key="e_x",
            kind="dialogue",
            tick=0,
            summary="x",
            actor_key="kael",
            visibility=Visibility.GROUP,
        )  # GROUP without owner_id


def test_task_priority_bounds():
    with pytest.raises(ValidationError):
        Task(key="t_x", title="x", priority=11)


def test_fact_defaults_for_world_init():
    f = Fact(
        key="f_seed",
        subject_key="barris",
        predicate="MA_DŁUG",
        object_key="kael",
        amount=20,
        statement="Barris winien Kaelowi 20 grzywien",
        source=Source.WORLD_INIT,
    )
    assert f.truth is Truth.OBJECTIVE
    assert f.status == "active"
    assert f.valid_from_tick == 0
