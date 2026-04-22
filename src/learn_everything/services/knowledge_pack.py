import json
from pathlib import Path
import tomllib

from learn_everything.models import ProjectKnowledgePack, SourceRef
from learn_everything.services.module_partition import partition_modules


def _read_requirements_dependencies(path: Path) -> list[str]:
    try:
        return [
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#") and not line.lstrip().startswith("-")
        ]
    except OSError:
        return []


def _format_named_dependency(name: str, spec: str | None) -> str:
    if spec is None or spec == "*":
        return name
    return f"{name} ({spec})"


def _extract_pyproject_spec(value: object) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        version = value.get("version")
        if isinstance(version, str):
            return version
    return None


def _read_pyproject_dependencies(path: Path) -> list[str]:
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return []

    values: list[str] = []
    project = data.get("project")
    if isinstance(project, dict):
        dependencies = project.get("dependencies")
        if isinstance(dependencies, list):
            values.extend(item for item in dependencies if isinstance(item, str) and item.strip())

    tool = data.get("tool")
    if not isinstance(tool, dict):
        return values
    poetry = tool.get("poetry")
    if not isinstance(poetry, dict):
        return values
    poetry_dependencies = poetry.get("dependencies")
    if not isinstance(poetry_dependencies, dict):
        return values

    for name, spec_value in poetry_dependencies.items():
        if not isinstance(name, str) or not name.strip() or name == "python":
            continue
        values.append(_format_named_dependency(name, _extract_pyproject_spec(spec_value)))
    return values


def _read_package_json_dependencies(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    values: list[str] = []
    for key in ("dependencies", "devDependencies"):
        section = data.get(key)
        if not isinstance(section, dict):
            continue
        for name, spec in section.items():
            if not isinstance(name, str) or not name.strip():
                continue
            values.append(_format_named_dependency(name, spec if isinstance(spec, str) else None))
    return values


def _parse_go_mod_requirement(raw_value: str) -> str | None:
    value = raw_value.split("//", 1)[0].strip()
    if not value:
        return None
    parts = value.split()
    if len(parts) < 2:
        return None
    return " ".join(parts[:2])


def _read_go_mod_dependencies(path: Path) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []

    values: list[str] = []
    in_require_block = False
    for line in lines:
        stripped = line.strip()
        if stripped == "require (":
            in_require_block = True
            continue
        if in_require_block and stripped == ")":
            in_require_block = False
            continue
        if in_require_block:
            parsed = _parse_go_mod_requirement(stripped)
            if parsed is not None:
                values.append(parsed)
            continue
        if stripped.startswith("require "):
            parsed = _parse_go_mod_requirement(stripped[len("require ") :])
            if parsed is not None:
                values.append(parsed)
    return values


def _read_dependencies(root: Path, dependency_files: list[str]) -> list[str]:
    values: list[str] = []
    readers = {
        "requirements.txt": _read_requirements_dependencies,
        "pyproject.toml": _read_pyproject_dependencies,
        "package.json": _read_package_json_dependencies,
        "go.mod": _read_go_mod_dependencies,
    }
    for filename in dependency_files:
        reader = readers.get(filename)
        if reader is None:
            continue
        values.extend(reader(root / filename))
    return list(dict.fromkeys(values))


def _default_guidance(project_type: str) -> tuple[list[str], list[str]]:
    defaults = {
        "python-application": (
            ["Entrypoint imports service module and returns domain data."],
            ["Python basics", "virtual environments", "package dependencies"],
        ),
        "javascript-application": (
            [
                "Entrypoint initializes the JavaScript runtime, wires application modules, and handles requests or commands."
            ],
            ["JavaScript basics", "package scripts", "dependency installation"],
        ),
        "go-application": (
            [
                "Entrypoint configures application packages, starts the Go process, and coordinates request or job handling."
            ],
            ["Go basics", "module management", "build and test commands"],
        ),
    }
    return defaults.get(
        project_type,
        (
            ["Entrypoints coordinate project modules and move data through the main runtime path."],
            ["language basics", "dependency installation", "build or run commands"],
        ),
    )


def build_knowledge_pack(source: SourceRef, root: Path, scan_report: dict) -> ProjectKnowledgePack:
    modules = partition_modules(scan_report["files"])
    execution_flows, prerequisites = _default_guidance(scan_report["project_type"])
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
        execution_flows=execution_flows,
        prerequisites=prerequisites,
        interview_topics=["module boundaries", "dependency management", "testing strategy"],
        glossary_terms=["entrypoint", "service layer"],
    )
