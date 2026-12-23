"""D74-T1: unit tests for the shared product-side question predicate."""

from __future__ import annotations

import pytest

from socius_engine.domain import (
    QUESTION_PREDICATE_RULE,
    QUESTION_TOKENS,
    is_question,
    normalise_question_tokens,
    question_marker,
)


def test_token_set_is_the_disclosed_harness_list() -> None:
    expected = frozenset(
        {
            "czy",
            "dlaczego",
            "gdzie",
            "ile",
            "jaka",
            "jakie",
            "jaki",
            "kiedy",
            "kto",
            "odpowiedz",
            "podaj",
            "pokaż",
            "powiedz",
            "wyjaśnij",
        }
    )
    assert expected == QUESTION_TOKENS
    assert QUESTION_PREDICATE_RULE == (
        "'?' or a token in QUESTION_TOKENS (lexical proxy, not comprehension)"
    )


def test_question_mark_wins_over_tokens() -> None:
    assert question_marker("Czy to działa?") == "?"
    assert question_marker("pokaż mi to?") == "?"
    # The raw-text check happens before punctuation stripping, even with explicit tokens.
    assert question_marker("zwykłe zdanie?", tokens=("czy",)) == "?"
    assert question_marker("?", tokens=()) == "?"


@pytest.mark.parametrize(
    "text",
    [
        "czy idziesz do tawerny",
        "dlaczego milczysz",
        "gdzie jest klucz",
        "ile masz monet",
        "jaka jest pogoda",
        "jakie masz plany",
        "jaki jest cel",
        "kiedy wracasz",
        "kto tam byl",
        "odpowiedz mi teraz",
        "podaj swoja cene",
        "pokaż mi drogę",
        "powiedz mi prawdę",
        "wyjaśnij ten spór",
    ],
)
def test_token_table_markers(text: str) -> None:
    assert question_marker(text) in QUESTION_TOKENS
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
def test_token_table_marker_identity(text: str, expected: str) -> None:
    assert question_marker(text) == expected


def test_jak_is_not_a_question_marker() -> None:
    assert "jak" not in QUESTION_TOKENS
    assert question_marker("jak mówiłem wcześniej") is None
    assert is_question("jak mówiłem wcześniej") is False


def test_pokaz_without_diacritic_is_not_a_marker() -> None:
    assert question_marker("pokaz mi to") is None


def test_statement_is_not_a_question() -> None:
    assert question_marker("Idę do tawerny jutro.") is None
    assert is_question("Idę do tawerny jutro.") is False


def test_normalisation_strips_punctuation_and_casefolds() -> None:
    assert normalise_question_tokens("Czy, GDZIE?!") == ("czy", "gdzie")
    assert normalise_question_tokens("  Pokaż—mi   to. ") == ("pokaż", "mi", "to")
    assert normalise_question_tokens("") == ()
    # Punctuation between characters becomes a space, so tokens split rather than merge.
    assert normalise_question_tokens("kto,ile") == ("kto", "ile")


def test_case_and_punctuation_normalisation_for_marker() -> None:
    assert question_marker("CZY, idziesz?") == "?"
    assert question_marker("CZY, idziesz") == "czy"
    assert question_marker("«Gdzie» jest klucz…") == "gdzie"
    assert question_marker("POWIEDZ: nic") == "powiedz"


def test_non_string_returns_none() -> None:
    assert question_marker(None) is None
    assert question_marker(123) is None
    assert question_marker(["czy"]) is None
    assert is_question(None) is False
    assert is_question(42) is False


def test_tokens_override_param() -> None:
    # Supplied tokens replace the normalised text; the raw "?" check still comes first.
    assert question_marker("coś zupełnie innego", tokens=("kto", "czy")) == "kto"
    assert question_marker("coś zupełnie innego", tokens=("nie", "gdzie")) == "gdzie"
    assert question_marker("czy idziesz", tokens=("brak",)) is None
    assert question_marker("czy idziesz", tokens=("brak", "?")) is None
