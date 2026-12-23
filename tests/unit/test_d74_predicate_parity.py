"""D74-D1: the benchmark metric path and the shared product question predicate must agree.

One predicate, two callers. These tests pin that ``benchmarks.harness.metrics`` delegates to
``socius_engine.domain.questions`` (no second token copy) and that both paths return the same
marker for the disclosed token table, the ``?`` rule and the excluded Polish ``jak``.
"""

from __future__ import annotations

import inspect
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness import metrics
from benchmarks.harness.metrics import Utterance, _question_marker, answerhood_from_reports

from socius_engine.domain import (
    QUESTION_PREDICATE_RULE,
    QUESTION_TOKENS,
    DispatchCommand,
    SpeakTo,
    TickReport,
    is_question,
    question_marker,
)

TOKEN_CASES = (
    "czy idziesz do tawerny",
    "gdzie jest klucz",
    "kto tam byl",
    "ile masz monet",
    "kiedy wracasz",
    "dlaczego milczysz",
    "jaki jest cel",
    "jaka jest pogoda",
    "jakie masz plany",
    "odpowiedz mi teraz",
    "podaj swoja cene",
    "pokaż mi drogę",
    "powiedz mi prawdę",
    "wyjaśnij ten spór",
)

NON_QUESTION_CASES = (
    "",
    "   ",
    "Idę do tawerny jutro.",
    "jak mówiłem wcześniej",
    "Jak to zrobić bez znaku zapytania",
    "Widziałem agenta 0011 na targu",
    "pokaz mi to",
)


def _utterance(text: str) -> Utterance:
    return Utterance(
        tick=1,
        speaker="a:kael",
        addressee="a:mira",
        text=text,
        normalised=metrics._normalise_utterance(text),
    )


def test_metrics_has_no_local_token_copy() -> None:
    assert not hasattr(metrics, "QUESTION_TOKENS")
    source = inspect.getsource(metrics)
    assert "QUESTION_TOKENS = frozenset(" not in source
    assert "socius_engine.domain.questions" in source


@pytest.mark.parametrize("text", TOKEN_CASES)
def test_token_table_parity(text: str) -> None:
    marker = question_marker(text)
    assert marker in QUESTION_TOKENS
    assert _question_marker(_utterance(text)) == marker
    assert is_question(text) is True


@pytest.mark.parametrize(
    "text,expected",
    [
        ("czy idziesz", "czy"),
        ("gdzie jest klucz", "gdzie"),
        ("kto tam byl", "kto"),
        ("ile masz monet", "ile"),
        ("kiedy wracasz", "kiedy"),
        ("dlaczego milczysz", "dlaczego"),
        ("odpowiedz mi teraz", "odpowiedz"),
        ("podaj swoja cene", "podaj"),
        ("pokaż mi drogę", "pokaż"),
        ("powiedz mi prawdę", "powiedz"),
        ("wyjaśnij ten spór", "wyjaśnij"),
        ("jaki jest cel", "jaki"),
        ("jaka jest pogoda", "jaka"),
        ("jakie masz plany", "jakie"),
    ],
)
def test_token_marker_identity_parity(text: str, expected: str) -> None:
    assert _question_marker(_utterance(text)) == expected
    assert question_marker(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Czy to działa?",
        "Jak się masz?",
        "pokaż mi to?",
        "?",
        "Kto tam?",
        "zwykłe zdanie?",
    ],
)
def test_question_mark_wins_in_both_paths(text: str) -> None:
    assert question_marker(text) == "?"
    assert is_question(text) is True
    assert _question_marker(_utterance(text)) == "?"


def test_jak_excluded_in_both_paths() -> None:
    assert "jak" not in QUESTION_TOKENS
    for text in ("jak mówiłem", "jak mówiłem wcześniej", "Jak to zrobić"):
        assert question_marker(text) is None
        assert is_question(text) is False
        assert _question_marker(_utterance(text)) is None


@pytest.mark.parametrize("text", NON_QUESTION_CASES)
def test_non_questions_parity(text: str) -> None:
    assert question_marker(text) is None
    assert is_question(text) is False
    assert _question_marker(_utterance(text)) is None


def test_case_and_punctuation_parity() -> None:
    for text in ("CZY, idziesz?", "Kto, ile—razy?"):
        assert _question_marker(_utterance(text)) == question_marker(text)
    # Casefolded but punctuation-stripped tokens still carry the marker without a "?".
    assert question_marker("CZY idziesz") == "czy"
    assert _question_marker(_utterance("CZY idziesz")) == "czy"
    assert question_marker("Kto,ile") == "kto"
    assert _question_marker(_utterance("Kto,ile")) == "kto"


def _command(action: Any, *, agent: str, tick: int) -> DispatchCommand:
    return DispatchCommand(
        command_id=f"00000000-0000-4000-8000-{tick:012d}",
        tick_id=tick,
        session_id="d74",
        agent_id=agent,
        decision_id=f"00000000-0000-4000-9000-{tick:012d}",
        action=action,
        commit_tx_id=f"t{tick}",
        graph_version=tick,
        issued_at=datetime(2026, 1, 1, tzinfo=UTC),
        idempotency_key="0" * 64,
    )


def _speak(tick: int, agent: str, target: str, dialogue: str) -> DispatchCommand:
    return _command(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id=f"a:{target}",
            dialogue=dialogue,
            rationale="mówię",
        ),
        agent=agent,
        tick=tick,
    )


def _tick(tick: int, commands: tuple[DispatchCommand, ...] = ()) -> TickReport:
    return TickReport(
        session_id="d74",
        tick_id=tick,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        agents=(),
        commands=commands,
        trace_id=f"d74:{tick}",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_answerhood_uses_shared_predicate() -> None:
    reports = [
        _tick(1, (_speak(1, "a:kael", "mira", "kto pilnuje bramy"),)),
        _tick(2, (_speak(2, "a:kael", "mira", "jak mówiłem wcześniej"),)),
        _tick(3, (_speak(3, "a:kael", "mira", "gdzie jest klucz"),)),
    ]
    answerhood = answerhood_from_reports(reports)
    # The "kto" and "gdzie" utterances count as questions; "jak mówiłem wcześniej" does not.
    assert answerhood["questions"] == 2
    assert answerhood["question_markers"] == {"gdzie": 1, "kto": 1}
    assert answerhood["question_predicate"] == QUESTION_PREDICATE_RULE
    assert answerhood["question_predicate"] == (
        "'?' or a token in QUESTION_TOKENS (lexical proxy, not comprehension)"
    )
    assert answerhood["question_markers"] == {
        marker: count
        for marker, count in answerhood["question_markers"].items()
        if is_question(marker)
    }
    assert "jak" not in answerhood["question_markers"]
