"""CLI runtime entrypoint — interactive AI medical exam scheduling.

Usage (interactive menu)::

    poetry run python -m runtime.cli.app.main

Usage (direct / automation)::

    poetry run python -m runtime.cli.app.main \\
                     --spec data/fixtures/agent-spec.json \\
                     --image data/samples/order.png
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
import warnings
from pathlib import Path
from typing import Optional

# ── Silence noisy third-party warnings before heavy imports ────────────────
warnings.filterwarnings("ignore")

import httpx
import typer
from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from shared.logging import configure_logging, get_logger

configure_logging(service="cli")

# Mute ADK / authlib / aiplatform loggers after configure_logging runs
for _lib in ("google.adk", "google.cloud", "authlib", "urllib3", "httpcore"):
    logging.getLogger(_lib).setLevel(logging.ERROR)

# Keep reference to real stdout so our Rich console survives any redirects
_REAL_STDOUT = sys.__stdout__

_GENERATED_DIR = Path(os.getenv("GENERATED_DIR", "runtime/generated"))
_SPECS_DIR = Path(os.getenv("SPECS_DIR", "data/fixtures"))
_SCHEDULING_URL = os.getenv("SCHEDULING_API_URL", "http://localhost:8003")
_DEFAULT_OUTPUT = _GENERATED_DIR

console = Console(file=_REAL_STDOUT, highlight=False)
logger = get_logger(__name__)

app = typer.Typer(
    name="verity",
    help="Desafio Verity — AI-Powered Medical Exam Scheduling",
    add_completion=False,
    rich_markup_mode="rich",
)


# ── Helpers ────────────────────────────────────────────────────────────────

def _run_agent_quiet(module_path: Path, prompt: str) -> str:
    """Run the agent whilst swallowing all third-party stdout/stderr noise."""
    from runtime.cli.app.runner import AgentRunnerError, run_agent  # lazy import

    buf = open(os.devnull, "w")
    old_out, old_err = sys.stdout, sys.stderr
    try:
        sys.stdout = buf
        sys.stderr = buf
        return run_agent(module_path, prompt)
    finally:
        sys.stdout = old_out
        sys.stderr = old_err
        buf.close()


def _parse_exam_codes(text: str) -> list[dict]:
    match = re.search(r"\[.*?\]", text, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group())
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
    return []


def _schedule_exams(codes: list[str]) -> dict:
    with httpx.Client(timeout=30) as client:
        resp = client.post(f"{_SCHEDULING_URL}/schedule", json={"exam_codes": codes})
        resp.raise_for_status()
        return resp.json()


def _list_files(directory: Path, suffix: str) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(directory.glob(f"*{suffix}"))


# ── UI helpers ─────────────────────────────────────────────────────────────

def _print_banner() -> None:
    banner = Text.assemble(
        ("\n", ""),
        ("D  E  S  A  F  I  O", "bold cyan"),
        ("   ·   ", "dim white"),
        ("V  E  R  I  T  Y", "bold cyan"),
        ("\n\n", ""),
        ("  AI-Powered Medical Exam Scheduling  ", "dim white"),
        ("\n", ""),
    )
    console.print(
        Panel(
            Align.center(banner, vertical="middle"),
            border_style="cyan",
            padding=(1, 4),
            width=70,
        )
    )
    console.print()


def _step(n: int, label: str) -> None:
    console.print(Rule(f"[bold yellow] {n}. {label} [/bold yellow]", style="yellow dim"))


def _pick_from_list(items: list[Path], label: str, default_idx: int = 1) -> Path | None:
    """Show a numbered list and return the chosen path, or None to cancel."""
    if not items:
        return None
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    table.add_column("N", style="bold cyan", justify="right")
    table.add_column("File", style="white")
    for i, p in enumerate(items, 1):
        table.add_row(f"[{i}]", p.name)
    console.print(table)

    raw = Prompt.ask(
        f"  [bold]Escolha o {label}[/bold] [dim](1-{len(items)}, ou cole o caminho completo)[/dim]",
        default=str(default_idx),
        console=console,
    ).strip()

    # Direct path input
    candidate = Path(raw)
    if candidate.exists():
        return candidate

    # Numeric choice
    try:
        idx = int(raw) - 1
        if 0 <= idx < len(items):
            return items[idx]
    except ValueError:
        pass

    console.print("  [red]Opção inválida.[/red]")
    return None


# ── Core workflows ─────────────────────────────────────────────────────────

def _do_transpile(
    spec: Path | None = None,
    output_dir: Path = _DEFAULT_OUTPUT,
) -> Path | None:
    """Transpile a spec file. Returns the output .py path or None on failure."""
    _step(1, "Transpilar spec de agente")

    if spec is None:
        specs = _list_files(_SPECS_DIR, ".json")
        if specs:
            console.print(f"  [dim]Specs disponíveis em[/dim] [bold]{_SPECS_DIR}[/bold]:\n")
            spec = _pick_from_list(specs, "spec")
        if spec is None:
            raw = Prompt.ask("  [bold]Caminho do arquivo spec[/bold]", console=console).strip()
            spec = Path(raw)

    if not spec.exists():
        console.print(f"  [bold red]✗[/bold red] Arquivo não encontrado: {spec}")
        return None

    from transpiler.app.application.transpiler import AgentTranspiler, TranspilerError

    try:
        transpiler = AgentTranspiler()
        meta = transpiler.transpile_file(spec, output_dir)
        console.print(
            f"\n  [green]✓[/green] [dim]{spec}[/dim] → [bold cyan]{meta.output_path}[/bold cyan]"
        )
        logger.info("transpile_ok", output=str(meta.output_path))
        return meta.output_path
    except TranspilerError as exc:
        console.print(f"  [bold red]✗ Transpile error:[/bold red] {exc}")
        logger.error("transpile_error", error=str(exc))
        return None


def _do_scan(module_path: Path | None = None, image: Path | None = None) -> None:
    """Run OCR → RAG → Schedule pipeline."""
    from runtime.cli.app.runner import AgentRunnerError  # lazy import

    # ── Pick agent ─────────────────────────────────────────────────────────
    _step(2, "Selecionar agente transpilado")

    if module_path is None:
        agents = _list_files(_GENERATED_DIR, ".py")
        if agents:
            console.print(f"  [dim]Agentes disponíveis em[/dim] [bold]{_GENERATED_DIR}[/bold]:\n")
            module_path = _pick_from_list(agents, "agente")
        if module_path is None:
            raw = Prompt.ask("  [bold]Caminho do módulo .py[/bold]", console=console).strip()
            module_path = Path(raw)

    if not module_path.exists():
        console.print(f"  [bold red]✗[/bold red] Módulo não encontrado: {module_path}")
        return

    console.print(f"  [green]✓[/green] Usando: [bold cyan]{module_path}[/bold cyan]\n")

    # ── Pick image ─────────────────────────────────────────────────────────
    _step(3, "Selecionar documento / imagem")

    if image is None:
        samples = _list_files(Path("data/samples"), "")
        if samples:
            console.print("  [dim]Imagens disponíveis em[/dim] [bold]data/samples[/bold]:\n")
            image = _pick_from_list(samples, "imagem")
        if image is None:
            raw = Prompt.ask(
                "  [bold]Caminho da imagem[/bold] [dim](cole com Ctrl+Shift+V ou digite)[/dim]",
                console=console,
            ).strip()
            image = Path(raw)

    if not image.exists():
        console.print(f"  [bold red]✗[/bold red] Imagem não encontrada: {image}")
        return

    console.print(f"  [green]✓[/green] Imagem: [bold cyan]{image}[/bold cyan]\n")

    # ── Run agent ──────────────────────────────────────────────────────────
    _step(4, "Executar agente  (OCR → RAG)")

    prompt = (
        f"Process the medical document at: {image}\n"
        "Extract all exam names, look up their codes via RAG, "
        'and return a JSON list: [{"name": "...", "code": "..."}]'
    )

    result: str
    try:
        with console.status(
            "[bold cyan]  Analisando documento com o agente AI…[/bold cyan]",
            spinner="dots",
        ):
            result = _run_agent_quiet(module_path, prompt)
    except Exception as exc:  # AgentRunnerError bubbles through quiet wrapper
        console.print(f"\n  [bold red]✗ Erro no agente:[/bold red] {exc}")
        logger.error("agent_error", error=str(exc))
        return

    console.print(
        Panel(
            result,
            title="[bold cyan]Resposta do Agente[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
    )
    logger.info("agent_run_complete")

    # ── Schedule ───────────────────────────────────────────────────────────
    _step(5, "Agendar exames")

    exams = _parse_exam_codes(result)
    if not exams:
        console.print(
            "  [yellow]⚠  Nenhum código de exame encontrado — agendamento cancelado.[/yellow]"
        )
        return

    codes = [e.get("code", e.get("name", "UNKNOWN")) for e in exams if e]
    console.print(
        f"  [dim]Enviando [bold]{len(codes)}[/bold] exame(s) para a API de agendamento…[/dim]\n"
    )

    try:
        schedule = _schedule_exams(codes)
    except httpx.HTTPError as exc:
        console.print(f"  [bold red]✗ Erro na API de agendamento:[/bold red] {exc}")
        logger.error("scheduling_error", error=str(exc))
        return

    table = Table(
        title="[bold green]Confirmação de Agendamento[/bold green]",
        box=box.ROUNDED,
        border_style="green",
        header_style="bold white on dark_green",
        show_lines=True,
    )
    table.add_column("Exame", style="white", min_width=22)
    table.add_column("Código", style="bold cyan", min_width=10)
    table.add_column("Nº Confirmação", style="bold", min_width=24)
    table.add_column("Status", min_width=12)

    exam_map = {e.get("code"): e.get("name", "-") for e in exams}
    for exam in schedule.get("exams", []):
        code = exam.get("code", "-")
        status = exam.get("status", "-")
        status_rich = (
            f"[green]{status}[/green]" if status == "confirmed" else f"[yellow]{status}[/yellow]"
        )
        table.add_row(exam_map.get(code, "-"), code, exam.get("confirmation_number", "-"), status_rich)

    console.print(table)
    console.print()
    console.print(
        Panel(
            f"[bold green]✓[/bold green]  ID de agendamento: "
            f"[bold cyan]{schedule.get('scheduling_id', '-')}[/bold cyan]",
            border_style="green",
            padding=(0, 2),
        )
    )
    logger.info("scheduling_complete", scheduling_id=schedule.get("scheduling_id"))


# ── Interactive menu ───────────────────────────────────────────────────────

def _main_menu() -> None:
    _print_banner()

    while True:
        console.print(
            Panel(
                Text.assemble(
                    ("  [1]", "bold cyan"),
                    ("  Transpilar spec de agente\n", "white"),
                    ("  [2]", "bold cyan"),
                    ("  Escanear documento médico\n", "white"),
                    ("  [3]", "bold cyan"),
                    ("  Sair", "white"),
                ),
                title="[bold white]O QUE DESEJA FAZER?[/bold white]",
                border_style="cyan",
                padding=(1, 2),
                width=50,
            )
        )

        choice = Prompt.ask(
            "  [bold]Escolha[/bold]",
            choices=["1", "2", "3"],
            default="1",
            console=console,
        )
        console.print()

        if choice == "1":
            _do_transpile()
        elif choice == "2":
            _do_scan()
        elif choice == "3":
            console.print("  [dim]Até logo![/dim]\n")
            raise typer.Exit()

        console.print()


# ── Typer command ──────────────────────────────────────────────────────────

@app.command()
def run(
    spec: Optional[Path] = typer.Option(
        None,
        "--spec",
        "-s",
        help="[Automação] Caminho do spec JSON. Omita para usar o menu interativo.",
    ),
    image: Optional[Path] = typer.Option(
        None,
        "--image",
        "-i",
        help="[Automação] Caminho da imagem. Omita para usar o menu interativo.",
    ),
    output_dir: Path = typer.Option(
        _DEFAULT_OUTPUT,
        "--output-dir",
        "-o",
        help="Diretório de saída para o módulo transpilado.",
    ),
) -> None:
    """Menu interativo ou execução direta (quando --spec e --image são informados)."""
    if spec is not None and image is not None:
        # ── Direct / automation mode ───────────────────────────────────────
        _print_banner()
        module_path = _do_transpile(spec=spec, output_dir=output_dir)
        if module_path is None:
            raise typer.Exit(code=1)
        console.print()
        _do_scan(module_path=module_path, image=image)
    else:
        # ── Interactive mode ───────────────────────────────────────────────
        _main_menu()


def main() -> None:
    app()


if __name__ == "__main__":
    main()
