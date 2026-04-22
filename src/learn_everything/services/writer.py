import json
from pathlib import Path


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
    prompts_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    for relative_path, content in docs.items():
        target = output_dir / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    (internal_dir / "analysis.json").write_text(
        json.dumps(analysis_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    for name, prompt in prompt_logs.items():
        (prompts_dir / name).write_text(prompt, encoding="utf-8")

    manifest_path = internal_dir / "manifest.json"
    prompt_paths = [f".learn-everything/prompts/{name}" for name in sorted(prompt_logs)]
    manifest_path.write_text(
        json.dumps(
            {
                "status": "ok" if not failures else "partial",
                "documents": sorted(docs.keys()),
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
