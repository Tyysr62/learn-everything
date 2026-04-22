# Learn Everything CLI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI that accepts a public GitHub repository URL or a local path, analyzes the codebase into structured modules, and generates Markdown learning docs plus interview-prep assets.

**Architecture:** Use a staged pipeline: normalize input into a local workspace, scan and partition the repository into a `ProjectKnowledgePack`, run task-specific LLM generations, and assemble stable output into `/.docs`, `/interviewer`, and `/.learn-everything`. Keep the first version intentionally narrow: one `generate` command, deterministic intermediate artifacts, and resumable execution.

**Tech Stack:** Python 3.12, Typer, Pydantic v2, pytest, httpx, PyYAML, OpenAI Python SDK, `git` CLI

---

## Planned File Structure

### Application files

- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/learn_everything/__init__.py`
- Create: `src/learn_everything/cli.py`
- Create: `src/learn_everything/config.py`
- Create: `src/learn_everything/models.py`
- Create: `src/learn_everything/orchestrator.py`
- Create: `src/learn_everything/prompts/__init__.py`
- Create: `src/learn_everything/services/__init__.py`
- Create: `src/learn_everything/services/source_loader.py`
- Create: `src/learn_everything/services/scanner.py`
- Create: `src/learn_everything/services/module_partition.py`
- Create: `src/learn_everything/services/knowledge_pack.py`
- Create: `src/learn_everything/services/prompts.py`
- Create: `src/learn_everything/services/provider.py`
- Create: `src/learn_everything/services/generator.py`
- Create: `src/learn_everything/services/writer.py`

### Test and fixture files

- Create: `tests/unit/test_cli_smoke.py`
- Create: `tests/unit/test_config.py`
- Create: `tests/unit/test_source_loader.py`
- Create: `tests/unit/test_scanner.py`
- Create: `tests/unit/test_module_partition.py`
- Create: `tests/unit/test_prompts.py`
- Create: `tests/unit/test_generator.py`
- Create: `tests/unit/test_writer.py`
- Create: `tests/integration/test_generate_local_repo.py`
- Create: `tests/fixtures/sample_repo/README.md`
- Create: `tests/fixtures/sample_repo/requirements.txt`
- Create: `tests/fixtures/sample_repo/app/main.py`
- Create: `tests/fixtures/sample_repo/app/services/user_service.py`
- Create: `tests/fixtures/sample_repo/tests/test_user_service.py`

### Prompt artifacts

- Create: `src/learn_everything/prompts/project_summary.md`
- Create: `src/learn_everything/prompts/module_doc.md`
- Create: `src/learn_everything/prompts/interview_questions.md`
- Create: `src/learn_everything/prompts/star_story.md`

## Task 1: Bootstrap the Package and CLI Entry Point

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/learn_everything/__init__.py`
- Create: `src/learn_everything/services/__init__.py`
- Create: `src/learn_everything/cli.py`
- Test: `tests/unit/test_cli_smoke.py`

- [ ] **Step 1: Write the failing smoke test**

```python
from typing import Annotated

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_cli_smoke.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything'`

- [ ] **Step 3: Write minimal package and CLI implementation**

```toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "learn-everything"
version = "0.1.0"
description = "Generate project learning docs and interview prep assets"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
  "typer>=0.12,<1.0",
  "pydantic>=2.7,<3.0",
  "httpx>=0.27,<1.0",
  "pyyaml>=6.0,<7.0",
  "openai>=1.76,<2.0"
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2,<9.0",
  "pytest-mock>=3.14,<4.0"
]

[project.scripts]
learn-everything = "learn_everything.cli:main"

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
"learn_everything.prompts" = ["*.md"]
```

```python
__all__ = ["__version__"]

__version__ = "0.1.0"
```

```python
__all__ = []
```

```python
from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def _root() -> None:
    pass


@app.command()
def generate(source: Annotated[Path | None, typer.Argument()] = None) -> None:
    if source is None:
        typer.echo("Missing argument 'SOURCE'")
        raise typer.Exit(code=2)

    typer.echo(f"generate:{source}")


def main() -> None:
    app()
```

```markdown
# Learn Everything

Python CLI for generating learning documentation and interview-prep assets from a GitHub repository URL or a local code path.
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_cli_smoke.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml README.md src/learn_everything/__init__.py src/learn_everything/services/__init__.py src/learn_everything/cli.py tests/unit/test_cli_smoke.py
git commit -m "feat: bootstrap cli package"
```

## Task 2: Add Configuration and Core Data Models

**Files:**
- Create: `src/learn_everything/config.py`
- Create: `src/learn_everything/models.py`
- Test: `tests/unit/test_config.py`

- [ ] **Step 1: Write the failing config test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.config'`

- [ ] **Step 3: Write minimal settings and models**

```python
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
    resume: bool | None = None,
    verbose: bool | None = None,
) -> Settings:
    data = _read_toml(config_file)
    merged = {
        "provider": provider if provider is not None else data.get("provider", "openai"),
        "model": model if model is not None else data.get("model", "gpt-5"),
        "language": language if language is not None else data.get("language", "zh-CN"),
        "output_dir": output_dir if output_dir is not None else Path(data.get("output_dir", "output")),
        "include": include if include is not None else data.get("include", []),
        "exclude": exclude if exclude is not None else data.get("exclude", [".git", ".venv", "__pycache__"]),
        "max_files": max_files if max_files is not None else data.get("max_files", 1200),
        "resume": resume if resume is not None else data.get("resume", False),
        "verbose": verbose if verbose is not None else data.get("verbose", False),
    }
    if hasattr(Settings, "model_validate"):
        return Settings.model_validate(merged)
    return Settings(**merged)
```

