import subprocess
import uuid
from pathlib import Path

from learn_everything.models import SourceRef


def _is_github_url(value: str) -> bool:
    return value.startswith("https://github.com/") or value.startswith("http://github.com/")


def _clone_repo(url: str, workspace_dir: Path) -> Path:
    workspace_dir.mkdir(parents=True, exist_ok=True)
    target = workspace_dir / f"repo-{uuid.uuid4().hex}"
    subprocess.run(
        ["git", "clone", "--depth", "1", url, str(target)],
        check=True,
        capture_output=True,
        text=True,
    )
    return target


def resolve_source(source: str, workspace_dir: Path) -> SourceRef:
    candidate = Path(source)
    if candidate.exists():
        if not candidate.is_dir():
            raise ValueError(f"Local source must be a directory: {source}")
        return SourceRef(original=source, kind="local", local_path=candidate.resolve())
    if _is_github_url(source):
        local_path = _clone_repo(source, workspace_dir)
        return SourceRef(original=source, kind="github", local_path=local_path.resolve())
    raise ValueError(f"Unsupported source: {source}")
