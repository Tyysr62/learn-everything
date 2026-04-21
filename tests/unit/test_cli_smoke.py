from typer.testing import CliRunner

from learn_everything.cli import app


def test_generate_command_shows_missing_source_error() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["generate"])
    assert result.exit_code != 0
    assert "Missing argument 'SOURCE'" in result.stdout
