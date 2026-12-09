"""Audit tracked payload, Git objects, branches and high-confidence secret patterns."""

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT = shutil.which("git")


def git(*args: str) -> str:
    if GIT is None:
        raise RuntimeError("Git is required")
    # Only fixed operations and Git-generated object IDs enter this local audit; no shell.
    return subprocess.check_output(  # noqa: S603 - fixed operations, no shell or user arguments
        [GIT, *args], cwd=ROOT, text=True, encoding="utf-8", errors="replace"
    )


def main() -> None:
    tracked = [ROOT / p for p in git("ls-files").splitlines()]
    payload = sum(p.stat().st_size for p in tracked if p.exists())
    git_bytes = sum(p.stat().st_size for p in (ROOT / ".git").rglob("*") if p.is_file())
    branches = git("for-each-ref", "--format=%(refname:short)", "refs/heads/").splitlines()
    patterns = [
        re.compile(r"AIza[0-9A-Za-z_-]{35}"),
        re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    ]
    findings = []
    # Scan every reachable historical blob, not only the working tree. Never print matches.
    for line in git("rev-list", "--objects", "--all").splitlines():
        oid = line.split(" ", 1)[0]
        if git("cat-file", "-t", oid).strip() != "blob":
            continue
        content = git("cat-file", "-p", oid)
        if any(pattern.search(content) for pattern in patterns):
            findings.append(oid)
    report = {
        "tracked_bytes": payload,
        "git_bytes": git_bytes,
        "combined_bytes": payload + git_bytes,
        "limit_bytes": 10_000_000,
        "local_branches": branches,
        "secret_pattern_findings": len(findings),
    }
    print(json.dumps(report, indent=2))
    if payload + git_bytes >= 10_000_000 or branches != ["main"] or findings:
        raise SystemExit("Repository compliance check failed")


if __name__ == "__main__":
    main()