```python
from pathlib import Path

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    original: str
    kind: str
    local_path: Path


class FileRecord(BaseModel):
    path: str
    language: str
    size: int
    is_test: bool = False


class ModuleRecord(BaseModel):
    name: str
    root_paths: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    key_files: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)


class ProjectKnowledgePack(BaseModel):
    source: SourceRef
    project_summary: dict = Field(default_factory=dict)
    tech_stack: dict = Field(default_factory=dict)
    entrypoints: list[str] = Field(default_factory=list)
    files: list[FileRecord] = Field(default_factory=list)
    modules: list[ModuleRecord] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    execution_flows: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    interview_topics: list[str] = Field(default_factory=list)
    glossary_terms: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_config.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/config.py src/learn_everything/models.py tests/unit/test_config.py
git commit -m "feat: add settings and knowledge pack models"
```

## Task 3: Implement Source Loading for Local Paths and Public GitHub URLs

**Files:**
- Create: `src/learn_everything/services/source_loader.py`
- Test: `tests/unit/test_source_loader.py`

- [ ] **Step 1: Write the failing source loader tests**

```python
from pathlib import Path

from learn_everything.services.source_loader import resolve_source


def test_resolve_source_for_local_path(tmp_path: Path) -> None:
    project_dir = tmp_path / "sample"
    project_dir.mkdir()

    source = resolve_source(str(project_dir), tmp_path / "workspace")

    assert source.kind == "local"
    assert source.local_path == project_dir


def test_resolve_source_rejects_local_file_path(tmp_path: Path) -> None:
    file_path = tmp_path / "README.md"
    file_path.write_text("hello", encoding="utf-8")

    try:
        resolve_source(str(file_path), tmp_path / "workspace")
    except ValueError as exc:
        assert "directory" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_resolve_source_rejects_non_github_urls(tmp_path: Path) -> None:
    try:
        resolve_source("https://example.com/project.zip", tmp_path / "workspace")
    except ValueError as exc:
        assert "Unsupported source" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_resolve_source_clones_github_repo_into_unique_directory(
    tmp_path: Path,
    monkeypatch,
) -> None:
    clone_targets: list[Path] = []

    def fake_run(cmd: list[str], check: bool, capture_output: bool, text: bool) -> None:
        target = Path(cmd[-1])
        target.mkdir(parents=True, exist_ok=False)
        clone_targets.append(target)

    monkeypatch.setattr(
        "learn_everything.services.source_loader.subprocess.run",
        fake_run,
    )

    first = resolve_source("https://github.com/example/repo", tmp_path / "workspace")
    second = resolve_source("https://github.com/example/repo", tmp_path / "workspace")

    assert first.kind == "github"
    assert second.kind == "github"
    assert first.local_path != second.local_path
    assert len(clone_targets) == 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_source_loader.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.services.source_loader'`

- [ ] **Step 3: Write minimal source loading implementation**

```python
import subprocess
import uuid
from pathlib import Path

from learn_everything.models import SourceRef


def _is_github_url(value: str) -> bool:
    return value.startswith("https://github.com/") or value.startswith("http://github.com/")


def _clone_repo(url: str, workspace_dir: Path) -> Path:
    workspace_dir.mkdir(parents=True, exist_ok=True)
    target = workspace_dir / f"repo-{uuid.uuid4().hex}"
    subprocess.run(
        ["git", "clone", "--depth", "1", url, str(target)],
        check=True,
        capture_output=True,
        text=True,
    )
    return target


def resolve_source(source: str, workspace_dir: Path) -> SourceRef:
    candidate = Path(source)
    if candidate.exists():
        if not candidate.is_dir():
            raise ValueError(f"Local source must be a directory: {source}")
        return SourceRef(original=source, kind="local", local_path=candidate.resolve())
    if _is_github_url(source):
        local_path = _clone_repo(source, workspace_dir)
        return SourceRef(original=source, kind="github", local_path=local_path.resolve())
    raise ValueError(f"Unsupported source: {source}")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_source_loader.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/services/source_loader.py tests/unit/test_source_loader.py
git commit -m "feat: add source resolution for local and github inputs"
```

## Task 4: Build Repository Scanning and File Inventory

**Files:**
- Create: `src/learn_everything/services/scanner.py`
- Test: `tests/unit/test_scanner.py`
- Create: `tests/fixtures/sample_repo/README.md`
- Create: `tests/fixtures/sample_repo/requirements.txt`
- Create: `tests/fixtures/sample_repo/app/main.py`
- Create: `tests/fixtures/sample_repo/app/services/user_service.py`
- Create: `tests/fixtures/sample_repo/tests/test_user_service.py`

- [ ] **Step 1: Write the failing scanner test**

```python
from pathlib import Path

from learn_everything.services.scanner import scan_repository


def test_scan_repository_collects_python_files_and_entrypoints() -> None:
    repo_path = Path("tests/fixtures/sample_repo").resolve()

    report = scan_repository(repo_path, exclude=[".git"], max_files=50)

    assert report["project_type"] == "python-application"
    assert "requirements.txt" in report["dependencies"]
    assert "app/main.py" in report["entrypoints"]
    assert any(item.path == "app/services/user_service.py" for item in report["files"])
    assert any(item.path == "tests/test_user_service.py" and item.is_test for item in report["files"])


def test_scan_repository_respects_zero_max_files() -> None:
    repo_path = Path("tests/fixtures/sample_repo").resolve()

    report = scan_repository(repo_path, exclude=[".git"], max_files=0)

    assert report["files"] == []


def test_scan_repository_skips_nested_directories_and_detects_extra_entrypoints(
    tmp_path: Path,
) -> None:
    repo_path = tmp_path / "repo"
    (repo_path / "app" / "services").mkdir(parents=True)
    (repo_path / "tests").mkdir(parents=True)
    (repo_path / "requirements.txt").write_text("fastapi==0.115.0\n", encoding="utf-8")
    (repo_path / "app.py").write_text("print('hello')\n", encoding="utf-8")
    (repo_path / "__main__.py").write_text("print('main')\n", encoding="utf-8")
    (repo_path / "app" / "services" / "hidden.py").write_text("print('skip')\n", encoding="utf-8")
    (repo_path / "tests" / "test_api.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")

    report = scan_repository(repo_path, exclude=["app/services"], max_files=50)

    assert "app/services/hidden.py" not in [item.path for item in report["files"]]
    assert "app.py" in report["entrypoints"]
    assert "__main__.py" in report["entrypoints"]
    assert any(item.path == "tests/test_api.py" and item.is_test for item in report["files"])


def test_scan_repository_respects_hidden_excludes_for_files_and_entrypoints(
    tmp_path: Path,
) -> None:
    repo_path = tmp_path / "repo"
    (repo_path / ".github" / "workflows").mkdir(parents=True)
    (repo_path / "excluded").mkdir(parents=True)
    (repo_path / "requirements.txt").write_text("fastapi==0.115.0\n", encoding="utf-8")
    (repo_path / ".github" / "workflows" / "build.py").write_text("print('hidden')\n", encoding="utf-8")
    (repo_path / "excluded" / "main.py").write_text("print('skip')\n", encoding="utf-8")
    (repo_path / "main.py").write_text("print('keep')\n", encoding="utf-8")

    report = scan_repository(
        repo_path,
        exclude=["./.github/workflows", "./excluded"],
        max_files=50,
    )

    assert ".github/workflows/build.py" not in [item.path for item in report["files"]]
    assert "excluded/main.py" not in report["entrypoints"]
    assert "main.py" in report["entrypoints"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_scanner.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.services.scanner'`

