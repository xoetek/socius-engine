"""``socius gen-world`` — procedural world generator (M6-T3)."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from ...simulation.worldgen import generate_fixture

__all__ = ["gen_world"]

console = Console()


def gen_world(
    agents: int = typer.Option(1000, help="Number of agents."),
    seed: int = typer.Option(42, help="Generation seed."),
    cognitive_ratio: float = typer.Option(0.05, help="Fraction of agents granted a task."),
    out: str = typer.Option("scenarios/generated/village-42.json", help="Output JSON path."),
    locations: int | None = typer.Option(None, help="Number of locations (default agents/10)."),
) -> None:
    """Generate a deterministic procedural village fixture."""
    fixture = generate_fixture(
        agents, seed=seed, cognitive_ratio=cognitive_ratio, locations=locations
    )
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(fixture.model_dump(mode="json", by_alias=True), ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    console.print(
        f"[green]generated[/] {len(fixture.agents)} agents, {len(fixture.locations)} locations, "
        f"{len(fixture.edges)} edges, {len(fixture.tasks)} tasks → {path}"
    )
