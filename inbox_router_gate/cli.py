"""The `tg` command."""

from importlib.metadata import version as package_version

import typer

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def main() -> None:
    """Personal inbox assistant that asks before doing anything risky."""


@app.command()
def version() -> None:
    """Show the installed version."""
    typer.echo(f"inbox-router {package_version('inbox-router')}")
