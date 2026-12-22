"""Graph data layer — the only component that speaks Cypher.

The product wiring splits database users: retrieval (:mod:`socius_engine.graph.repository` and
:mod:`socius_engine.graph.retriever`) runs on the read-only ``socius_ro`` connection and the turn
mutation path (:mod:`socius_engine.graph.writer`) on the ``socius_rw`` connection, both built by
:func:`open_role_connections`. Admin credentials are reserved for migrations, seeding,
provisioning and ``run_admin_query``.
"""

from __future__ import annotations

from .budget import TYPE_W, Budget, bfs_hops, score, select
from .connection import (
    Neo4jConnection,
    RoleConnections,
    create_async_driver,
    open_role_connections,
)
from .dialect import Dialect, detect_dialect
from .migrations import (
    MIGRATIONS_DIR,
    ImmutableMigrationError,
    MigrationError,
    MigrationRunner,
)
from .provisioning import provision_role_users
from .queries import (
    CHECK_QUERIES,
    EGO_DEPTHS,
    READ_QUERIES,
    WRITE_QUERIES,
    check_query,
    ego_subgraph_params,
    read_query,
    write_query,
)
from .repository import GraphRepository
from .resources import demo_fixture_path, migrations_dir
from .retriever import GraphRAGRetriever
from .seed import SeedResult, load_fixture
from .serializer import GraphSerializer, estimate_tokens
from .snapshot import GraphContext, GraphEdge, GraphNode, LockToken
from .writer import Writer

__all__ = [
    "CHECK_QUERIES",
    "EGO_DEPTHS",
    "MIGRATIONS_DIR",
    "READ_QUERIES",
    "TYPE_W",
    "WRITE_QUERIES",
    "Budget",
    "Dialect",
    "GraphContext",
    "GraphEdge",
    "GraphNode",
    "GraphRAGRetriever",
    "GraphRepository",
    "GraphSerializer",
    "ImmutableMigrationError",
    "LockToken",
    "MigrationError",
    "MigrationRunner",
    "Neo4jConnection",
    "RoleConnections",
    "SeedResult",
    "Writer",
    "bfs_hops",
    "check_query",
    "create_async_driver",
    "demo_fixture_path",
    "detect_dialect",
    "ego_subgraph_params",
    "estimate_tokens",
    "load_fixture",
    "migrations_dir",
    "open_role_connections",
    "provision_role_users",
    "read_query",
    "score",
    "select",
    "write_query",
]
