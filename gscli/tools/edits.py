from __future__ import annotations
import os
import re
from typing import Dict, List
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

console = Console()

DIFF_SYSTEM_PROMPT = """
You are a code editing agent. Based on the provided repository context and the user's request, propose a minimal unified diff patch (git diff -U0 style) applicable from repository root. Use paths relative to CWD. Rules:
- Output ONLY the diff text. No prose.
- Use '--- a/<path>' and '+++ b/<path>' headers.
- Use @@ -<start>,<len> +<start>,<len> @@ hunks.
- Create files by diffing from /dev/null when needed.
- Do not include binary changes.
"""


def parse_and_apply_patch(patch: str) -> Dict:
    """Apply a unified diff patch to the working tree.
    This simple applier supports create/modify/delete with -U0 hunks.
    """
    import subprocess
    # Try using 'git apply' first for robustness
    tmp_path = '.gscli_patch.tmp.diff'
    with open(tmp_path, 'w', encoding='utf-8') as f:
        f.write(patch)
    try:
        proc = subprocess.run(['git', 'apply', '--index', tmp_path], capture_output=True, text=True)
        ok = proc.returncode == 0
        if not ok:
            return {"applied": False, "error": proc.stderr.strip()}
        return {"applied": True, "stdout": proc.stdout}
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def plan_and_apply_edits(model, prompt: str, context: str, auto_apply=False, dry_run=False) -> Dict:
    messages = [
        {"role": "system", "content": DIFF_SYSTEM_PROMPT},
        {"role": "user", "content": f"Repository Context:\n{context}\n\nUser Request:\n{prompt}"},
    ]
    console.print(Panel.fit("Requesting diff from model..."))
    patch = model.chat(messages)
    console.print(Panel.fit("Proposed patch:"))
    console.print(patch)

    if dry_run:
        return {"applied": False, "patch": patch}

    if not auto_apply and not Confirm.ask("Apply this patch with git apply?"):
        return {"applied": False, "patch": patch}

    result = parse_and_apply_patch(patch)
    if not result.get("applied"):
        console.print(Panel.fit(f"Failed to apply patch: {result.get('error')}"))
    return result
