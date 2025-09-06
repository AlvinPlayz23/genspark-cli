import os
import json
import subprocess
from typing import Optional, List
import typer
from rich.console import Console
from rich.prompt import Confirm
from rich.panel import Panel
from .providers.base import ProviderConfig, ProviderFactory
from .context.collector import collect_project_context
from .tools.edits import plan_and_apply_edits

app = typer.Typer(add_completion=False)
console = Console()


def load_provider(provider: Optional[str] = None):
    cfg = ProviderConfig.from_env(provider)
    return ProviderFactory.create(cfg)


@app.command()
def chat(
    prompt: str = typer.Argument(..., help="Your instruction/question for the AI."),
    provider: Optional[str] = typer.Option(None, help="Provider key, e.g., openai, openrouter"),
    files: List[str] = typer.Option([], help="Extra files or globs to include in context."),
    max_chars: int = typer.Option(20000, help="Max characters of context to include."),
):
    """Chat with the model using codebase-aware context."""
    model = load_provider(provider)
    ctx = collect_project_context(files, max_chars=max_chars)
    messages = [
        {"role": "system", "content": "You are an expert AI coding assistant. Be precise and propose diffs when editing."},
        {"role": "user", "content": f"Context:\n{ctx}\n\nTask:\n{prompt}"},
    ]
    console.print(Panel.fit("Sending prompt to provider..."))
    resp = model.chat(messages)
    console.print(resp)


@app.command()
def edit(
    prompt: str = typer.Argument(..., help="Describe the change you want. The AI will propose a diff."),
    provider: Optional[str] = typer.Option(None, help="Provider key"),
    apply: bool = typer.Option(False, help="Apply changes without confirmation."),
    dry_run: bool = typer.Option(False, help="Only show proposed diffs; do not apply."),
    files: List[str] = typer.Option([], help="Restrict to these files/globs."),
    max_chars: int = typer.Option(20000, help="Max context size."),
):
    model = load_provider(provider)
    ctx = collect_project_context(files, max_chars=max_chars)
    result = plan_and_apply_edits(model, prompt, ctx, auto_apply=apply, dry_run=dry_run)
    if result and result.get("applied"):
        console.print("Changes applied.")


@app.command()
def run(
    cmd: List[str] = typer.Argument(..., help="Command to run locally"),
    approve: bool = typer.Option(True, help="Require confirmation before executing"),
):
    """Run shell commands safely with optional confirmation."""
    command_str = " ".join(cmd)
    if approve and not Confirm.ask(f"Run command: [bold]{command_str}[/bold]?"):
        raise typer.Exit(code=1)
    proc = subprocess.run(command_str, shell=True, capture_output=True, text=True)
    console.print(Panel.fit(f"Exit {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"))
    raise typer.Exit(proc.returncode)


@app.command()
def commit(
    message: str = typer.Argument(..., help="Commit message"),
    add_all: bool = typer.Option(True, help="git add -A before commit"),
):
    if add_all:
        subprocess.run("git add -A", shell=True, check=False)
    proc = subprocess.run(f"git commit -m \"{message}\"", shell=True)
    raise typer.Exit(proc.returncode)


@app.command()
def pr(
    title: str = typer.Argument(..., help="PR title"),
    body: str = typer.Option("", help="PR description"),
    base: str = typer.Option("main", help="Base branch"),
    head: str = typer.Option("genspark_ai_developer", help="Head branch"),
    repo: Optional[str] = typer.Option(None, help="owner/repo. If omitted, inferred from git remote origin"),
    token_env: str = typer.Option("GITHUB_TOKEN", help="Env var with GitHub token"),
):
    from .tools.github import create_pull_request
    pr_url = create_pull_request(title, body, base, head, repo, token_env)
    console.print(f"PR created: {pr_url}")


if __name__ == "__main__":
    app()
