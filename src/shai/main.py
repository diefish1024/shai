import sys
import typer
from rich.console import Console
from rich.prompt import Prompt
from dotenv import load_dotenv

try:
    from shai.agent import Agent
except ImportError:
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), "../"))
    from shai.agent import Agent

# Load environment variables
load_dotenv()

app = typer.Typer()
console = Console()

@app.command()
def main(
    prompt: str = typer.Argument(None, help="The prompt for the agent. If not provided, enters interactive mode."),
    model: str = typer.Option("deepseek-ai/DeepSeek-V3", help="The model to use (default: deepseek-ai/DeepSeek-V3)."),
    analyze_error: bool = typer.Option(False, "--analyze-error", help="Treat input as error logs and provide a fix.")
):
    """
    Shai (Shell AI) - A CLI-based AI Agent for your terminal.
    """
    agent = Agent(model=model)
    
    # Check for piped input
    stdin_content = None
    if not sys.stdin.isatty():
        try:
            # This blocks until EOF. Standard usage: `cat file | shai`
            stdin_content = sys.stdin.read().strip()
        except Exception as e:
            pass

    if analyze_error:
        # Error Analysis Mode
        if not stdin_content and not prompt:
            console.print("[red]Error: --analyze-error requires input via pipe or argument.[/red]")
            return

        # Combine prompt and stdin if both exist, otherwise use whichever is available
        error_context = ""
        if stdin_content:
            error_context += f"{stdin_content}\n"
        if prompt:
            error_context += f"{prompt}\n"
            
        agent.run(error_context, is_error_analysis=True)
        return

    if prompt:
        # One-off execution mode
        full_prompt = prompt
        if stdin_content:
            console.print("[dim]Using piped input as context.[/dim]")
            full_prompt = f"Context from Pipe:\n{stdin_content}\n\nTask:\n{prompt}"
        
        agent.run(full_prompt)
    
    else:
        # Interactive Mode
        console.print("[bold cyan]🤖 Shai (Shell AI) - Interactive Mode[/bold cyan]")
        console.print("[dim]Type 'exit' or 'quit' to leave.[/dim]")
        
        first_turn = True
        
        while True:
            try:
                if first_turn and stdin_content:
                    console.print("[dim]Context loaded from pipe. What would you like to do with it?[/dim]")
                    user_input = Prompt.ask("[bold green]>[/bold green]")
                    
                    if user_input.lower() in ("exit", "quit"):
                        break
                        
                    full_input = f"Context from Pipe:\n{stdin_content}\n\nUser Input:\n{user_input}"
                    agent.run(full_input)
                    first_turn = False
                    continue

                user_input = Prompt.ask("[bold green]>[/bold green]")
                
                if user_input.lower() in ("exit", "quit"):
                    console.print("Goodbye!")
                    break
                
                if not user_input.strip():
                    continue
                    
                agent.run(user_input)
                first_turn = False
                
            except KeyboardInterrupt:
                console.print("\nExiting...")
                break
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")

if __name__ == "__main__":
    app()
