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


def test_scan_repository_detects_javascript_project_type(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    (repo_path / "src").mkdir(parents=True)
    (repo_path / "package.json").write_text('{"name":"demo"}\n', encoding="utf-8")
    (repo_path / "src" / "index.ts").write_text("export const value = 1;\n", encoding="utf-8")

    report = scan_repository(repo_path, exclude=[".git"], max_files=50)

    assert report["project_type"] == "javascript-application"
    assert "package.json" in report["dependencies"]
    assert any(item.path == "src/index.ts" and item.language == "typescript" for item in report["files"])


def test_scan_repository_detects_go_project_type(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    (repo_path / "cmd").mkdir(parents=True)
    (repo_path / "go.mod").write_text(
        "\n".join(
            [
                "module example.com/demo",
                "",
                "go 1.22",
            ]
        ),
        encoding="utf-8",
    )
    (repo_path / "cmd" / "main.go").write_text("package main\n\nfunc main() {}\n", encoding="utf-8")

    report = scan_repository(repo_path, exclude=[".git"], max_files=50)

    assert report["project_type"] == "go-application"
    assert "go.mod" in report["dependencies"]
    assert any(item.path == "cmd/main.go" and item.language == "go" for item in report["files"])
