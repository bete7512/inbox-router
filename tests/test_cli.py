from importlib.metadata import version

from typer.testing import CliRunner

from inbox_router_gate.cli import app

runner = CliRunner()


def test_help_lists_commands():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "version" in result.output


def test_version_prints_installed_version():
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.output.strip() == f"inbox-router {version('inbox-router')}"
