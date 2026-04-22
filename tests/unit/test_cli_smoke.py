from pathlib import Path

from typer.testing import CliRunner

from learn_everything.cli import app
from learn_everything.config import Settings


def test_generate_command_shows_missing_source_error() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["generate"])
    assert result.exit_code != 0
    assert "Missing argument 'SOURCE'" in result.stdout


def test_generate_command_accepts_positional_source(monkeypatch) -> None:
    calls: dict[str, object] = {}

    def fake_load_settings(**kwargs):
        calls["settings_kwargs"] = kwargs
        return Settings(
            provider="fake",
            model="fake-model",
            language="en",
            output_dir=Path("out"),
            max_files=25,
            resume=False,
            verbose=False,
        )

    def fake_run_generation(source_value: str, settings: Settings) -> Path:
        calls["source_value"] = source_value
        calls["settings"] = settings
        return settings.output_dir / ".learn-everything" / "manifest.json"

    monkeypatch.setattr("learn_everything.cli.load_settings", fake_load_settings)
    monkeypatch.setattr("learn_everything.cli.run_generation", fake_run_generation)

    runner = CliRunner()
    result = runner.invoke(app, ["generate", "./repo"])

    assert result.exit_code == 0
    assert calls["source_value"] == "./repo"
    assert "Generated docs:" in result.stdout
