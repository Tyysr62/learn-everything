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
    if values:
        return values
    return [filename for filename in dependency_files if filename != "requirements.txt"]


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
