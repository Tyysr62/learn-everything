import json
from pathlib import Path

from learn_everything.config import Settings
from learn_everything.orchestrator import run_generation


def test_run_generation_builds_docs_for_local_sample_repo(tmp_path: Path) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"
    output_dir = tmp_path / "generated"

    manifest_path = run_generation(
        str(sample_repo),
        Settings(
            provider="fake",
            model="fake-model",
            language="en",
            output_dir=output_dir,
            max_files=50,
            resume=False,
            verbose=False,
        ),
    )

    assert manifest_path == output_dir / ".learn-everything" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "ok"
    assert ".docs/00-overview.md" in manifest["documents"]
    assert "interviewer/star/project-story-bank.md" in manifest["documents"]
    assert ".learn-everything/prompts/project_summary.md" in manifest["prompt_logs"]
    assert ".learn-everything/prompts/star_story.md" in manifest["prompt_logs"]
    assert any(path.startswith(".learn-everything/prompts/modules/") for path in manifest["prompt_logs"])
    assert any(path.startswith(".learn-everything/prompts/interviews/") for path in manifest["prompt_logs"])

    analysis = json.loads((output_dir / ".learn-everything" / "analysis.json").read_text(encoding="utf-8"))
    assert analysis["project_summary"]["root_name"] == "sample_repo"
    assert analysis["source"]["kind"] == "local"
    assert (output_dir / ".docs" / "00-overview.md").read_text(encoding="utf-8").startswith("# Fake Generated")
    assert (
        output_dir / "interviewer" / "star" / "project-story-bank.md"
    ).read_text(encoding="utf-8").startswith("# Fake Generated")


def test_run_generation_rejects_unsupported_provider(tmp_path: Path) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"

    try:
        run_generation(
            str(sample_repo),
            Settings(
                provider="bogus",
                model="fake-model",
                language="en",
                output_dir=tmp_path / "generated",
                max_files=50,
                resume=False,
                verbose=False,
            ),
        )
    except ValueError as exc:
        assert "Unsupported provider" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unsupported provider")
