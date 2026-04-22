import json
import shutil
from pathlib import Path


def _normalize_relative_path(relative_path: str) -> str:
    return relative_path.replace("\\", "/")


def _resolve_within_output(output_dir: Path, relative_path: str) -> Path:
    normalized_relative_path = _normalize_relative_path(relative_path)
    target = (output_dir / normalized_relative_path).resolve()
    output_root = output_dir.resolve()
    try:
        target.relative_to(output_root)
    except ValueError as exc:
        raise ValueError(f"Path escapes outside output directory: {relative_path}") from exc
    return target


def _resolve_doc_target(output_dir: Path, relative_path: str) -> Path:
    target = _resolve_within_output(output_dir, relative_path)
    normalized_relative_path = _normalize_relative_path(relative_path)
    if not (
        normalized_relative_path.startswith(".docs/")
        or normalized_relative_path == ".docs"
        or normalized_relative_path.startswith("interviewer/")
        or normalized_relative_path == "interviewer"
    ):
        raise ValueError(f"Documents must stay under public output roots: {relative_path}")
    return target


def write_output_bundle(
    output_dir: Path,
    docs: dict[str, str],
    analysis_payload: dict,
    prompt_logs: dict[str, str],
    resume_used: bool = False,
    failures: list[dict] | None = None,
) -> Path:
    failures = failures or []
    internal_dir = output_dir / ".learn-everything"
    prompts_dir = internal_dir / "prompts"
    logs_dir = internal_dir / "logs"

    for relative_path in docs:
        _resolve_doc_target(output_dir, relative_path)

    for name in prompt_logs:
        _resolve_within_output(prompts_dir, name)

    for cleanup_dir in [output_dir / ".docs", output_dir / "interviewer", prompts_dir, logs_dir]:
        if cleanup_dir.exists():
            shutil.rmtree(cleanup_dir)

    prompts_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    for relative_path, content in docs.items():
        target = _resolve_doc_target(output_dir, relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    (internal_dir / "analysis.json").write_text(
        json.dumps(analysis_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    for name, prompt in prompt_logs.items():
        target = _resolve_within_output(prompts_dir, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(prompt, encoding="utf-8")

    manifest_path = internal_dir / "manifest.json"
    prompt_paths = [f".learn-everything/prompts/{name}" for name in sorted(prompt_logs)]
    document_paths = sorted(_normalize_relative_path(relative_path) for relative_path in docs)
    manifest_path.write_text(
        json.dumps(
            {
                "status": "ok" if not failures else "partial",
                "documents": document_paths,
                "analysis_path": ".learn-everything/analysis.json",
                "prompt_logs": prompt_paths,
                "resume_used": resume_used,
                "failures": failures,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return manifest_path
