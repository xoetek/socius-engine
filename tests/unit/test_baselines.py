"""M8-T2: both baselines respect the same token budget as GraphRAG."""

from __future__ import annotations

from socius_engine.adapters import (
    FullContextBaseline,
    VectorBaseline,
    graphrag_tokens,
    hashing_embed,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode


def _ctx(n_facts: int = 60) -> GraphContext:
    nodes = [
        GraphNode(key="kael", label="Agent", props={"name": "Kael", "role": "szynkarz"}),
        GraphNode(key="barris", label="Agent", props={"name": "Barris", "role": "najemnik"}),
        GraphNode(key="karczma", label="Location", props={"name": "Karczma", "kind": "tavern"}),
    ]
    for i in range(n_facts):
        nodes.append(
            GraphNode(
                key=f"f_{i:03d}",
                label="Fact",
                props={
                    "subject_key": "barris",
                    "predicate": "MA_DŁUG" if i % 3 == 0 else "LUBI",
                    "object_key": "kael",
                    "statement": f"Barris winien Kaelowi {i} grzywien"
                    if i % 3 == 0
                    else "Barris lubi Kaela",
                    "confidence": 0.9,
                },
            )
        )
    edges = [GraphEdge(type="KNOWN", source="kael", target="barris")]
    return GraphContext(
        root_key="kael", tick=10, depth=2, graph_version=1, nodes=tuple(nodes), edges=tuple(edges)
    )


def test_full_baseline_respects_budget():
    built = FullContextBaseline().build(_ctx(), budget=1200)
    assert built.tokens <= 1200
    assert built.truncated is True
    assert built.strategy == "full"


def test_vector_baseline_respects_budget_and_topk():
    built = VectorBaseline(top_k=5).build(_ctx(), query="dług grzywny", budget=1200)
    assert built.tokens <= 1200
    assert built.items <= 5 + 1  # header excluded; tasks absent in this fixture
    assert built.strategy == "vector"


def test_vector_prefers_similar_items():
    built = VectorBaseline(top_k=3).build(_ctx(), query="Barris winien grzywien dług", budget=1200)
    assert "MA_DŁUG" in built.text  # debt facts outrank unrelated ones


def test_graphrag_baseline_under_same_budget():
    built = graphrag_tokens(_ctx(), agent_key="kael", budget=1200)
    assert built.tokens <= 1200


def test_hashing_embed_is_deterministic_and_normalised():
    a, b = hashing_embed("dług grzywny"), hashing_embed("dług grzywny")
    assert a == b
    assert abs(sum(x * x for x in a) - 1.0) < 1e-6


def test_baselines_are_never_imported_by_the_product_path():
    """Baselines must stay benchmark-only (ch. 4.7 claim)."""
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[2] / "src" / "socius_engine"
    import_re = re.compile(
        r"^\s*(?:from\s+socius_engine\.adapters\b|import\s+socius_engine\.adapters\b|"
        r"from\s+\.\.adapters\b|from\s+\.adapters\b)",
        re.MULTILINE,
    )
    offenders = []
    for path in root.rglob("*.py"):
        if "adapters" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        if import_re.search(text):
            offenders.append(str(path.relative_to(root)))
    assert offenders == [], offenders
