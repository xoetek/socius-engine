"""Numbered-Cypher migration runner.

Files in ``migrations/`` are applied lexically. DDL auto-commits, so each file is a statement
sequence, not one transaction; ``_Migration`` is recorded only after every statement succeeds
(A §1.8). Checksums are SHA-256; an already-applied file whose checksum changes is a hard error
(``tests/unit/test_d37_graph_units.py::test_immutable_migration_error_on_changed_checksum``).
"""

from __future__ import annotations

import hashlib
import time

from neo4j import AsyncDriver

from .dialect import Dialect, detect_dialect, translate_statement
from .resources import migrations_dir

__all__ = ["MIGRATIONS_DIR", "ImmutableMigrationError", "MigrationError", "MigrationRunner"]

MIGRATIONS_DIR = migrations_dir()


class MigrationError(RuntimeError):
    pass


class ImmutableMigrationError(MigrationError):
    pass


def _split_statements(text: str) -> list[str]:
    """Split a Cypher file into executable statements on ``;``, dropping comments/blank lines."""
    statements: list[str] = []
    buffer: list[str] = []
    for raw in text.splitlines():
        line = raw.split("//", 1)[0].rstrip()
        if not line.strip():
            continue
        buffer.append(line)
        if line.rstrip().endswith(";"):
            statements.append(" ".join(buffer).strip())
            buffer = []
    if buffer:
        raise MigrationError("migration file ends with an unterminated statement")
    return statements


class MigrationRunner:
    def __init__(
        self, driver: AsyncDriver, *, database: str = "neo4j", dialect: Dialect | None = None
    ) -> None:
        self._driver = driver
        self.database = database
        self.dialect = dialect or Dialect.NEO4J

    @classmethod
    def for_uri(cls, driver: AsyncDriver, uri: str, *, database: str = "neo4j") -> MigrationRunner:
        return cls(driver, database=database, dialect=detect_dialect(uri))

    async def _applied(self) -> dict[str, str]:
        query = "MATCH (m:_Migration) RETURN m.id AS id, m.checksum AS checksum"
        async with self._driver.session(database=self.database) as session:
            result = await session.run(query)
            return {record["id"]: record["checksum"] async for record in result}

    async def apply(self) -> list[dict[str, object]]:
        """Apply pending migrations in lexical order; return their metadata records."""
        if not MIGRATIONS_DIR.is_dir():
            raise MigrationError(f"migrations dir not found: {MIGRATIONS_DIR}")

        applied = await self._applied()
        records: list[dict[str, object]] = []

        for path in sorted(MIGRATIONS_DIR.glob("*.cypher")):
            migration_id = path.stem
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()

            if migration_id in applied:
                if applied[migration_id] != checksum:
                    raise ImmutableMigrationError(
                        f"checksum changed for applied migration {migration_id}"
                    )
                continue

            statements = _split_statements(path.read_text(encoding="utf-8"))
            started = time.time_ns() // 1_000_000
            async with self._driver.session(database=self.database) as session:
                for statement in statements:
                    await session.run(translate_statement(statement, self.dialect))
                duration_ms = time.time_ns() // 1_000_000 - started
                await session.run(
                    "MERGE (m:_Migration {id: $id}) "
                    "SET m.checksum = $checksum, m.applied_at = $applied_at, "
                    "m.duration_ms = $duration_ms, m.statement_count = $n",
                    id=migration_id,
                    checksum=checksum,
                    applied_at=started,
                    duration_ms=duration_ms,
                    n=len(statements),
                )

            records.append(
                {
                    "id": migration_id,
                    "checksum": checksum,
                    "statements": len(statements),
                    "duration_ms": duration_ms,
                }
            )

        return records
