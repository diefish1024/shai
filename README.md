# Shai (Shell AI)

Shai is a CLI-based AI assistant focused on coding, DevOps, and shell workflows. It uses a ReAct-style loop to reason about your tasks, call tools (shell, file IO), and keep context between runs.

## Installation

Shai is packaged as a standard Python project.

```bash
pip install .
```

Requirements:

- Python 3.10+
- `typer`
- `rich`
- `openai`
- `python-dotenv`

These dependencies are installed automatically when you run `pip install .`.

## Configuration

Shai uses the OpenAI-compatible SDK configured to talk to SiliconFlow.

1. Create a `.env` file in the project root.
2. Add your API key:

   ```bash
   echo OPENAI_API_KEY=your_siliconflow_api_key_here > .env
   ```

At runtime, the key is read from the `OPENAI_API_KEY` environment variable. You can also export it directly without a `.env` file.

```bash
export OPENAI_API_KEY=your_siliconflow_api_key_here
```

## CLI Usage

After installation, the `shai` command is available on your PATH.

### Interactive Mode

```bash
shai
```

This starts an interactive REPL:

- Type questions or tasks.
- Type `exit` or `quit` to leave.

### One-off Command

```bash
shai "List all Python files in src/shai and explain what they do."
```

Shai will process the prompt as a single turn and exit.

### Pipe Support

You can pipe content into Shai and provide an additional instruction:

```bash
cat src/shai/agent.py | shai "Refactor this code to be more efficient."
```

Shai will treat the piped content as context and the argument as the task description.

## Error Analysis Workflow

Shai provides a built-in workflow for analyzing failing shell commands.

Two additional console scripts are installed:

- `shai-run`
- `shai-fix`

### `shai-run`

Wrap any command with `shai-run`:

```bash
shai-run git push origin main
```

Behavior:

- Executes the command.
- Mirrors `stdout` and `stderr` back to your terminal.
- Writes a structured log to a temporary file (by default, under your system temp directory or the path in `SHAI_LOG_FILE`).
- If the command fails (non-zero exit code), it automatically invokes Shai in error-analysis mode on the recorded log.

This makes it easy to run a command once and immediately see a structured explanation of why it failed and how to fix it.

### `shai-fix`

If you want to re-run the analysis without re-running the original command, use:

```bash
shai-fix
```

This reads the latest log file and asks Shai to analyze the error again. You can customize the log location by setting the `SHAI_LOG_FILE` environment variable.

## Features

- **ReAct loop**: Shai reasons step-by-step and calls tools when needed.
- **Tools**:
  - `run_shell` for shell commands.
  - `read_file` for reading files.
  - `write_file` for writing or creating files.
- **Safety**:
  - Asks for confirmation before executing high-risk shell commands.
  - Asks for confirmation before overwriting files.
- **History**:
  - Conversation history is persisted under `~/.shai/history.json` so context is preserved across runs.

## Development Notes

- CLI entry point: [main.py](file:///d:/My%20Projects/shai/src/shai/main.py)
- Core agent and ReAct loop: [agent.py](file:///d:/My%20Projects/shai/src/shai/agent.py)
- Tool implementations: [tools.py](file:///d:/My%20Projects/shai/src/shai/tools.py)
- `shai-run` / `shai-fix` entry points: [runner.py](file:///d:/My%20Projects/shai/src/shai/runner.py)
