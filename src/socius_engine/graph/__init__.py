"""Graph data layer — the only component that speaks Cypher.

Read/write sessions run under separate users (``socius_ro`` / ``socius_rw``). The turn mutation
path is :mod:`socius_engine.graph.writer`; retrieval is :mod:`socius_engine.graph.repository` and
:mod:`socius_engine.graph.retriever`.
"""

from __future__ import annotations

from .budget import TYPE_W, Budget, bfs_hops, score, select
from .connection import Neo4jConnection, create_async_driver
from .dialect import Dialect, detect_dialect
from .migrations import (
    MIGRATIONS_DIR,
    ImmutableMigrationError,
    MigrationError,
    MigrationRunner,
)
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
    "SeedResult",
    "Writer",
    "bfs_hops",
    "check_query",
    "create_async_driver",
    "detect_dialect",
    "ego_subgraph_params",
    "estimate_tokens",
    "load_fixture",
    "read_query",
    "score",
    "select",
    "write_query",
]
