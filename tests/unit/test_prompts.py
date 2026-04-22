from learn_everything.services.prompts import render_prompt


def test_render_prompt_includes_context() -> None:
    prompt = render_prompt(
        template_name="project_summary.md",
        context={"project_name": "sample_repo", "project_type": "python-application"},
    )
    assert "sample_repo" in prompt
    assert "python-application" in prompt


def test_render_prompt_raises_for_missing_context() -> None:
    try:
        render_prompt(
            template_name="project_summary.md",
            context={"project_name": "sample_repo"},
        )
    except ValueError as exc:
        assert "Missing prompt context" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
