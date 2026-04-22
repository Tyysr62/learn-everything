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


def test_write_output_bundle_rejects_paths_outside_output_dir(tmp_path: Path) -> None:
    try:
        write_output_bundle(
            output_dir=tmp_path,
            docs={"../escape.md": "bad"},
            analysis_payload={},
            prompt_logs={},
        )
    except ValueError as exc:
        assert "outside output directory" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_write_output_bundle_rejects_internal_manifest_overwrite(tmp_path: Path) -> None:
    try:
        write_output_bundle(
            output_dir=tmp_path,
            docs={".learn-everything/manifest.json": "bad"},
            analysis_payload={},
            prompt_logs={},
        )
    except ValueError as exc:
        assert "public output roots" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_write_output_bundle_removes_stale_outputs_on_rerun(tmp_path: Path) -> None:
    (tmp_path / ".docs").mkdir(parents=True)
    (tmp_path / ".docs" / "old.md").write_text("stale", encoding="utf-8")
    (tmp_path / "interviewer").mkdir(parents=True)
    (tmp_path / "interviewer" / "old.md").write_text("stale", encoding="utf-8")
    (tmp_path / ".learn-everything" / "prompts").mkdir(parents=True)
    (tmp_path / ".learn-everything" / "prompts" / "old.md").write_text("stale", encoding="utf-8")
    (tmp_path / ".learn-everything" / "logs").mkdir(parents=True)
    (tmp_path / ".learn-everything" / "logs" / "old.log").write_text("stale", encoding="utf-8")

    write_output_bundle(
        output_dir=tmp_path,
        docs={".docs/00-overview.md": "# Overview\n"},
        analysis_payload={"project_type": "python-application"},
        prompt_logs={"project_summary.md": "prompt text"},
    )

    assert not (tmp_path / ".docs" / "old.md").exists()
    assert not (tmp_path / "interviewer" / "old.md").exists()
    assert not (tmp_path / ".learn-everything" / "prompts" / "old.md").exists()
    assert not (tmp_path / ".learn-everything" / "logs" / "old.log").exists()


def test_write_output_bundle_preserves_existing_outputs_when_doc_validation_fails(
    tmp_path: Path,
) -> None:
    existing_doc = tmp_path / ".docs" / "existing.md"
    existing_doc.parent.mkdir(parents=True)
    existing_doc.write_text("keep me", encoding="utf-8")

    try:
        write_output_bundle(
            output_dir=tmp_path,
            docs={"../escape.md": "bad"},
            analysis_payload={"project_type": "python-application"},
            prompt_logs={"project_summary.md": "prompt text"},
        )
    except ValueError as exc:
        assert "outside output directory" in str(exc)
    else:
        raise AssertionError("Expected ValueError")

    assert existing_doc.read_text(encoding="utf-8") == "keep me"


def test_write_output_bundle_accepts_windows_style_interviewer_doc_path(
    tmp_path: Path,
) -> None:
    manifest_path = write_output_bundle(
        output_dir=tmp_path,
        docs={"interviewer\\star\\project-story-bank.md": "# Story Bank\n"},
        analysis_payload={"project_type": "python-application"},
        prompt_logs={"project_summary.md": "prompt text"},
    )

    assert (tmp_path / "interviewer" / "star" / "project-story-bank.md").exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["documents"] == ["interviewer\\star\\project-story-bank.md"]
