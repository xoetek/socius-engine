"""Shared question predicate (D74-D1).

One lexical proxy for "question-shaped" text, used by both the product context builder and the
benchmark harness so behaviour and instrument cannot drift. Zero I/O, no driver import.

The rule is deliberately narrow and disclosed, never a comprehension claim: ``?`` always counts,
otherwise the first token in :data:`QUESTION_TOKENS` decides. Polish ``jak`` is deliberately
excluded because it is mostly "as/like" ("jak mówiłem"), while ``jaki``/``jaka``/``jakie`` are
unambiguous.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence

__all__ = [
    "QUESTION_PREDICATE_RULE",
    "QUESTION_TOKENS",
    "is_question",
    "normalise_question_tokens",
    "question_marker",
]

# D74-D1: a deliberately narrow lexical proxy for "question-shaped", not comprehension. `?` always
# counts; the rest are interrogative pronouns that are rarely relative-clause markers plus explicit
# request verbs ("powiedz mi, ile...", "pokaż konkret"). Polish `jak` is deliberately excluded:
# it is mostly "as/like" here ("jak mówiłem"), while `jaki/jaka/jakie` are unambiguous. Over- and
# under-counting is disclosed instead of hidden behind a fuzzy classifier.
QUESTION_TOKENS: frozenset[str] = frozenset(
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

# D74-D1: the disclosure string carried beside every question-based metric.
QUESTION_PREDICATE_RULE: str = (
    "'?' or a token in QUESTION_TOKENS (lexical proxy, not comprehension)"
)


def normalise_question_tokens(text: str) -> tuple[str, ...]:
    """Casefold ``text``, replace Unicode punctuation with spaces, and split into tokens.

    Matches the harness repeat-gate normalisation exactly: every character whose
    :func:`unicodedata.category` starts with ``P`` becomes a space, whitespace is collapsed, and
    the resulting tokens are returned as a tuple in text order.
    """
    without_punctuation = "".join(
        " " if unicodedata.category(char).startswith("P") else char for char in text.casefold()
    )
    return tuple(without_punctuation.split())


def question_marker(text: object, tokens: Sequence[str] | None = None) -> str | None:
    """Return the lexical marker making ``text`` question-shaped, or ``None``.

    ``"?"`` in the raw text wins, checked before any punctuation stripping. Otherwise the first
    token (from ``tokens`` when supplied, else :func:`normalise_question_tokens` of ``text``) that
    is in :data:`QUESTION_TOKENS` is returned in token order. Non-``str`` text returns ``None``.
    """
    if not isinstance(text, str):
        return None
    if "?" in text:
        return "?"
    candidates = tokens if tokens is not None else normalise_question_tokens(text)
    for token in candidates:
        if token in QUESTION_TOKENS:
            return token
    return None


def is_question(text: object) -> bool:
    """Whether ``text`` is question-shaped under the disclosed lexical proxy."""
    return question_marker(text) is not None
