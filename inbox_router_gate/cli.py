"""The `tg` command."""

from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated

import typer

from inbox_router_gate.loader import load_items

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def main() -> None:
    """Personal inbox assistant that asks before doing anything risky."""


@app.command()
def version() -> None:
    """Show the installed version."""
    typer.echo(f"inbox-router {package_version('inbox-router')}")


@app.command()
def ingest(
    file: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Check the file without saving anything.")
    ] = False,
) -> None:
    """Load inbox items from a JSONL file."""
    if not dry_run:
        typer.echo("Saving items is not available yet. Use --dry-run to check the file.", err=True)
        raise typer.Exit(code=1)

    result = load_items(file)
    typer.echo(f"{len(result.items)} items parsed, {len(result.errors)} errors")
    for error in result.errors:
        typer.echo(f"  line {error.line}: {error.reason}")
