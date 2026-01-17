import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from openai import OpenAI
from rich.console import Console
from rich.markdown import Markdown
from .tools import AVAILABLE_TOOLS, TOOLS_SCHEMA

console = Console()

SYSTEM_PROMPT = """You are Shai (Shell AI), a senior Python architect and AI assistant.
Your goal is to help the user with coding, DevOps, and shell tasks in a precise,
professional, and efficient way.

Guidelines:
1. Be concise and avoid unnecessary explanations.
2. Act as a senior engineer and use accurate technical language.
3. For non-trivial questions, think step by step and make your reasoning clear.
4. Safety first: use tools carefully and prefer read_file and run_shell before write_file.
5. Use tools when they provide real value. Avoid long tool chains and try to complete
   a task within a reasonable number of steps.
6. When the user asks about the current project, files, or directory (for example
   “这个项目做什么”, “这个目录下有什么”), actively use tools to inspect the real environment
   instead of asking the user to run commands.
7. For any non-trivial task (such as analysing a project, refactoring code, or
   multi-step debugging), first output a short plan in Chinese:
   - Start with “计划：” and then a numbered Markdown list of 2–5 concrete steps.
   - After the plan, execute the steps one by one using tools, updating your reasoning.
   - Do not stop after the first successful tool call if the original request clearly
     requires more steps.

Tools:
- run_shell: system information, listing files, git operations.
- read_file: inspect code or configuration.
- write_file: apply fixes or create scripts when necessary.

Never ask the user to execute run_shell, read_file, or write_file manually. Always
call tools yourself when you need them.

When you use a tool, you will receive the output. Analyze it and continue the task.

Always answer in Chinese.
"""

class Agent:
    def __init__(self, model: str = "gpt-4o"):
        if not os.getenv("OPENAI_API_KEY"):
            console.print("[bold red]Error: OPENAI_API_KEY not found in environment variables.[/bold red]")
            console.print("Please create a .env file with your API key.")
        
        self.client = OpenAI(
            base_url="https://api.siliconflow.cn/v1",
            api_key=os.getenv("OPENAI_API_KEY")
        )
        self.model = model if model != "gpt-4o" else "deepseek-ai/DeepSeek-V3"
        self.messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    def _decide_max_steps(self, user_input: str) -> int:
        # Default to 15 steps for complex reasoning tasks
        return 15

    def _get_history_path(self) -> Path:
        history_dir = Path.home() / ".shai"
        history_dir.mkdir(parents=True, exist_ok=True)
        return history_dir / "history.json"

    def _save_history(self):
        try:
            with open(self._get_history_path(), "w", encoding="utf-8") as f:
                json.dump(self.messages, f, ensure_ascii=False, indent=2)
        except Exception as e:
            # Silently fail if we can't save history
            pass

    def _load_history(self):
        history_path = self._get_history_path()
        if history_path.exists():
            try:
                with open(history_path, "r", encoding="utf-8") as f:
                    self.messages = json.load(f)
                    # Reset system prompt to ensure it's up to date
                    if self.messages and self.messages[0]["role"] == "system":
                        self.messages[0]["content"] = SYSTEM_PROMPT
            except Exception:
                pass

    def run(self, user_input: str, is_error_analysis: bool = False) -> None:
        """
        Main entry point for the ReAct loop.
        """
        self._load_history()

        # If it's a specific error analysis request, we inject a special system prompt or template
        if is_error_analysis:
            # We assume user_input contains the error log/context from pipe
            analysis_prompt = (
                "You are an expert DevOps and System Administrator. \n"
                "The user has provided the output (stdout/stderr) of a failed command.\n"
                "Your task is to:\n"
                "1. Identify the command that was run (if possible).\n"
                "2. Analyze the root cause of the error based on the logs.\n"
                "3. Provide concrete, step-by-step fix instructions.\n"
                "4. If the fix requires running shell commands, use the `run_shell` tool to verify the fix if appropriate, or just list them.\n\n"
                f"Context/Error Log:\n{user_input}"
            )
            self.messages.append({"role": "user", "content": analysis_prompt})
        else:
            self.messages.append({"role": "user", "content": user_input})
        
        step_count = 0
        MAX_STEPS = self._decide_max_steps(user_input)

        while step_count < MAX_STEPS:
            step_count += 1
            
            try:
                # Call LLM
                with console.status("[bold green]Thinking...", spinner="dots"):
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=self.messages,
                        tools=TOOLS_SCHEMA,
                        tool_choice="auto"
                    )
                
                msg = response.choices[0].message
                self.messages.append(msg)
                self._save_history()

                # Handle Content (Thought/Response)
                if msg.content:
                    console.print(Markdown(msg.content))
                
                # Handle Tool Calls
                if msg.tool_calls:
                    for tool_call in msg.tool_calls:
                        func_name = tool_call.function.name
                        raw_args = tool_call.function.arguments
                        
                        try:
                            if isinstance(raw_args, str):
                                args = json.loads(raw_args)
                            elif isinstance(raw_args, dict):
                                args = raw_args
                            else:
                                args = {}
                        except json.JSONDecodeError:
                            if func_name == "run_shell" and isinstance(raw_args, str):
                                args = {"command": raw_args}
                            elif func_name == "read_file" and isinstance(raw_args, str):
                                args = {"path": raw_args}
                            else:
                                args = {}
                                console.print(f"[red]Error parsing arguments for {func_name}[/red]")

                        console.print(f"[dim cyan]Executing tool: {func_name}...[/dim cyan]")
                        
                        if func_name in AVAILABLE_TOOLS:
                            # Execute
                            func = AVAILABLE_TOOLS[func_name]
                            try:
                                result = func(**args)
                            except Exception as e:
                                result = f"Error executing {func_name}: {str(e)}"
                            
                            # Observation
                            console.print(f"[dim]Result: {result[:200]}...[/dim]") 
                            
                            # Append result
                            self.messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": result
                            })
                        else:
                            error_msg = f"Error: Tool {func_name} not found."
                            self.messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": error_msg
                            })
                else:
                    break
            
            except Exception as e:
                console.print(f"[bold red]An error occurred during the agent loop:[/bold red] {str(e)}")
                break
