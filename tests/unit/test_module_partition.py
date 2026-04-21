from pathlib import Path

from learn_everything.models import SourceRef
from learn_everything.services.knowledge_pack import build_knowledge_pack
from learn_everything.services.scanner import scan_repository


def test_build_knowledge_pack_groups_service_module() -> None:
    repo_path = Path("tests/fixtures/sample_repo").resolve()
    scan = scan_repository(repo_path, exclude=[".git"], max_files=50)
    source = SourceRef(original=str(repo_path), kind="local", local_path=repo_path)

    pack = build_knowledge_pack(source=source, root=repo_path, scan_report=scan)

    assert pack.entrypoints == ["app/main.py"]
    assert "fastapi==0.115.0" in pack.dependencies
    assert any(module.name == "app-services" for module in pack.modules)
    service_module = next(module for module in pack.modules if module.name == "app-services")
    assert "app/services/user_service.py" in service_module.key_files
