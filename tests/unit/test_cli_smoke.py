from typer.testing import CliRunner

from learn_everything.cli import app


def test_generate_command_shows_missing_source_error() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["generate"])
    assert result.exit_code != 0
    assert "Missing argument 'SOURCE'" in result.stdout


def test_generate_command_accepts_positional_source() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["generate", "./repo"])
    assert result.exit_code == 0
    assert "generate:repo" in result.stdout