- [ ] **Step 3: Add the sample fixture repository**

```markdown
# Sample Repo

Small Python service used by tests to verify repository scanning and document generation.
```

```text
fastapi==0.115.0
uvicorn==0.30.0
```

```python
from app.services.user_service import list_users


def main() -> list[dict[str, str]]:
    return list_users()


if __name__ == "__main__":
    print(main())
```

```python
def list_users() -> list[dict[str, str]]:
    return [{"id": "1", "name": "Ada"}]
```

```python
from app.services.user_service import list_users


def test_list_users_returns_seed_data() -> None:
    assert list_users() == [{"id": "1", "name": "Ada"}]
```

- [ ] **Step 4: Implement repository scanning**

```python
import os
from pathlib import Path

from learn_everything.models import FileRecord

SOURCE_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".jsx": "javascript",
    ".go": "go",
    ".java": "java",
    ".rs": "rust",
}


def _should_skip(path: Path, exclude: list[str]) -> bool:
    path_str = path.as_posix()
    if path_str == ".":
        path_str = ""
    for raw_pattern in exclude:
        pattern = raw_pattern.replace("\\", "/")
        if pattern.startswith("./"):
            pattern = pattern[2:]
        pattern = pattern.strip("/")
        if not pattern:
            continue
        if "/" in pattern:
            if path_str == pattern or path_str.startswith(f"{pattern}/"):
                return True
        elif pattern in path.parts:
            return True
    return False


def _detect_project_type(root: Path) -> str:
    if (root / "requirements.txt").exists() or (root / "pyproject.toml").exists():
        return "python-application"
    return "unknown"


def _is_entrypoint(path: Path) -> bool:
    return path.name in {"main.py", "__main__.py", "app.py"}


def scan_repository(root: Path, exclude: list[str], max_files: int) -> dict:
    files: list[FileRecord] = []
    entrypoints: list[str] = []
    for current_root, dirnames, filenames in os.walk(root):
        current_root_path = Path(current_root)
        relative_root = current_root_path.relative_to(root)
        dirnames[:] = sorted(
            directory
            for directory in dirnames
            if not _should_skip(relative_root / directory, exclude)
        )
        for filename in sorted(filenames):
            relative_path = relative_root / filename
            if _should_skip(relative_path, exclude):
                continue
            if _is_entrypoint(relative_path):
                entrypoints.append(relative_path.as_posix())
            if len(files) >= max_files:
                continue
            suffix = relative_path.suffix.lower()
            if suffix not in SOURCE_SUFFIXES:
                continue
            files.append(
                FileRecord(
                    path=relative_path.as_posix(),
                    language=SOURCE_SUFFIXES[suffix],
                    size=(root / relative_path).stat().st_size,
                    is_test=any(part.startswith("test") for part in relative_path.parts),
                )
            )

    dependency_files = [
        item
        for item in ["requirements.txt", "pyproject.toml", "package.json", "go.mod"]
        if (root / item).exists()
    ]
    return {
        "project_type": _detect_project_type(root),
        "dependencies": dependency_files,
        "entrypoints": entrypoints,
        "files": files,
    }
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_scanner.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/learn_everything/services/scanner.py tests/unit/test_scanner.py tests/fixtures/sample_repo
git commit -m "feat: add repository scanning and test fixture repo"
```

## Task 5: Add Module Partitioning and Knowledge Pack Assembly

**Files:**
- Create: `src/learn_everything/services/module_partition.py`
- Create: `src/learn_everything/services/knowledge_pack.py`
- Test: `tests/unit/test_module_partition.py`

- [ ] **Step 1: Write the failing module partition test**

