import json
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
        manifest_path = settings.output_dir / ".learn-everything" / "manifest.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            json.dumps(
                {
                    "status": "ok",
                    "documents": [],
                    "analysis_path": ".learn-everything/analysis.json",
                    "prompt_logs": [],
                    "resume_used": False,
                    "failures": [],
                }
            ),
            encoding="utf-8",
        )
        return manifest_path

    monkeypatch.setattr("learn_everything.cli.load_settings", fake_load_settings)
    monkeypatch.setattr("learn_everything.cli.run_generation", fake_run_generation)

    runner = CliRunner()
    result = runner.invoke(app, ["generate", "./repo"])

    assert result.exit_code == 0
    assert calls["source_value"] == "./repo"
    assert "Generated docs:" in result.stdout


def test_generate_command_exits_non_zero_for_partial_manifest(monkeypatch) -> None:
    def fake_load_settings(**kwargs):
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
        manifest_path = settings.output_dir / ".learn-everything" / "manifest.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            json.dumps(
                {
                    "status": "partial",
                    "documents": [],
                    "analysis_path": ".learn-everything/analysis.json",
                    "prompt_logs": [],
                    "resume_used": False,
                    "failures": [{"stage": "document_generation", "error": "boom"}],
                }
            ),
            encoding="utf-8",
        )
        return manifest_path

    monkeypatch.setattr("learn_everything.cli.load_settings", fake_load_settings)
    monkeypatch.setattr("learn_everything.cli.run_generation", fake_run_generation)

    runner = CliRunner()
    with runner.isolated_filesystem():
        result = runner.invoke(app, ["generate", "./repo"])

    assert result.exit_code == 1
    assert "Generation incomplete:" in result.stdout
    assert "Generated docs:" not in result.stdout
