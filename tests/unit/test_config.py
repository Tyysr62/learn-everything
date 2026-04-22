from pathlib import Path

from learn_everything.config import load_settings


def test_load_settings_reads_defaults_and_overrides(tmp_path: Path) -> None:
    config_file = tmp_path / "learn_everything.toml"
    config_file.write_text(
        """
provider = "openai"
model = "gpt-5"
language = "zh-CN"
exclude = [".git", "node_modules"]
        """.strip(),
        encoding="utf-8",
    )

    settings = load_settings(config_file=config_file, output_dir=tmp_path / "docs")

    assert settings.provider == "openai"
    assert settings.model == "gpt-5"
    assert settings.language == "zh-CN"
    assert settings.exclude == [".git", "node_modules"]
    assert settings.output_dir == tmp_path / "docs"


def test_load_settings_preserves_falsy_overrides(tmp_path: Path) -> None:
    config_file = tmp_path / "learn_everything.toml"
    config_file.write_text(
        """
include = ["app"]
exclude = [".git", "node_modules"]
max_files = 25
resume = true
verbose = true
        """.strip(),
        encoding="utf-8",
    )

    settings = load_settings(
        config_file=config_file,
        include=[],
        exclude=[],
        max_files=0,
        resume=False,
        verbose=False,
    )

    assert settings.include == []
    assert settings.exclude == []
    assert settings.max_files == 0
    assert settings.resume is False
    assert settings.verbose is False