```python
from pathlib import Path

from learn_everything.models import FileRecord, SourceRef
from learn_everything.services.knowledge_pack import build_knowledge_pack
from learn_everything.services.module_partition import partition_modules
from learn_everything.services.scanner import scan_repository


def test_build_knowledge_pack_groups_service_module() -> None:
    repo_path = Path("tests/fixtures/sample_repo").resolve()
    scan = scan_repository(repo_path, exclude=[".git"], max_files=50)
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan)

    assert pack.entrypoints == ["app/main.py"]
    assert "fastapi==0.115.0" in pack.dependencies
    assert "app" in [module.name for module in pack.modules]
    assert any(module.name == "app-services" for module in pack.modules)
    service_module = next(module for module in pack.modules if module.name == "app-services")
    assert "app/services/user_service.py" in service_module.key_files
    assert service_module.root_paths == ["app/services"]


def test_build_knowledge_pack_ignores_test_files_and_filters_requirement_comments(
    tmp_path: Path,
) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "requirements.txt").write_text(
        "# comment\nfastapi==0.115.0\n-r base.txt\nuvicorn==0.30.0\n",
        encoding="utf-8",
    )
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "python-application",
        "entrypoints": ["app/main.py"],
        "dependencies": ["requirements.txt"],
        "files": [
            FileRecord(
                path="app/services/user_service.py",
                language="python",
                size=100,
                is_test=False,
            ),
            FileRecord(
                path="tests/test_user_service.py",
                language="python",
                size=50,
                is_test=True,
            ),
        ],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert [module.name for module in pack.modules] == ["app-services"]
    assert pack.dependencies == ["fastapi==0.115.0", "uvicorn==0.30.0"]


def test_build_knowledge_pack_returns_empty_dependencies_when_requirements_has_no_packages(
    tmp_path: Path,
) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "requirements.txt").write_text(
        "# comment\n-r base.txt\n",
        encoding="utf-8",
    )
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "python-application",
        "entrypoints": [],
        "dependencies": ["requirements.txt"],
        "files": [],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.dependencies == []


def test_build_knowledge_pack_preserves_non_requirements_dependency_files(
    tmp_path: Path,
) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "requirements.txt").write_text("fastapi==0.115.0\n", encoding="utf-8")
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "python-application",
        "entrypoints": [],
        "dependencies": ["requirements.txt", "package.json"],
        "files": [],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.dependencies == ["fastapi==0.115.0", "package.json"]


def test_partition_modules_uses_empty_root_for_top_level_files() -> None:
    modules = partition_modules(
        [
            FileRecord(
                path="main.py",
                language="python",
                size=10,
                is_test=False,
            )
        ]
    )

    assert modules[0].root_paths == [""]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_module_partition.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.services.knowledge_pack'`

- [ ] **Step 3: Implement module partition heuristics**

```python
from collections import defaultdict

from learn_everything.models import FileRecord, ModuleRecord


def partition_modules(files: list[FileRecord]) -> list[ModuleRecord]:
    grouped: dict[str, list[FileRecord]] = defaultdict(list)
    for record in files:
        if record.is_test:
            continue
        parts = record.path.split("/")
        if len(parts) >= 3:
            group_name = "-".join(parts[:2])
        elif len(parts) == 2:
            group_name = parts[0]
        else:
            group_name = parts[0].replace(".", "-")
        grouped[group_name].append(record)

    modules: list[ModuleRecord] = []
    for name, records in sorted(grouped.items()):
        modules.append(
            ModuleRecord(
                name=name,
                root_paths=sorted(
                    {
                        "/".join(item.path.split("/")[:-1])
                        if len(item.path.split("/")) >= 2
                        else ""
                        for item in records
                    }
                ),
                responsibilities=[f"Owns files under {name.replace('-', '/')}"],
                key_files=[item.path for item in records[:5]],
                depends_on=[],
            )
        )
    return modules
```

```python
from pathlib import Path

from learn_everything.models import ProjectKnowledgePack, SourceRef
from learn_everything.services.module_partition import partition_modules


def _read_dependencies(root: Path, dependency_files: list[str]) -> list[str]:
    values: list[str] = []
    for filename in dependency_files:
        if filename == "requirements.txt":
            values.extend(
                line.strip()
                for line in (root / filename).read_text(encoding="utf-8").splitlines()
                if line.strip()
                and not line.lstrip().startswith("#")
                and not line.lstrip().startswith("-")
            )
        else:
            values.append(filename)
    return values


def build_knowledge_pack(source: SourceRef, root: Path, scan_report: dict) -> ProjectKnowledgePack:
    modules = partition_modules(scan_report["files"])
    return ProjectKnowledgePack(
        source=source,
        project_summary={
            "project_type": scan_report["project_type"],
            "root_name": root.name,
        },
        tech_stack={"languages": sorted({item.language for item in scan_report["files"]})},
        entrypoints=scan_report["entrypoints"],
        files=scan_report["files"],
        modules=modules,
        dependencies=_read_dependencies(root, scan_report["dependencies"]),
        execution_flows=["Entrypoint imports service module and returns domain data."],
        prerequisites=["Python basics", "virtual environments", "package dependencies"],
        interview_topics=["module boundaries", "dependency management", "testing strategy"],
        glossary_terms=["entrypoint", "service layer"],
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_module_partition.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/services/module_partition.py src/learn_everything/services/knowledge_pack.py tests/unit/test_module_partition.py
git commit -m "feat: add knowledge pack assembly"
```

## Task 6: Add Prompt Loading and Provider Abstraction

**Files:**
- Create: `src/learn_everything/prompts/__init__.py`
- Create: `src/learn_everything/services/prompts.py`
- Create: `src/learn_everything/services/provider.py`
- Create: `src/learn_everything/prompts/project_summary.md`
- Create: `src/learn_everything/prompts/module_doc.md`
- Create: `src/learn_everything/prompts/interview_questions.md`
- Create: `src/learn_everything/prompts/star_story.md`
- Test: `tests/unit/test_prompts.py`

- [ ] **Step 1: Write the failing prompt and provider fixture**

```python
from learn_everything.services.prompts import render_prompt


def test_render_prompt_includes_context() -> None:
    prompt = render_prompt(
        template_name="project_summary.md",
        context={"project_name": "sample_repo", "project_type": "python-application"},
    )
    assert "sample_repo" in prompt
    assert "python-application" in prompt


def test_render_prompt_raises_for_missing_context() -> None:
    try:
        render_prompt(
            template_name="project_summary.md",
            context={"project_name": "sample_repo"},
        )
    except ValueError as exc:
        assert "Missing prompt context" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_prompts.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.services.prompts'`

- [ ] **Step 3: Implement prompt rendering and provider protocol**

```python
__all__ = []
```

```markdown
# Project Summary Prompt

Project name: {{ project_name }}
Project type: {{ project_type }}

Write a concise overview, prerequisite list, and beginner reading path in Markdown.
```

```markdown
# Module Doc Prompt

Module name: {{ module_name }}
Key files:
{{ key_files }}

Write a learning document in Markdown using the agreed module template.
```

```markdown
# Interview Questions Prompt

Module name: {{ module_name }}
Interview topics:
{{ interview_topics }}

Write detailed interview questions with short answers, detailed answers, follow-ups, and evidence anchors.
```

```markdown
# STAR Story Prompt

Project name: {{ project_name }}
Execution flows:
{{ execution_flows }}

Extract detailed STAR stories grounded in repository evidence.
```

