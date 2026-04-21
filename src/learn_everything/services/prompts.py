from importlib.resources import files


def render_prompt(template_name: str, context: dict[str, object]) -> str:
    template = (
        files("learn_everything.prompts")
        .joinpath(template_name)
        .read_text(encoding="utf-8")
    )
    rendered = template
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{ {key} }}}}", str(value))
    return rendered
