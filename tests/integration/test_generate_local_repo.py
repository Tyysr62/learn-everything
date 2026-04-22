import json
from pathlib import Path
import shutil

from learn_everything.config import Settings
from learn_everything.orchestrator import run_generation
from learn_everything.services.generator import GenerationService


def test_run_generation_builds_docs_for_local_sample_repo(tmp_path: Path) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"
    output_dir = tmp_path / "generated"

    first_manifest_path = run_generation(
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

    assert first_manifest_path == output_dir / ".learn-everything" / "manifest.json"
    manifest = json.loads(first_manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "ok"
    assert manifest["resume_used"] is False
    assert manifest["failures"] == []
    assert ".docs/00-overview.md" in manifest["documents"]
    assert "interviewer/star/project-story-bank.md" in manifest["documents"]
    assert ".learn-everything/prompts/project_summary.md" in manifest["prompt_logs"]
    assert ".learn-everything/prompts/star_story.md" in manifest["prompt_logs"]
    assert any(path.startswith(".learn-everything/prompts/modules/") for path in manifest["prompt_logs"])
    assert any(path.startswith(".learn-everything/prompts/interviews/") for path in manifest["prompt_logs"])

    resumed_manifest_path = run_generation(
        str(sample_repo),
        Settings(
            provider="fake",
            model="fake-model",
            language="en",
            output_dir=output_dir,
            max_files=50,
            resume=True,
            verbose=False,
        ),
    )

    assert resumed_manifest_path == first_manifest_path
    resumed_manifest = json.loads(resumed_manifest_path.read_text(encoding="utf-8"))
    assert resumed_manifest["status"] == "ok"
    assert resumed_manifest["resume_used"] is True
    assert resumed_manifest["failures"] == []
    assert resumed_manifest["documents"] == manifest["documents"]

    analysis = json.loads((output_dir / ".learn-everything" / "analysis.json").read_text(encoding="utf-8"))
    assert analysis["project_summary"]["root_name"] == "sample_repo"
    assert analysis["source"]["kind"] == "local"
    assert (output_dir / ".docs" / "00-overview.md").read_text(encoding="utf-8").startswith("# Fake Generated")
    assert (
        output_dir / "interviewer" / "star" / "project-story-bank.md"
    ).read_text(encoding="utf-8").startswith("# Fake Generated")


def test_run_generation_resume_reuses_existing_bundle(tmp_path: Path, monkeypatch) -> None:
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

    overview_path = output_dir / ".docs" / "00-overview.md"
    overview_path.write_text("manually preserved content\n", encoding="utf-8")

    def _fail_if_called(*args, **kwargs):
        raise AssertionError("GenerationService.generate should not run during resume")

    monkeypatch.setattr("learn_everything.orchestrator.GenerationService.generate", _fail_if_called)

    resumed_manifest_path = run_generation(
        str(sample_repo),
        Settings(
            provider="fake",
            model="fake-model",
            language="en",
            output_dir=output_dir,
            max_files=50,
            resume=True,
            verbose=False,
        ),
    )

    assert resumed_manifest_path == manifest_path
    assert overview_path.read_text(encoding="utf-8") == "manually preserved content\n"
    resumed_manifest = json.loads(resumed_manifest_path.read_text(encoding="utf-8"))
    assert resumed_manifest["resume_used"] is True
    assert resumed_manifest["failures"] == []


def test_run_generation_writes_partial_manifest_when_generation_fails(
    tmp_path: Path, monkeypatch
) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"
    output_dir = tmp_path / "generated"

    def _raise_generation_error(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr("learn_everything.orchestrator.GenerationService.generate", _raise_generation_error)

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

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "partial"
    assert manifest["resume_used"] is False
    assert manifest["failures"]
    assert manifest["failures"][0]["stage"] == "document_generation"
    assert manifest["failures"][0]["type"] == "RuntimeError"
    assert manifest["failures"][0]["error"] == "boom"
    assert (output_dir / ".learn-everything" / "analysis.json").exists()


def test_run_generation_resume_regenerates_after_partial_manifest(tmp_path: Path, monkeypatch) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"
    output_dir = tmp_path / "generated"
    original_generate = GenerationService.generate
    calls = {"count": 0}

    def _fail_once(self, pack):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("boom")
        return original_generate(self, pack)

    monkeypatch.setattr("learn_everything.orchestrator.GenerationService.generate", _fail_once)

    first_manifest_path = run_generation(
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
    first_manifest = json.loads(first_manifest_path.read_text(encoding="utf-8"))
    assert first_manifest["status"] == "partial"
    assert first_manifest["resume_used"] is False

    resumed_manifest_path = run_generation(
        str(sample_repo),
        Settings(
            provider="fake",
            model="fake-model",
            language="en",
            output_dir=output_dir,
            max_files=50,
            resume=True,
            verbose=False,
        ),
    )

    resumed_manifest = json.loads(resumed_manifest_path.read_text(encoding="utf-8"))
    assert resumed_manifest["status"] == "ok"
    assert resumed_manifest["resume_used"] is False
    assert resumed_manifest["failures"] == []
    assert calls["count"] == 2


def test_run_generation_resume_rejects_manifest_for_different_source(tmp_path: Path) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"
    repo_a = tmp_path / "repo-a"
    repo_b = tmp_path / "repo-b"
    output_dir = tmp_path / "generated"
    shutil.copytree(sample_repo, repo_a)
    shutil.copytree(sample_repo, repo_b)

    run_generation(
        str(repo_a),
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

    resumed_manifest_path = run_generation(
        str(repo_b),
        Settings(
            provider="fake",
            model="fake-model",
            language="en",
            output_dir=output_dir,
            max_files=50,
            resume=True,
            verbose=False,
        ),
    )

    resumed_manifest = json.loads(resumed_manifest_path.read_text(encoding="utf-8"))
    analysis = json.loads((output_dir / ".learn-everything" / "analysis.json").read_text(encoding="utf-8"))
    assert resumed_manifest["status"] == "ok"
    assert resumed_manifest["resume_used"] is False
    assert analysis["project_summary"]["root_name"] == "repo-b"
    assert analysis["source"]["local_path"] == repo_b.resolve().as_posix()


def test_run_generation_resume_rejects_unsupported_provider(tmp_path: Path) -> None:
    sample_repo = Path(__file__).resolve().parents[1] / "fixtures" / "sample_repo"
    output_dir = tmp_path / "generated"

    run_generation(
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

    try:
        run_generation(
            str(sample_repo),
            Settings(
                provider="bogus",
                model="fake-model",
                language="en",
                output_dir=output_dir,
                max_files=50,
                resume=True,
                verbose=False,
            ),
        )
    except ValueError as exc:
        assert "Unsupported provider" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unsupported provider in resume mode")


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