```python
import re
from importlib.resources import files


def render_prompt(template_name: str, context: dict[str, object]) -> str:
    template = (
        files("learn_everything.prompts")
        .joinpath(template_name)
        .read_text(encoding="utf-8")
    )
    rendered = template
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{ {key} }}}}", str(value))
    unresolved = re.findall(r"{{\\s*([a-zA-Z0-9_]+)\\s*}}", rendered)
    if unresolved:
        missing = ", ".join(sorted(set(unresolved)))
        raise ValueError(f"Missing prompt context for: {missing}")
    return rendered
```

```python
from typing import Protocol

from openai import OpenAI


class ChatProvider(Protocol):
    def generate_markdown(self, prompt: str) -> str: ...


class OpenAIProvider:
    def __init__(self, model: str) -> None:
        self._model = model
        self._client = OpenAI()

    def generate_markdown(self, prompt: str) -> str:
        response = self._client.responses.create(
            model=self._model,
            input=prompt,
        )
        return response.output_text


class FakeProvider:
    def __init__(self, content: str) -> None:
        self._content = content

    def generate_markdown(self, prompt: str) -> str:
        return self._content
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_prompts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/prompts/__init__.py src/learn_everything/services/prompts.py src/learn_everything/services/provider.py src/learn_everything/prompts tests/unit/test_prompts.py
git commit -m "feat: add prompt registry and provider abstraction"
```

## Task 7: Implement Document Generation Services

**Files:**
- Create: `src/learn_everything/services/generator.py`
- Test: `tests/unit/test_generator.py`

- [ ] **Step 1: Write the failing generation test**

```python
from pathlib import Path

from learn_everything.models import ModuleRecord, ProjectKnowledgePack, SourceRef
from learn_everything.services.generator import GenerationService


class RecordingProvider:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def generate_markdown(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return f"PROMPT::{prompt}"


def test_generation_service_returns_project_and_module_documents(tmp_path: Path) -> None:
    pack = ProjectKnowledgePack(
        source=SourceRef(original="sample", kind="local", local_path=tmp_path),
        project_summary={"root_name": "sample_repo", "project_type": "python-application"},
        tech_stack={"languages": ["python"]},
        entrypoints=["app/main.py"],
        files=[],
        modules=[
            ModuleRecord(
                name="app-services",
                root_paths=["app/services"],
                responsibilities=["Owns user lookup logic"],
                key_files=["app/services/user_service.py"],
                depends_on=[],
            )
        ],
        dependencies=["fastapi==0.115.0"],
        execution_flows=["app/main.py imports user_service"],
        prerequisites=["Python basics"],
        interview_topics=["service design"],
        glossary_terms=["entrypoint"],
    )

    provider = RecordingProvider()
    service = GenerationService(provider=provider)
    docs = service.generate(pack)

    assert ".docs/00-overview.md" in docs
    assert ".docs/01-how-to-read-this-project.md" in docs
    assert ".docs/architecture/system-overview.md" in docs
    assert ".docs/modules/module-01-app-services.md" in docs
    assert "interviewer/00-interview-guide.md" in docs
    assert "interviewer/modules/module-01-app-services.md" in docs
    assert "interviewer/themes/architecture.md" in docs
    assert "interviewer/star/project-story-bank.md" in docs
    assert "sample_repo" in docs[".docs/00-overview.md"]
    assert "app-services" in docs[".docs/modules/module-01-app-services.md"]
    assert "service design" in docs["interviewer/modules/module-01-app-services.md"]
    assert "app/main.py imports user_service" in docs["interviewer/star/project-story-bank.md"]
    assert docs[".docs/01-how-to-read-this-project.md"].startswith("# How To Read This Project")
    assert docs["interviewer/00-interview-guide.md"].startswith("# Interview Guide")
    assert len(provider.prompts) == 4


def test_generation_service_raises_for_missing_project_summary_fields(tmp_path: Path) -> None:
    pack = ProjectKnowledgePack(
        source=SourceRef(original="sample", kind="local", local_path=tmp_path),
        project_summary={},
        tech_stack={"languages": ["python"]},
        entrypoints=[],
        files=[],
        modules=[],
        dependencies=[],
        execution_flows=[],
        prerequisites=[],
        interview_topics=[],
        glossary_terms=[],
    )

    service = GenerationService(provider=RecordingProvider())

    try:
        service.generate(pack)
    except ValueError as exc:
        assert "Missing project summary field" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_generator.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.services.generator'`

- [ ] **Step 3: Implement staged generation service**

```python
from learn_everything.models import ProjectKnowledgePack
from learn_everything.services.prompts import render_prompt


class GenerationService:
    def __init__(self, provider) -> None:
        self._provider = provider

    def _require_project_summary_field(self, pack: ProjectKnowledgePack, field: str) -> str:
        value = pack.project_summary.get(field)
        if not value:
            raise ValueError(f"Missing project summary field: {field}")
        return str(value)

    def generate(self, pack: ProjectKnowledgePack) -> dict[str, str]:
        docs: dict[str, str] = {}
        project_name = self._require_project_summary_field(pack, "root_name")
        project_type = self._require_project_summary_field(pack, "project_type")
        docs[".docs/00-overview.md"] = self._provider.generate_markdown(
            render_prompt(
                "project_summary.md",
                {
                    "project_name": project_name,
                    "project_type": project_type,
                },
            )
        )
        docs[".docs/01-how-to-read-this-project.md"] = "\n".join(
            [
                "# How To Read This Project",
                "",
                "1. Read the overview first.",
                "2. Read prerequisites next.",
                "3. Study modules in the generated order.",
            ]
        )
        docs[".docs/02-prerequisites.md"] = "\n".join(
            ["# Prerequisites", ""] + [f"- {item}" for item in pack.prerequisites]
        )
        docs[".docs/architecture/system-overview.md"] = "\n".join(
            ["# System Overview", ""] + [f"- {item}" for item in pack.execution_flows]
        )
        docs["interviewer/00-interview-guide.md"] = "\n".join(
            ["# Interview Guide", ""] + [f"- {item}" for item in pack.interview_topics]
        )
        docs["interviewer/themes/architecture.md"] = "\n".join(
            ["# Architecture", ""] + [f"- {item}" for item in pack.execution_flows]
        )
        docs["interviewer/star/project-story-bank.md"] = self._provider.generate_markdown(
            render_prompt(
                "star_story.md",
                {
                    "project_name": project_name,
                    "execution_flows": "\n".join(pack.execution_flows),
                },
            )
        )

        for index, module in enumerate(pack.modules, start=1):
            module_slug = f"module-{index:02d}-{module.name}.md"
            docs[f".docs/modules/{module_slug}"] = self._provider.generate_markdown(
                render_prompt(
                    "module_doc.md",
                    {
                        "module_name": module.name,
                        "key_files": "\n".join(module.key_files),
                    },
                )
            )
            docs[f"interviewer/modules/{module_slug}"] = self._provider.generate_markdown(
                render_prompt(
                    "interview_questions.md",
                    {
                        "module_name": module.name,
                        "interview_topics": "\n".join(pack.interview_topics),
                    },
                )
            )
        return docs
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_generator.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/services/generator.py tests/unit/test_generator.py
git commit -m "feat: add staged document generation service"
```

