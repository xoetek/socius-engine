"""Neo4j 5 vs Memgraph dialect isolation (R7).

Migrations are written for Neo4j 5 Community. Memgraph is a *non-blocking nightly* compatibility
target (Q1); this module rewrites the two DDL forms that differ and keeps the rest identical.
"""

from __future__ import annotations

import re
from enum import StrEnum

__all__ = ["SHOW_CONSTRAINTS", "SHOW_INDEXES", "Dialect", "detect_dialect", "translate_statement"]


class Dialect(StrEnum):
    NEO4J = "neo4j"
    MEMGRAPH = "memgraph"


SHOW_CONSTRAINTS = "SHOW CONSTRAINTS"
SHOW_INDEXES = "SHOW INDEXES"

# `CREATE CONSTRAINT name IF NOT EXISTS FOR (n:L) REQUIRE n.p IS UNIQUE`
#   -> `CREATE CONSTRAINT ON (n:L) ASSERT n.p IS UNIQUE`
_CONSTRAINT_RE = re.compile(
    r"CREATE\s+CONSTRAINT\s+(\w+)\s+IF\s+NOT\s+EXISTS\s+FOR\s+\((\w+):(\w+)\)\s+REQUIRE\s+(\w+)\.(\w+)\s+IS\s+UNIQUE",
    re.IGNORECASE,
)
# `CREATE INDEX name IF NOT EXISTS FOR (n:L) ON (n.p)` -> `CREATE INDEX ON :L(p)`
_INDEX_RE = re.compile(
    r"CREATE\s+(?:TEXT\s+)?INDEX\s+(\w+)\s+IF\s+NOT\s+EXISTS\s+FOR\s+\((\w+):(\w+)\)\s+ON\s+\((.*?)\)",
    re.IGNORECASE,
)
_REL_INDEX_RE = re.compile(
    r"CREATE\s+INDEX\s+(\w+)\s+IF\s+NOT\s+EXISTS\s+FOR\s+\(\)\-\[(\w+):(\w+)\]\-\(\)\s+ON\s+\((.*?)\)",
    re.IGNORECASE,
)


def detect_dialect(uri: str) -> Dialect:
    return Dialect.MEMGRAPH if "memgraph" in uri.lower() else Dialect.NEO4J


def translate_statement(statement: str, dialect: Dialect) -> str:
    """Rewrite a Neo4j-5 DDL statement for the target dialect; identity for Neo4j."""
    if dialect is Dialect.NEO4J:
        return statement

    if _CONSTRAINT_RE.search(statement):
        m = _CONSTRAINT_RE.search(statement)
        assert m
        return f"CREATE CONSTRAINT ON ({m.group(2)}:{m.group(3)}) ASSERT {m.group(4)}.{m.group(5)} IS UNIQUE"

    if _REL_INDEX_RE.search(statement):
        m = _REL_INDEX_RE.search(statement)
        assert m
        return f"CREATE INDEX ON :{m.group(3)}({m.group(4)})"

    if _INDEX_RE.search(statement):
        m = _INDEX_RE.search(statement)
        assert m
        cols = ",".join(c.strip().split(".")[-1] for c in m.group(4).split(","))
        return f"CREATE INDEX ON :{m.group(3)}({cols})"

    # FULLTEXT and data migrations: left as-is (Memgraph compat handled by the nightly DDL test).
    return statement
