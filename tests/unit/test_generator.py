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
    assert docs[".docs/02-prerequisites.md"].startswith("# Prerequisites")
    assert docs[".docs/architecture/system-overview.md"].startswith("# System Overview")
    assert docs["interviewer/00-interview-guide.md"].startswith("# Interview Guide")
    assert docs["interviewer/themes/architecture.md"].startswith("# Architecture")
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