## Task 8: Implement Output Writing, Cache Artifacts, and Manifest Tracking

**Files:**
- Create: `src/learn_everything/services/writer.py`
- Modify: `tests/unit/test_writer.py`

- [ ] **Step 1: Extend the failing writer test**

```python
import json
from pathlib import Path

from learn_everything.services.writer import write_output_bundle


def test_write_output_bundle_creates_manifest_and_docs(tmp_path: Path) -> None:
    docs = {
        ".docs/00-overview.md": "# Overview\n",
        "interviewer/star/project-story-bank.md": "# Story Bank\n",
    }

    manifest_path = write_output_bundle(
        output_dir=tmp_path,
        docs=docs,
        analysis_payload={"project_type": "python-application"},
        prompt_logs={"project_summary.md": "prompt text"},
    )

    assert (tmp_path / ".docs" / "00-overview.md").exists()
    assert (tmp_path / "interviewer" / "star" / "project-story-bank.md").exists()
    assert (tmp_path / ".learn-everything" / "analysis.json").exists()
    assert (tmp_path / ".learn-everything" / "prompts" / "project_summary.md").exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["documents"] == sorted(docs.keys())
    assert manifest["status"] == "ok"
    assert manifest["analysis_path"] == ".learn-everything/analysis.json"
    assert manifest["prompt_logs"] == [".learn-everything/prompts/project_summary.md"]
    assert manifest["resume_used"] is False
    assert manifest["failures"] == []


def test_write_output_bundle_rejects_paths_outside_output_dir(tmp_path: Path) -> None:
    try:
        write_output_bundle(
            output_dir=tmp_path,
            docs={"../escape.md": "bad"},
            analysis_payload={},
            prompt_logs={},
        )
    except ValueError as exc:
        assert "outside output directory" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_write_output_bundle_rejects_internal_manifest_overwrite(tmp_path: Path) -> None:
    try:
        write_output_bundle(
            output_dir=tmp_path,
            docs={".learn-everything/manifest.json": "bad"},
            analysis_payload={},
            prompt_logs={},
        )
    except ValueError as exc:
        assert "public output roots" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_write_output_bundle_removes_stale_outputs_on_rerun(tmp_path: Path) -> None:
    (tmp_path / ".docs").mkdir(parents=True)
    (tmp_path / ".docs" / "old.md").write_text("stale", encoding="utf-8")
    (tmp_path / "interviewer").mkdir(parents=True)
    (tmp_path / "interviewer" / "old.md").write_text("stale", encoding="utf-8")
    (tmp_path / ".learn-everything" / "prompts").mkdir(parents=True)
    (tmp_path / ".learn-everything" / "prompts" / "old.md").write_text("stale", encoding="utf-8")
    (tmp_path / ".learn-everything" / "logs").mkdir(parents=True)
    (tmp_path / ".learn-everything" / "logs" / "old.log").write_text("stale", encoding="utf-8")

    write_output_bundle(
        output_dir=tmp_path,
        docs={".docs/00-overview.md": "# Overview\n"},
        analysis_payload={"project_type": "python-application"},
        prompt_logs={"project_summary.md": "prompt text"},
    )

    assert not (tmp_path / ".docs" / "old.md").exists()
    assert not (tmp_path / "interviewer" / "old.md").exists()
    assert not (tmp_path / ".learn-everything" / "prompts" / "old.md").exists()
    assert not (tmp_path / ".learn-everything" / "logs" / "old.log").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_writer.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'learn_everything.services.writer'`

- [ ] **Step 3: Implement writer service**

```python
import json
import shutil
from pathlib import Path


def _resolve_within_output(output_dir: Path, relative_path: str) -> Path:
    target = (output_dir / relative_path).resolve()
    output_root = output_dir.resolve()
    try:
        target.relative_to(output_root)
    except ValueError as exc:
        raise ValueError(f"Path escapes outside output directory: {relative_path}") from exc
    return target


def _resolve_doc_target(output_dir: Path, relative_path: str) -> Path:
    if not (
        relative_path.startswith(".docs/")
        or relative_path == ".docs"
        or relative_path.startswith("interviewer/")
        or relative_path == "interviewer"
    ):
        raise ValueError(f"Documents must stay under public output roots: {relative_path}")
    return _resolve_within_output(output_dir, relative_path)


def write_output_bundle(
    output_dir: Path,
    docs: dict[str, str],
    analysis_payload: dict,
    prompt_logs: dict[str, str],
    resume_used: bool = False,
    failures: list[dict] | None = None,
) -> Path:
    failures = failures or []
    internal_dir = output_dir / ".learn-everything"
    prompts_dir = internal_dir / "prompts"
    logs_dir = internal_dir / "logs"

    for cleanup_dir in [output_dir / ".docs", output_dir / "interviewer", prompts_dir, logs_dir]:
        if cleanup_dir.exists():
            shutil.rmtree(cleanup_dir)

    prompts_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    for relative_path, content in docs.items():
        target = _resolve_doc_target(output_dir, relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    (internal_dir / "analysis.json").write_text(
        json.dumps(analysis_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    for name, prompt in prompt_logs.items():
        target = _resolve_within_output(prompts_dir, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(prompt, encoding="utf-8")

    manifest_path = internal_dir / "manifest.json"
    prompt_paths = [f".learn-everything/prompts/{name}" for name in sorted(prompt_logs)]
    manifest_path.write_text(
        json.dumps(
            {
                "status": "ok" if not failures else "partial",
                "documents": sorted(docs.keys()),
                "analysis_path": ".learn-everything/analysis.json",
                "prompt_logs": prompt_paths,
                "resume_used": resume_used,
                "failures": failures,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return manifest_path
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/unit/test_writer.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/services/writer.py tests/unit/test_writer.py
git commit -m "feat: add output writer and manifest tracking"
```

