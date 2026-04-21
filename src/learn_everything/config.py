from pathlib import Path
from typing import Any

import tomllib
from pydantic import BaseModel, Field


class Settings(BaseModel):
    provider: str = "openai"
    model: str = "gpt-5"
    language: str = "zh-CN"
    output_dir: Path = Path("output")
    include: list[str] = Field(default_factory=list)
    exclude: list[str] = Field(default_factory=lambda: [".git", ".venv", "__pycache__"])
    max_files: int = 1200
    resume: bool = False
    verbose: bool = False


def _read_toml(config_file: Path | None) -> dict[str, Any]:
    if config_file is None or not config_file.exists():
        return {}
    with config_file.open("rb") as handle:
        return tomllib.load(handle)


def load_settings(
    config_file: Path | None = None,
    output_dir: Path | None = None,
    provider: str | None = None,
    model: str | None = None,
    language: str | None = None,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    max_files: int | None = None,
    resume: bool = False,
    verbose: bool = False,
) -> Settings:
    data = _read_toml(config_file)
    merged = {
        "provider": provider or data.get("provider", "openai"),
        "model": model or data.get("model", "gpt-5"),
        "language": language or data.get("language", "zh-CN"),
        "output_dir": output_dir or Path(data.get("output_dir", "output")),
        "include": include or data.get("include", []),
        "exclude": exclude or data.get("exclude", [".git", ".venv", "__pycache__"]),
        "max_files": max_files or data.get("max_files", 1200),
        "resume": resume or data.get("resume", False),
        "verbose": verbose or data.get("verbose", False),
    }
    if hasattr(Settings, "model_validate"):
        return Settings.model_validate(merged)
    return Settings(**merged)
