import subprocess
import os
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from rich.console import Console
from rich.prompt import Confirm
from rich.panel import Panel

console = Console()


def _is_probably_safe_shell_command(command: str) -> bool:
    lower = command.strip().lower()
    # Common read-only commands
    readonly_prefixes = ["ls", "dir", "cat", "type", "pwd", "echo", "stat"]
    if any(lower == p or lower.startswith(p + " ") for p in readonly_prefixes):
        return True

    dangerous_tokens = [
        " rm ", " rm-", " del ", " rmdir", " mv ", " cp ",
        " chmod", " chown", " format", " mkfs", " shutdown",
        " reboot", " git push", " git reset", " git clean",
        " docker rm", " docker rmi",
    ]
    for token in dangerous_tokens:
        if token in " " + lower + " ":
            return False

    # Default to safe if no obvious dangerous patterns
    return True


def _confirm_action(action_description: str, command_or_content: str) -> bool:
    if not sys.stdin.isatty():
        if action_description == "EXECUTE SHELL COMMAND" and _is_probably_safe_shell_command(command_or_content):
            return True
        return False

    console.print(Panel(command_or_content, title=f"[bold red]⚠️  CONFIRM {action_description}[/bold red]", border_style="red"))
    return Confirm.ask("Do you want to proceed?", default=False)


def _normalize_command(command: str) -> str:
    if os.name == "nt":
        stripped = command.strip()
        if stripped == "ls":
            return "dir"
        if stripped.startswith("ls "):
            parts = stripped.split()
            args = [p for p in parts[1:] if not p.startswith("-")]
            if args:
                return "dir " + " ".join(args)
            return "dir"
    return command


def run_shell(command: str) -> str:
    """
    Execute a shell command and return the stdout and stderr.
    This tool allows you to run terminal commands.
    """
    command = _normalize_command(command)

    # Safety check
    if not _confirm_action("EXECUTE SHELL COMMAND", command):
        return "Action cancelled by user."

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            check=False,
            stdin=subprocess.DEVNULL,
        )

        output = f"EXIT_CODE:\n{result.returncode}\n\nSTDOUT:\n{result.stdout}\n"
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}\n"
        
        return output
    except Exception as e:
        return f"Error executing command: {str(e)}"

def read_file(path: str) -> str:
    """
    Read the content of a file at the given path.
    """
    try:
        file_path = Path(path).resolve()
        if not file_path.exists():
            return f"Error: File not found at {path}"
        
        return file_path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {str(e)}"

def write_file(path: str, content: str) -> str:
    """
    Write content to a file at the given path. 
    Overwrites the file if it exists.
    """
    # Safety check
    if not _confirm_action(f"WRITE TO FILE: {path}", content[:500] + ("..." if len(content) > 500 else "")):
        return "Action cancelled by user."

    try:
        file_path = Path(path).resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"

# Schema definitions for OpenAI
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "run_shell",
            "description": "Execute a shell command and return the output (stdout and stderr). Use this for listing files, running scripts, or system operations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute."
                    }
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the full content of a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The absolute or relative path to the file."
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file. This overwrites existing files. Ensure directories exist or they will be created.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The path where the file should be written."
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file."
                    }
                },
                "required": ["path", "content"]
            }
        }
    }
]

# Map tool names to functions for easy execution
AVAILABLE_TOOLS = {
    "run_shell": run_shell,
    "read_file": read_file,
    "write_file": write_file
}