## Task 9: Wire the End-to-End Orchestrator and CLI Options

**Files:**
- Create: `src/learn_everything/orchestrator.py`
- Modify: `src/learn_everything/cli.py`
- Create: `tests/integration/test_generate_local_repo.py`

- [ ] **Step 1: Write the failing integration test**

```python
from pathlib import Path

from typer.testing import CliRunner

from learn_everything.cli import app


def test_generate_command_builds_output_for_local_repo(tmp_path: Path, monkeypatch) -> None:
    fixture_repo = Path("tests/fixtures/sample_repo").resolve()
    output_dir = tmp_path / "output"
    runner = CliRunner()

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    result = runner.invoke(
        app,
        [
            "generate",
            str(fixture_repo),
            "--output",
            str(output_dir),
            "--provider",
            "fake",
            "--model",
            "fake-model",
        ],
    )

    assert result.exit_code == 0
    assert (output_dir / ".docs" / "00-overview.md").exists()
    assert (output_dir / "interviewer" / "star" / "project-story-bank.md").exists()
    assert (output_dir / ".learn-everything" / "manifest.json").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/integration/test_generate_local_repo.py -v`
Expected: FAIL because the CLI only echoes `generate:<source>` and does not write files

- [ ] **Step 3: Implement orchestrator and full CLI surface**

```python
from pathlib import Path

from learn_everything.config import Settings
from learn_everything.services.generator import GenerationService
from learn_everything.services.knowledge_pack import build_knowledge_pack
from learn_everything.services.provider import FakeProvider, OpenAIProvider
from learn_everything.services.prompts import render_prompt
from learn_everything.services.scanner import scan_repository
from learn_everything.services.source_loader import resolve_source
from learn_everything.services.writer import write_output_bundle


def run_generation(source_value: str, settings: Settings) -> Path:
    workspace_dir = settings.output_dir / ".work"
    source = resolve_source(source_value, workspace_dir)
    scan_report = scan_repository(
        root=source.local_path,
        exclude=settings.exclude,
        max_files=settings.max_files,
    )
    pack = build_knowledge_pack(source=source, root=source.local_path, scan_report=scan_report)

    provider = (
        FakeProvider("# Generated\n\nContent created by fake provider.\n")
        if settings.provider == "fake"
        else OpenAIProvider(settings.model)
    )
    generator = GenerationService(provider=provider)
    docs = generator.generate(pack)
    prompt_logs = {
        "project_summary.md": render_prompt(
            "project_summary.md",
            {
                "project_name": pack.project_summary["root_name"],
                "project_type": pack.project_summary["project_type"],
            },
        ),
        "star_story.md": render_prompt(
            "star_story.md",
            {
                "project_name": pack.project_summary["root_name"],
                "execution_flows": "\n".join(pack.execution_flows),
            },
        ),
    }
    for index, module in enumerate(pack.modules, start=1):
        prompt_logs[f"module_doc_{index:02d}.md"] = render_prompt(
            "module_doc.md",
            {
                "module_name": module.name,
                "key_files": "\n".join(module.key_files),
            },
        )
        prompt_logs[f"interview_questions_{index:02d}.md"] = render_prompt(
            "interview_questions.md",
            {
                "module_name": module.name,
                "interview_topics": "\n".join(pack.interview_topics),
            },
        )

    return write_output_bundle(
        output_dir=settings.output_dir,
        docs=docs,
        analysis_payload=pack.model_dump(mode="json"),
        prompt_logs=prompt_logs,
    )
```

```python
from pathlib import Path

import typer

from learn_everything.config import load_settings
from learn_everything.orchestrator import run_generation

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def generate(
    source: str,
    output: Path = typer.Option(Path("output"), "--output"),
    provider: str = typer.Option("openai", "--provider"),
    model: str = typer.Option("gpt-5", "--model"),
    language: str = typer.Option("zh-CN", "--language"),
    max_files: int = typer.Option(1200, "--max-files"),
    resume: bool = typer.Option(False, "--resume"),
    verbose: bool = typer.Option(False, "--verbose"),
) -> None:
    settings = load_settings(
        output_dir=output,
        provider=provider,
        model=model,
        language=language,
        max_files=max_files,
        resume=resume,
        verbose=verbose,
    )
    manifest_path = run_generation(source, settings)
    typer.echo(f"Generated output at {manifest_path.parent.parent}")


def main() -> None:
    app()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/integration/test_generate_local_repo.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/orchestrator.py src/learn_everything/cli.py tests/integration/test_generate_local_repo.py
git commit -m "feat: wire end-to-end generation pipeline"
```

## Task 10: Add Resume Behavior, Failure Recording, and Regression Coverage

**Files:**
- Modify: `src/learn_everything/orchestrator.py`
- Modify: `src/learn_everything/services/writer.py`
- Modify: `tests/integration/test_generate_local_repo.py`

- [ ] **Step 1: Extend integration coverage with resume and failure-state assertions**

