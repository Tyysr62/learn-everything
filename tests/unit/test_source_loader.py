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
