"""Sync GitHub repository About metadata from docs/github-about.txt."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path


def _parse_about(path: Path) -> dict[str, str | list[str]]:
    text = path.read_text(encoding="utf-8")
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
            continue
        if current is not None and line.strip() and not line.startswith("#"):
            sections[current].append(line.strip())

    def one(name: str) -> str:
        lines = sections.get(name) or []
        if not lines:
            raise ValueError(f"Missing section: ## {name}")
        return lines[0]

    topics_line = one("Topics (suggested)")
    topics = [t.strip() for t in re.split(r"[\s,]+", topics_line) if t.strip()]
    return {
        "description": one("One-line (short description)"),
        "homepage": one("Website"),
        "topics": topics,
    }


def _api(
    method: str,
    url: str,
    token: str,
    *,
    body: dict | None = None,
    accept: str = "application/vnd.github+json",
) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", accept)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(detail, file=sys.stderr)
        raise SystemExit(exc.code) from exc


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    about_path = root / "docs" / "github-about.txt"
    if not about_path.is_file():
        print(f"Missing {about_path}", file=sys.stderr)
        raise SystemExit(1)

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Set GH_TOKEN or GITHUB_TOKEN", file=sys.stderr)
        raise SystemExit(1)

    repo_slug = os.environ.get("GITHUB_REPOSITORY")
    if not repo_slug:
        repo_slug = "shivamongit/sistrum"

    meta = _parse_about(about_path)
    desc = str(meta["description"])
    if len(desc) > 350:
        print(f"description is {len(desc)} chars (GitHub max 350)", file=sys.stderr)
        raise SystemExit(1)

    owner, repo = repo_slug.split("/", 1)
    base = f"https://api.github.com/repos/{owner}/{repo}"

    _api(
        "PATCH",
        base,
        token,
        body={"description": desc, "homepage": str(meta["homepage"])},
    )
    print(f"Updated description and homepage for {repo_slug}")

    _api(
        "PUT",
        f"{base}/topics",
        token,
        body={"names": list(meta["topics"])},
        accept="application/vnd.github.mercy-preview+json",
    )
    print(f"Updated topics: {', '.join(meta['topics'])}")


if __name__ == "__main__":
    main()
