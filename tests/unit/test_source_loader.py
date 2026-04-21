from pathlib import Path

from learn_everything.services.source_loader import resolve_source


def test_resolve_source_for_local_path(tmp_path: Path) -> None:
    project_dir = tmp_path / "sample"
    project_dir.mkdir()

    source = resolve_source(str(project_dir), tmp_path / "workspace")

    assert source.kind == "local"
    assert source.local_path == project_dir


def test_resolve_source_rejects_non_github_urls(tmp_path: Path) -> None:
    try:
        resolve_source("https://example.com/project.zip", tmp_path / "workspace")
    except ValueError as exc:
        assert "Unsupported source" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_resolve_source_rejects_local_file_path(tmp_path: Path) -> None:
    file_path = tmp_path / "README.md"
    file_path.write_text("hello", encoding="utf-8")

    try:
        resolve_source(str(file_path), tmp_path / "workspace")
    except ValueError as exc:
        assert "directory" in str(exc)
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
