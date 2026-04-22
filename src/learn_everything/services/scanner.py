import os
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


PROJECT_TYPE_LANGUAGE_HINTS = {
    "javascript-application": {"javascript", "typescript"},
    "go-application": {"go"},
}


def _should_skip(path: Path, exclude: list[str]) -> bool:
    path_str = path.as_posix()
    if path_str == ".":
        path_str = ""
    for raw_pattern in exclude:
        pattern = raw_pattern.replace("\\", "/")
        if pattern.startswith("./"):
            pattern = pattern[2:]
        pattern = pattern.strip("/")
        if not pattern:
            continue
        if "/" in pattern:
            if path_str == pattern or path_str.startswith(f"{pattern}/"):
                return True
        elif pattern in path.parts:
            return True
    return False


def _detect_project_type(root: Path, detected_languages: set[str]) -> str:
    if (root / "requirements.txt").exists() or (root / "pyproject.toml").exists():
        return "python-application"
    if (root / "package.json").exists() and detected_languages.intersection(
        PROJECT_TYPE_LANGUAGE_HINTS["javascript-application"]
    ):
        return "javascript-application"
    if (root / "go.mod").exists() and detected_languages.intersection(
        PROJECT_TYPE_LANGUAGE_HINTS["go-application"]
    ):
        return "go-application"
    return "unknown"


def _is_entrypoint(path: Path) -> bool:
    return path.name in {"main.py", "__main__.py", "app.py"}


def scan_repository(root: Path, exclude: list[str], max_files: int) -> dict:
    files: list[FileRecord] = []
    entrypoints: list[str] = []
    detected_languages: set[str] = set()
    for current_root, dirnames, filenames in os.walk(root):
        current_root_path = Path(current_root)
        relative_root = current_root_path.relative_to(root)
        dirnames[:] = sorted(
            directory
            for directory in dirnames
            if not _should_skip(relative_root / directory, exclude)
        )
        for filename in sorted(filenames):
            relative_path = relative_root / filename
            if _should_skip(relative_path, exclude):
                continue
            if _is_entrypoint(relative_path):
                entrypoints.append(relative_path.as_posix())
            if len(files) >= max_files:
                continue
            suffix = relative_path.suffix.lower()
            if suffix not in SOURCE_SUFFIXES:
                continue
            detected_languages.add(SOURCE_SUFFIXES[suffix])
            files.append(
                FileRecord(
                    path=relative_path.as_posix(),
                    language=SOURCE_SUFFIXES[suffix],
                    size=(root / relative_path).stat().st_size,
                    is_test=any(part.startswith("test") for part in relative_path.parts),
                )
            )
    dependency_files = [
        item
        for item in ["requirements.txt", "pyproject.toml", "package.json", "go.mod"]
        if (root / item).exists()
    ]
    return {
        "project_type": _detect_project_type(root, detected_languages),
        "dependencies": dependency_files,
        "entrypoints": entrypoints,
        "files": files,
    }
