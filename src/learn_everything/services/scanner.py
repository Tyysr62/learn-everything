from pathlib import Path

from learn_everything.models import FileRecord

SOURCE_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".jsx": "javascript",
    ".go": "go",
    ".java": "java",
    ".rs": "rust",
}


def _should_skip(path: Path, exclude: list[str]) -> bool:
    return any(part in exclude for part in path.parts)


def _detect_project_type(root: Path) -> str:
    if (root / "requirements.txt").exists() or (root / "pyproject.toml").exists():
        return "python-application"
    return "unknown"


def _find_entrypoints(root: Path) -> list[str]:
    candidates: list[str] = []
    for relative in ["main.py", "app/main.py", "src/main.py"]:
        if (root / relative).exists():
            candidates.append(relative)
    return candidates


def scan_repository(root: Path, exclude: list[str], max_files: int) -> dict:
    files: list[FileRecord] = []
    for path in sorted(root.rglob("*")):
        if len(files) >= max_files:
            break
        if not path.is_file():
            continue
        if _should_skip(path.relative_to(root), exclude):
            continue
        suffix = path.suffix.lower()
        if suffix not in SOURCE_SUFFIXES:
            continue
        files.append(
            FileRecord(
                path=path.relative_to(root).as_posix(),
                language=SOURCE_SUFFIXES[suffix],
                size=path.stat().st_size,
                is_test=any(part.startswith("test") for part in path.parts),
            )
        )

    dependency_files = [
        item
        for item in ["requirements.txt", "pyproject.toml", "package.json", "go.mod"]
        if (root / item).exists()
    ]
    return {
        "project_type": _detect_project_type(root),
        "dependencies": dependency_files,
        "entrypoints": _find_entrypoints(root),
        "files": files,
    }
