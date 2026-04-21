from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def _root() -> None:
    pass


@app.command()
def generate(source: Annotated[Path | None, typer.Argument()] = None) -> None:
    if source is None:
        typer.echo("Missing argument 'SOURCE'")
        raise typer.Exit(code=2)

    typer.echo(f"generate:{source}")


def main() -> None:
    app()
