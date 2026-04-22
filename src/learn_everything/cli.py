import json
from pathlib import Path
from typing import Annotated

import typer

from learn_everything.config import load_settings
from learn_everything.orchestrator import run_generation

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def _root() -> None:
    pass


@app.command()
def generate(
    source: Annotated[str | None, typer.Argument()] = None,
    output: Annotated[Path | None, typer.Option("--output")] = None,
    provider: Annotated[str | None, typer.Option("--provider")] = None,
    model: Annotated[str | None, typer.Option("--model")] = None,
    language: Annotated[str | None, typer.Option("--language")] = None,
    max_files: Annotated[int | None, typer.Option("--max-files")] = None,
    resume: Annotated[bool, typer.Option("--resume")] = False,
    verbose: Annotated[bool, typer.Option("--verbose")] = False,
) -> None:
    if source is None:
        typer.echo("Missing argument 'SOURCE'")
        raise typer.Exit(code=2)

    settings = load_settings(
        output_dir=output,
        provider=provider,
        model=model,
        language=language,
        max_files=max_files,
        resume=resume,
        verbose=verbose,
    )
    manifest_path = run_generation(source, settings)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") == "partial":
        typer.echo(f"Generation incomplete: partial manifest written to {manifest_path}")
        raise typer.Exit(code=1)
    typer.echo(f"Generated docs: {manifest_path}")


def main() -> None:
    app()
