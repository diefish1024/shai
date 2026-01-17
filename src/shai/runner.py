import os
import subprocess
import sys
import tempfile
from pathlib import Path

from rich.console import Console

from .agent import Agent


console = Console()


def _get_log_path() -> Path:
    env_path = os.getenv("SHAI_LOG_FILE")
    if env_path:
        return Path(env_path).expanduser().resolve()
    return Path(tempfile.gettempdir()) / "shai-last-command.log"


def _analyze_log(log_path: Path) -> None:
    if not log_path.exists():
        console.print(f"[yellow]No log file found at {log_path}[/yellow]")
        sys.exit(1)

    content = log_path.read_text(encoding="utf-8")
    if not content.strip():
        console.print(f"[yellow]Log file at {log_path} is empty.[/yellow]")
        sys.exit(1)

    agent = Agent()
    agent.run(content, is_error_analysis=True)


def shai_run() -> None:
    if len(sys.argv) < 2:
        console.print("[yellow]Usage: shai-run <command> [args...][/yellow]")
        sys.exit(1)

    command_str = " ".join(sys.argv[1:])
    console.print(f"[cyan]>>> Running: {command_str}[/cyan]")

    log_path = _get_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        command_str,
        shell=True,
        text=True,
        capture_output=True,
    )

    with log_path.open("w", encoding="utf-8") as f:
        f.write(f"COMMAND_RUN: {command_str}\n")
        f.write("-" * 40 + "\n")
        f.write("STDOUT:\n")
        f.write(result.stdout or "")
        f.write("\n")
        if result.stderr:
            f.write("\nSTDERR:\n")
            f.write(result.stderr)
            f.write("\n")
        f.write(f"\nEXIT_CODE:\n{result.returncode}\n")

    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)

    if result.returncode != 0:
        console.print(f"\n[red]Command failed with exit code {result.returncode}[/red]")
        console.print("[green]Analyzing error with Shai...[/green]\n")
        _analyze_log(log_path)

    sys.exit(result.returncode)


def shai_fix() -> None:
    log_path = _get_log_path()
    _analyze_log(log_path)