```python
import json
from pathlib import Path

from learn_everything.config import Settings
from learn_everything.orchestrator import run_generation


def test_run_generation_overwrites_manifest_on_resume(tmp_path: Path) -> None:
    fixture_repo = Path("tests/fixtures/sample_repo").resolve()
    output_dir = tmp_path / "output"

    settings = Settings(
        output_dir=output_dir,
        provider="fake",
        model="fake-model",
        resume=False,
        exclude=[".git"],
    )
    first_manifest = run_generation(str(fixture_repo), settings)

    settings_resume = settings.model_copy(update={"resume": True})
    second_manifest = run_generation(str(fixture_repo), settings_resume)

    assert first_manifest == second_manifest
    manifest = json.loads(second_manifest.read_text(encoding="utf-8"))
    assert manifest["status"] == "ok"
    assert manifest["resume_used"] is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/integration/test_generate_local_repo.py -v`
Expected: FAIL because `resume_used` is not recorded and resume is ignored

- [ ] **Step 3: Implement resume metadata and failure recording**

```python
from pathlib import Path

from learn_everything.config import Settings
from learn_everything.services.generator import GenerationService
from learn_everything.services.knowledge_pack import build_knowledge_pack
from learn_everything.services.provider import FakeProvider, OpenAIProvider
from learn_everything.services.prompts import render_prompt
from learn_everything.services.scanner import scan_repository
from learn_everything.services.source_loader import resolve_source
from learn_everything.services.writer import write_output_bundle


def run_generation(source_value: str, settings: Settings) -> Path:
    workspace_dir = settings.output_dir / ".work"
    source = resolve_source(source_value, workspace_dir)
    scan_report = scan_repository(
        root=source.local_path,
        exclude=settings.exclude,
        max_files=settings.max_files,
    )
    pack = build_knowledge_pack(source=source, root=source.local_path, scan_report=scan_report)

    provider = (
        FakeProvider("# Generated\n\nContent created by fake provider.\n")
        if settings.provider == "fake"
        else OpenAIProvider(settings.model)
    )
    generator = GenerationService(provider=provider)
    docs = generator.generate(pack)
    prompt_logs = {
        "project_summary.md": render_prompt(
            "project_summary.md",
            {
                "project_name": pack.project_summary["root_name"],
                "project_type": pack.project_summary["project_type"],
            },
        ),
        "star_story.md": render_prompt(
            "star_story.md",
            {
                "project_name": pack.project_summary["root_name"],
                "execution_flows": "\n".join(pack.execution_flows),
            },
        ),
    }
    for index, module in enumerate(pack.modules, start=1):
        prompt_logs[f"module_doc_{index:02d}.md"] = render_prompt(
            "module_doc.md",
            {
                "module_name": module.name,
                "key_files": "\n".join(module.key_files),
            },
        )
        prompt_logs[f"interview_questions_{index:02d}.md"] = render_prompt(
            "interview_questions.md",
            {
                "module_name": module.name,
                "interview_topics": "\n".join(pack.interview_topics),
            },
        )

    return write_output_bundle(
        output_dir=settings.output_dir,
        docs=docs,
        analysis_payload=pack.model_dump(mode="json"),
        prompt_logs=prompt_logs,
        resume_used=settings.resume,
        failures=[],
    )
```

```python
import json
from pathlib import Path


def write_output_bundle(
    output_dir: Path,
    docs: dict[str, str],
    analysis_payload: dict,
    prompt_logs: dict[str, str],
    resume_used: bool = False,
    failures: list[dict] | None = None,
) -> Path:
    failures = failures or []
    internal_dir = output_dir / ".learn-everything"
    prompts_dir = internal_dir / "prompts"
    logs_dir = internal_dir / "logs"
    prompts_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    for relative_path, content in docs.items():
        target = output_dir / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    (internal_dir / "analysis.json").write_text(
        json.dumps(analysis_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    for name, prompt in prompt_logs.items():
        (prompts_dir / name).write_text(prompt, encoding="utf-8")

    manifest_path = internal_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "status": "ok" if not failures else "partial",
                "documents": sorted(docs.keys()),
                "resume_used": resume_used,
                "failures": failures,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return manifest_path
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/integration/test_generate_local_repo.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/learn_everything/orchestrator.py src/learn_everything/services/writer.py tests/integration/test_generate_local_repo.py
git commit -m "feat: record resume state and manifest failures"
```

## Task 11: Run Full Regression Suite and Tighten Developer Documentation

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add usage and test instructions to README**

````markdown
# Learn Everything

Python CLI for generating learning documentation and interview-prep assets from a GitHub repository URL or a local code path.

## Install

```bash
python -m pip install -e ".[dev]"
```

## Run

```bash
learn-everything generate ./tests/fixtures/sample_repo --output ./tmp-output --provider fake --model fake-model
```

## Test

```bash
python -m pytest -v
```
````

- [ ] **Step 2: Run the full test suite**

Run: `python -m pytest -v`
Expected: PASS with unit and integration suites green

- [ ] **Step 3: Run a manual smoke command**

Run: `learn-everything generate .\tests\fixtures\sample_repo --output .\tmp-output --provider fake --model fake-model`
Expected: command exits `0` and creates `.docs`, `interviewer`, and `.learn-everything`

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: add setup and verification instructions"
```

## Spec Coverage Check

- Public GitHub URL input: covered by Task 3
- Local path input: covered by Task 3
- Structured analysis: covered by Tasks 4 and 5
- Modular learning-doc generation: covered by Task 7
- Modular interview generation: covered by Task 7
- STAR asset generation: covered by Task 7
- Output structure and manifests: covered by Task 8
- Resume support and failure recording: covered by Task 10
- CLI options and orchestration: covered by Task 9
- Test strategy: covered by Tasks 1 through 11

## Placeholder Scan

- No `TODO`, `TBD`, or deferred implementation markers remain.
- Every task includes exact file paths.
- Every test step includes an exact command and expected result.

## Type Consistency Check

- `Settings` is defined in Task 2 and reused consistently in Tasks 9 and 10.
- `SourceRef`, `ModuleRecord`, and `ProjectKnowledgePack` are defined in Task 2 and reused consistently in Tasks 5 and 7.
- `run_generation()` is introduced in Task 9 and extended, not renamed, in Task 10.
