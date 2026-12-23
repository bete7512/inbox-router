"""The `tg` command."""

from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated

import typer

from inbox_router_gate import rulebook
from inbox_router_gate.loader import load_items

app = typer.Typer(no_args_is_help=True, add_completion=False)
rules_app = typer.Typer(no_args_is_help=True, help="Look at the rulebooks.")
app.add_typer(rules_app, name="rules")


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


@rules_app.command()
def show(
    version: Annotated[str, typer.Argument(help="Rulebook version, such as v1.")],
) -> None:
    """Show every rule in one rulebook version."""
    try:
        book = rulebook.load(version)
    except rulebook.RulebookError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1) from None

    typer.echo(f"Rulebook {book.version}")
    typer.echo(f"AI answers below confidence {book.confidence_threshold} are not trusted.")
    typer.echo(f"Always needs approval: {', '.join(book.always_require_approval)}")
    typer.echo("\nRules")
    for rule in book.rules:
        typer.echo(f"  {rule.id:<4} {rule.kind:<6} {rule.description}")
        for name, value in getattr(rule, "params", None) or ():
            shown = ", ".join(value) if isinstance(value, tuple) else value
            typer.echo(f"         {name}: {shown}")
    typer.echo("\nWhat the AI may suggest")
    for category, actions in book.allowed_actions.items():
        typer.echo(f"  {category}: {', '.join(actions)}")
    typer.echo("\nGoes to the strong AI when")
    typer.echo(f"  {', '.join(book.router.escalate_if)}")
    typer.echo(f"  long_body_chars: {book.router.long_body_chars}")
