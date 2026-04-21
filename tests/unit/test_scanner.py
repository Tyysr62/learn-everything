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
