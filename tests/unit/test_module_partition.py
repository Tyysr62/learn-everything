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
    assert service_module.root_paths == ["app/services"]
    assert "app/services/user_service.py" in service_module.key_files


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


def test_build_knowledge_pack_parses_pyproject_dependencies(
    tmp_path: Path,
) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "pyproject.toml").write_text(
        "\n".join(
            [
                "[project]",
                'dependencies = ["fastapi>=0.115", "uvicorn>=0.30"]',
            ]
        ),
        encoding="utf-8",
    )
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "python-application",
        "entrypoints": [],
        "dependencies": ["pyproject.toml"],
        "files": [],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.dependencies == ["fastapi>=0.115", "uvicorn>=0.30"]


def test_build_knowledge_pack_parses_package_json_dependencies(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "package.json").write_text(
        '{"dependencies":{"react":"^18.3.1"},"devDependencies":{"vitest":"^2.1.0"}}',
        encoding="utf-8",
    )
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "javascript-application",
        "entrypoints": [],
        "dependencies": ["package.json"],
        "files": [],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.dependencies == ["react (^18.3.1)", "vitest (^2.1.0)"]


def test_build_knowledge_pack_parses_go_mod_dependencies(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "go.mod").write_text(
        "\n".join(
            [
                "module example.com/demo",
                "",
                "go 1.22",
                "",
                "require (",
                "\tgithub.com/gin-gonic/gin v1.10.0",
                "\tgolang.org/x/text v0.21.0",
                ")",
            ]
        ),
        encoding="utf-8",
    )
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "go-application",
        "entrypoints": [],
        "dependencies": ["go.mod"],
        "files": [],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.dependencies == [
        "github.com/gin-gonic/gin v1.10.0",
        "golang.org/x/text v0.21.0",
    ]


def test_build_knowledge_pack_uses_javascript_defaults(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "javascript-application",
        "entrypoints": ["src/index.ts"],
        "dependencies": [],
        "files": [
            FileRecord(
                path="src/index.ts",
                language="typescript",
                size=50,
                is_test=False,
            )
        ],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.execution_flows == [
        "Entrypoint initializes the JavaScript runtime, wires application modules, and handles requests or commands."
    ]
    assert pack.prerequisites == ["JavaScript basics", "package scripts", "dependency installation"]


def test_build_knowledge_pack_uses_go_defaults(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "go-application",
        "entrypoints": ["cmd/main.go"],
        "dependencies": [],
        "files": [
            FileRecord(
                path="cmd/main.go",
                language="go",
                size=50,
                is_test=False,
            )
        ],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.execution_flows == [
        "Entrypoint configures application packages, starts the Go process, and coordinates request or job handling."
    ]
    assert pack.prerequisites == ["Go basics", "module management", "build and test commands"]


def test_build_knowledge_pack_uses_generic_defaults_for_unknown_projects(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)
    scan_report = {
        "project_type": "unknown",
        "entrypoints": [],
        "dependencies": [],
        "files": [],
    }

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan_report)

    assert pack.execution_flows == [
        "Entrypoints coordinate project modules and move data through the main runtime path."
    ]
    assert pack.prerequisites == ["language basics", "dependency installation", "build or run commands"]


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
