"""Transpiler CLI entry-point.

Usage examples::

    poetry run transpile agent-spec.json --output-dir runtime/generated
    poetry run transpile agent-spec.json  # writes to runtime/generated/ by default
"""

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from transpiler.app.application.transpiler import AgentTranspiler, TranspilerError

app = typer.Typer(
    name="transpile",
    help="Convert a JSON AgentSpecification into a runnable Python ADK agent module.",
    add_completion=False,
)
console = Console()
_DEFAULT_OUTPUT = Path("runtime/generated")


@app.command()
def transpile(
    spec_file: Path = typer.Argument(
        ...,
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
        help="Path to the JSON agent specification file.",
    ),
    output_dir: Path = typer.Option(
        _DEFAULT_OUTPUT,
        "--output-dir",
        "-o",
        help="Directory where the generated Python module will be written.",
    ),
    show_source: bool = typer.Option(
        False,
        "--show-source",
        "-s",
        help="Print the generated source code to stdout after transpiling.",
    ),
) -> None:
    """Transpile *spec_file* into a Python ADK agent module."""
    transpiler = AgentTranspiler()
    try:
        module = transpiler.transpile_file(spec_file, output_dir)
    except TranspilerError as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    console.print(
        Panel(
            f"[green]✓[/green] Generated [bold]{module.output_path}[/bold]\n"
            f"  Spec : [cyan]{module.spec_name}[/cyan]\n"
            f"  Tools: [cyan]{module.tool_count}[/cyan]",
            title="Transpiler",
            border_style="green",
        )
    )

    if show_source:
        syntax = Syntax(module.source_code, "python", theme="monokai", line_numbers=True)
        console.print(syntax)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
