import json
from pathlib import Path

from learn_everything.services.writer import write_output_bundle


def test_write_output_bundle_creates_manifest_and_docs(tmp_path: Path) -> None:
    docs = {
        ".docs/00-overview.md": "# Overview\n",
        "interviewer/star/project-story-bank.md": "# Story Bank\n",
    }

    manifest_path = write_output_bundle(
        output_dir=tmp_path,
        docs=docs,
        analysis_payload={"project_type": "python-application"},
        prompt_logs={"project_summary.md": "prompt text"},
    )

    assert (tmp_path / ".docs" / "00-overview.md").exists()
    assert (tmp_path / "interviewer" / "star" / "project-story-bank.md").exists()
    assert (tmp_path / ".learn-everything" / "analysis.json").exists()
    assert (tmp_path / ".learn-everything" / "prompts" / "project_summary.md").exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["documents"] == sorted(docs.keys())
    assert manifest["status"] == "ok"
    assert manifest["analysis_path"] == ".learn-everything/analysis.json"
    assert manifest["prompt_logs"] == [".learn-everything/prompts/project_summary.md"]
    assert manifest["resume_used"] is False
    assert manifest["failures"] == []
