from pathlib import Path
import sys
import types

from learn_everything.models import ModuleRecord, ProjectKnowledgePack, SourceRef
from learn_everything.services.generator import GenerationService

sys.modules.setdefault("openai", types.SimpleNamespace(OpenAI=object))

from learn_everything.services.provider import FakeProvider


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

    service = GenerationService(provider=FakeProvider("# Generated\n"))
    docs = service.generate(pack)

    assert ".docs/00-overview.md" in docs
    assert ".docs/01-how-to-read-this-project.md" in docs
    assert ".docs/architecture/system-overview.md" in docs
    assert ".docs/modules/module-01-app-services.md" in docs
    assert "interviewer/00-interview-guide.md" in docs
    assert "interviewer/modules/module-01-app-services.md" in docs
    assert "interviewer/themes/architecture.md" in docs
    assert "interviewer/star/project-story-bank.md" in docs
