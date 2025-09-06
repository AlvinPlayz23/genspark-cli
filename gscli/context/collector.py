from __future__ import annotations
import os
import fnmatch
from typing import List

DEFAULT_IGNORES = [
    '.git', 'node_modules', '.venv', 'venv', '__pycache__', '.mypy_cache', '.pytest_cache', '.DS_Store'
]

ALLOWED_EXTS = ['.py', '.js', '.ts', '.tsx', '.json', '.md', '.toml', '.yaml', '.yml', '.sh', '.txt']


def should_include(path: str) -> bool:
    base = os.path.basename(path)
    if base in DEFAULT_IGNORES:
        return False
    if any(part in DEFAULT_IGNORES for part in path.split(os.sep)):
        return False
    if os.path.isdir(path):
        return False
    _, ext = os.path.splitext(base)
    return ext in ALLOWED_EXTS


def collect_project_context(extra_globs: List[str], max_chars: int = 20000) -> str:
    root = os.getcwd()
    files: List[str] = []

    # Walk project
    for dirpath, dirnames, filenames in os.walk(root):
        # prune ignored dirs
        dirnames[:] = [d for d in dirnames if d not in DEFAULT_IGNORES]
        for f in filenames:
            p = os.path.join(dirpath, f)
            if should_include(p):
                files.append(p)

    # apply extra globs
    for g in extra_globs or []:
        for dirpath, _, filenames in os.walk(root):
            for f in filenames:
                p = os.path.join(dirpath, f)
                if fnmatch.fnmatch(p, g) and p not in files and should_include(p):
                    files.append(p)

    # concatenate within limit
    chunks = []
    total = 0
    for p in sorted(files):
        try:
            with open(p, 'r', encoding='utf-8', errors='ignore') as fh:
                content = fh.read()
        except Exception:
            continue
        header = f"\n===== FILE: {os.path.relpath(p, root)} =====\n"
        part = header + content
        if total + len(part) > max_chars:
            remaining = max_chars - total
            if remaining <= len(header):
                break
            part = header + content[: remaining - len(header)]
        chunks.append(part)
        total += len(part)
        if total >= max_chars:
            break
    return "".join(chunks)
