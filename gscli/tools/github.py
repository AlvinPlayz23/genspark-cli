from __future__ import annotations
import os
import subprocess
import re
import requests
from typing import Optional


def infer_repo_slug() -> Optional[str]:
    try:
        url = subprocess.check_output(['git', 'remote', 'get-url', 'origin'], text=True).strip()
    except Exception:
        return None
    # Support https and ssh
    if url.startswith('git@'):
        m = re.match(r'.*:(.+)/(.+?)\.git$', url)
        if m:
            return f"{m.group(1)}/{m.group(2)}"
    m = re.match(r'https?://[^/]+/(.+)/(.+?)\.git$', url)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    return None


def create_pull_request(title: str, body: str, base: str, head: str, repo: Optional[str], token_env: str) -> str:
    repo_slug = repo or infer_repo_slug()
    if not repo_slug:
        raise RuntimeError("Cannot infer repo slug; pass --repo owner/repo")
    token = os.environ.get(token_env)
    if not token:
        raise RuntimeError(f"Missing token in env var {token_env}")
    url = f"https://api.github.com/repos/{repo_slug}/pulls"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    data = {"title": title, "head": head, "base": base, "body": body}
    resp = requests.post(url, headers=headers, json=data, timeout=60)
    resp.raise_for_status()
    return resp.json().get('html_url')
