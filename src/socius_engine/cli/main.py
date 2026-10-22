"""``socius`` entry point.

M0 exposes ``db`` and ``init-world``; the remaining commands (``run``, ``replay``,
``conflict-test``, ``bench``, ``gen-world``, ``view``) are wired in as milestones land.
"""

from __future__ import annotations

import typer

from .. import __version__
from .commands.bench import bench
from .commands.conflict_test import conflict_test
from .commands.consistency import consistency_check
from .commands.db import app as db_app
from .commands.gen_world import gen_world
from .commands.init_world import init_world
from .commands.replay import replay
from .commands.run import run
from .commands.view import view

__all__ = ["app"]

app = typer.Typer(
    name="socius",
    help="Headless deterministic multi-agent orchestration over a graph SSoT.",
    no_args_is_help=True,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"socius-engine {__version__}")
        raise typer.Exit()


@app.callback()
def _main(
    version: bool = typer.Option(False, "--version", callback=_version_callback, is_eager=True),
) -> None:
    """socius-engine CLI."""


app.add_typer(db_app, name="db")
app.command(name="init-world")(init_world)
app.command(name="run")(run)
app.command(name="conflict-test")(conflict_test)
app.command(name="gen-world")(gen_world)
app.command(name="replay")(replay)
app.command(name="view")(view)
app.command(name="consistency-check")(consistency_check)
app.command(name="bench")(bench)
