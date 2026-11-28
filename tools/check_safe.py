#!/usr/bin/env python3
"""Checks that nothing which shouldn't be public has crept into the repo.

This repo is public, and Obsidian Git pushes it automatically, so anything
saved in the vault folder can end up on GitHub without a second look. CI runs
this on every push and pull request. It needs only Python and git — no
packages — so it's fast and adds nothing to requirements.txt.

    python3 tools/check_safe.py                    # check the files as they are now
    python3 tools/check_safe.py --commits A..B     # ...and the commits in A..B

What it checks, and why:

1. Large files. Photos belong under docs/assets/images/ as web-sized exports
   (the portfolio page says under ~500 KB). A file over MAX_FILE_KB is
   almost always a full-resolution export or a Lightroom file by mistake.
2. Stray files. Only the paths in ALLOWED_TOP_LEVEL are part of the site.
   Anything else at the top of the repo (a loose Obsidian note, an
   attachments folder, Obsidian's .trash/) fails, because it's public the
   moment it's pushed even though it never appears on the site. Notes inside
   docs/ that aren't in the nav are caught by `mkdocs build --strict`.
3. Email addresses in files. Only the addresses in ALLOWED_EMAILS may appear
   in the site's text. Anything else is probably someone's private address.
4. Email addresses on commits (only with --commits). Every commit records the
   author's email, and on a public repo anyone can read it. Addresses that
   aren't GitHub "noreply" ones are reported as WARNINGS, not failures, so
   that the automatic vault backups don't start failing before the git
   email on that computer has been changed. Set STRICT_COMMIT_EMAILS = True
   once it has, to turn the warning into a failure.

Secrets (passwords, tokens, keys) are checked separately by gitleaks in CI.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_FILE_KB = 1024

ALLOWED_TOP_LEVEL = {
    ".github",
    ".gitignore",
    ".gitleaks.toml",
    "CLAUDE.md",
    "README.md",
    "docs",
    "mkdocs.yml",
    "overrides",
    "requirements.txt",
    "tools",
}

# The public contact address the site publishes, plus addresses that appear
# in examples or third-party files and are known to be fine.
ALLOWED_EMAILS = {
    "hello@csiegel.photography",
    "310479016+lunarlanded@users.noreply.github.com",  # GitHub's stand-in, quoted in the README
}

# Commit emails that are fine to have on a public repo.
ALLOWED_COMMIT_EMAIL_PATTERNS = [
    r".+@users\.noreply\.github\.com",  # GitHub's private-address stand-in
    r"noreply@github\.com",  # commits made on github.com
    r"noreply@anthropic\.com",  # commits made by Claude
]

STRICT_COMMIT_EMAILS = False

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
# Image files can contain byte sequences that look like emails by chance.
BINARY_SUFFIXES = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".ico", ".svgz", ".pdf", ".woff", ".woff2"}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def tracked_files() -> list[str]:
    return [p for p in git("ls-files", "-z").split("\0") if p]


def check_sizes(files: list[str]) -> list[str]:
    problems = []
    for f in files:
        p = Path(f)
        if p.is_file() and p.stat().st_size > MAX_FILE_KB * 1024:
            problems.append(
                f"{f} is {p.stat().st_size // 1024} KB (limit {MAX_FILE_KB} KB). "
                "If it's a photo, re-export it web-sized (2000px long edge, quality 80)."
            )
    return problems


def check_stray(files: list[str]) -> list[str]:
    stray = sorted({f.split("/", 1)[0] for f in files} - ALLOWED_TOP_LEVEL)
    return [
        f"{s} is not part of the site but is public in the repo. If it's a personal "
        "note, move it out of this folder; if it belongs, add it to ALLOWED_TOP_LEVEL "
        "in tools/check_safe.py."
        for s in stray
    ]


def check_file_emails(files: list[str]) -> list[str]:
    problems = []
    for f in files:
        p = Path(f)
        if p.suffix.lower() in BINARY_SUFFIXES or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for email in EMAIL_RE.findall(line):
                if email.lower() not in ALLOWED_EMAILS:
                    problems.append(
                        f"{f}:{n} contains the email address {email}. If it's meant to be "
                        "public, add it to ALLOWED_EMAILS in tools/check_safe.py."
                    )
    return problems


def check_commit_emails(rev_range: str) -> list[str]:
    allowed = [re.compile(p, re.IGNORECASE) for p in ALLOWED_COMMIT_EMAIL_PATTERNS]
    out = git("log", "--format=%h%x09%ae%x09%ce", rev_range)
    found: dict[str, list[str]] = {}
    for line in out.splitlines():
        sha, author, committer = line.split("\t")
        for email in {author, committer}:
            if not any(a.fullmatch(email) for a in allowed):
                found.setdefault(email, []).append(sha)
    return [
        f"{len(shas)} commit(s) ({', '.join(shas[:5])}{'…' if len(shas) > 5 else ''}) "
        f"record the email {email}, which anyone can read on a public repo. Use your "
        "GitHub noreply address instead (see the README, 'Keeping your email private')."
        for email, shas in found.items()
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--commits", metavar="RANGE", help="also check commit emails in this git range, e.g. origin/main..HEAD")
    args = ap.parse_args()

    files = tracked_files()
    failures = check_sizes(files) + check_stray(files) + check_file_emails(files)
    warnings: list[str] = []
    if args.commits:
        email_problems = check_commit_emails(args.commits)
        (failures if STRICT_COMMIT_EMAILS else warnings).extend(email_problems)

    in_ci = bool(os.environ.get("GITHUB_ACTIONS"))
    for w in warnings:
        print(f"::warning::{w}" if in_ci else f"WARNING  {w}")
    for f in failures:
        print(f"::error::{f}" if in_ci else f"PROBLEM  {f}")

    if failures:
        print(f"\n{len(failures)} problem(s) found.")
        return 1
    print(f"OK: {len(files)} files checked" + (f", {len(warnings)} warning(s)" if warnings else "") + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main())
