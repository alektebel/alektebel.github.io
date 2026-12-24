#!/usr/bin/env python3
"""Refresh the GitHub stars on the home page:  python3 tools/stars.py   (needs gh, signed in)
Every <span class="stars" data-repo="name"> is filled in; a project without stars yet shows nothing."""
import json
import pathlib
import re
import subprocess

PAGE = pathlib.Path(__file__).resolve().parents[1] / "index.html"


def stars(match):
    repo = match.group(1)
    n = json.loads(subprocess.check_output(["gh", "api", f"repos/alektebel/{repo}"], timeout=30))["stargazers_count"]
    print(repo, n)
    label = f"{n} star{'' if n == 1 else 's'} on GitHub"
    inner = f'<a href="https://github.com/alektebel/{repo}" target="_blank" rel="noopener noreferrer" aria-label="{label}" title="{label}">★ {n}</a>' if n else ""
    return f'<span class="stars" data-repo="{repo}">{inner}</span>'


html = PAGE.read_text()
PAGE.write_text(re.sub(r'<span class="stars" data-repo="([\w.-]+)">.*?</span>', stars, html))
