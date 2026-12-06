#!/usr/bin/env python3
"""Reconcile direct Git submodules to their remote default-branch crowns.

This is a bounded runtime operation. It may update declared Gitlinks and their
lock identities, but it MUST NOT mutate `.github/workflows/**`: GitHub protects
workflow definitions behind a stronger authority boundary than the Actions
runtime token. Workflow projections remain owned by ontology + ggen and change
through their own validated constitutional PRs.
"""
from __future__ import annotations

import argparse
import configparser
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "ecosystem.lock.toml"


def run(*args: str, cwd: Path | None = None, check: bool = True) -> str:
    # cwd resolves at call time so module-level ROOT can be repointed (tests).
    cp = subprocess.run(
        args, cwd=ROOT if cwd is None else cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"},
    )
    if check and cp.returncode:
        raise SystemExit(f"COMMAND_FAILED[{cp.returncode}]: {' '.join(args)}\n{cp.stderr}")
    return cp.stdout


def submodules() -> list[dict[str, str]]:
    parser = configparser.ConfigParser()
    parser.read(ROOT / ".gitmodules")
    result: list[dict[str, str]] = []
    for section in parser.sections():
        if not section.startswith("submodule "):
            continue
        result.append({
            "name": section[len("submodule "):].strip('"'),
            "path": parser[section]["path"],
            "url": parser[section]["url"],
        })
    return sorted(result, key=lambda row: row["path"])


def gitlink(path: str) -> str:
    line = run("git", "ls-tree", "HEAD", "--", path).strip()
    if not line:
        raise SystemExit(f"CROWN_BLOCKED[MISSING_GITLINK]:{path}")
    mode, kind, sha, _ = line.split(None, 3)
    if mode != "160000" or kind != "commit":
        raise SystemExit(f"CROWN_BLOCKED[NOT_GITLINK]:{path}:{mode}:{kind}")
    return sha


def remote_head(url: str) -> tuple[str, str]:
    text = run("git", "ls-remote", "--symref", url, "HEAD")
    default_ref = ""
    head_sha = ""
    for line in text.splitlines():
        if line.startswith("ref:") and line.endswith("\tHEAD"):
            default_ref = line.split()[1]
        elif line.endswith("\tHEAD") and re.fullmatch(r"[0-9a-f]{40}\tHEAD", line):
            head_sha = line.split("\t", 1)[0]
    if not default_ref or not head_sha:
        raise SystemExit(f"CROWN_BLOCKED[REMOTE_HEAD_UNRESOLVED]:{url}")
    return default_ref, head_sha


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def apply_lock_pins(text: str, rows: list[dict]) -> str:
    """Pure: replace each changed row's current pin with its latest in `text`.

    Preflights every changed pin before any replacement so a missing pin blocks
    with the input untouched.
    """
    changed = [row for row in rows if row.get("changed")]
    for row in changed:
        if row["current"] not in text:
            raise SystemExit(f"CROWN_BLOCKED[LOCK_PIN_NOT_FOUND]:{row['path']}:{row['current']}")
    for row in changed:
        text = text.replace(row["current"], row["latest"])
    return text


def stamp_lock_metadata(text: str, base_sha: str, now: str) -> str:
    """Pure: stamp base_main_sha and updated_at; block if either key is absent."""
    text, n_base = re.subn(
        r'^base_main_sha = "[0-9a-f]{40}"$', f'base_main_sha = "{base_sha}"', text, count=1, flags=re.M)
    text, n_at = re.subn(
        r'^updated_at = "[^"]+"$', f'updated_at = "{now}"', text, count=1, flags=re.M)
    if not n_base or not n_at:
        missing = [k for k, n in (("base_main_sha", n_base), ("updated_at", n_at)) if not n]
        raise SystemExit(f"CROWN_BLOCKED[LOCK_METADATA_NOT_FOUND]:{','.join(missing)}")
    return text


def workflow_guard() -> None:
    dirty = run("git", "status", "--porcelain", "--", ".github/workflows", check=False).strip()
    if dirty:
        raise SystemExit(f"CROWN_BLOCKED[WORKFLOW_MUTATION_OUTSIDE_AUTHORITY]:{dirty}")


def plan() -> dict:
    rows = []
    for sub in submodules():
        current = gitlink(sub["path"])
        default_ref, latest = remote_head(sub["url"])
        rows.append({**sub, "current": current, "default_ref": default_ref, "latest": latest, "changed": current != latest})
    return {
        "schema": "https://ggen.dev/receipts/autonomic-crown/v2",
        "repository": run("git", "config", "--get", "remote.origin.url", check=False).strip(),
        "base_sha": run("git", "rev-parse", "HEAD").strip(),
        "authority_boundary": "gitlinks+lock-only",
        "submodules": rows,
        "changed_count": sum(1 for row in rows if row["changed"]),
    }


def apply(doc: dict) -> None:
    # Compute the new lock text and guard BEFORE any submodule mutation.
    new_text = None
    if doc["changed_count"]:
        new_text = apply_lock_pins(LOCK.read_text(), doc["submodules"])
        new_text = stamp_lock_metadata(new_text, doc["base_sha"], _now())
    workflow_guard()
    for row in doc["submodules"]:
        if not row["changed"]:
            continue
        path = row["path"]
        run("git", "submodule", "update", "--init", "--depth", "1", "--", path)
        run("git", "fetch", "--depth", "1", "origin", row["default_ref"], cwd=ROOT / path)
        run("git", "checkout", "--detach", row["latest"], cwd=ROOT / path)
    if new_text is not None:
        LOCK.write_text(new_text)
    # Strong runtime invariant: hourly crown reconciliation must never require
    # workflow-write authority.
    # `status --porcelain` (not `diff --name-only`) so untracked workflow files are seen too.
    workflow_diff = run("git", "status", "--porcelain", "--", ".github/workflows", check=False).strip()
    if workflow_diff:
        raise SystemExit(f"CROWN_BLOCKED[WORKFLOW_MUTATION_OUTSIDE_AUTHORITY]:{workflow_diff}")


BOM_REPO = re.compile(r"^fleet:\S+\s+a\s+fleet:Repo\b[^\n]*\n\s+rdfs:label\s+\"([^\"]*)\"", re.M)


def bom_repos(path: Path) -> set[str]:
    """Repo labels declared as fleet:Repo nodes in a fleet BOM (pure read, no network)."""
    return set(BOM_REPO.findall(path.read_text()))


def dry_run_diff(bom: Path) -> int:
    """Offline diff: declared submodules ('-' = not in BOM) vs BOM repos ('+' = not a submodule).

    Reads .gitmodules and the BOM only; runs no git command, imports no network client,
    writes nothing.
    """
    declared = {Path(s["path"]).name: s["path"] for s in submodules()}
    fleet = bom_repos(bom)
    print(f"# crown dry-run against {bom.name}: submodules={len(declared)} bom_repos={len(fleet)}")
    for name in sorted(set(declared) - fleet):
        print(f"- {declared[name]}")
    for name in sorted(fleet - set(declared)):
        print(f"+ {name}")
    print(f"CROWN_BOM_DRYRUN_OK only_submodule={len(set(declared) - fleet)} only_bom={len(fleet - set(declared))}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--receipt", default="artifacts/autonomic-crown.json")
    ap.add_argument("--bom", type=Path, help="fleet-bom.ttl to diff declared submodules against")
    ap.add_argument("--dry-run", action="store_true", help="with --bom: print BOM diff, no network, no writes")
    args = ap.parse_args()

    if args.bom and not args.apply:
        args.dry_run = True  # BOM-driven runs default to offline dry-run; actuation needs --apply
    if args.dry_run:
        if args.apply or not args.bom:
            raise SystemExit("REFUSED[DRY_RUN_REQUIRES_BOM_AND_EXCLUDES_APPLY]")
        return dry_run_diff(args.bom)

    doc = plan()
    if args.apply:
        apply(doc)
    receipt = Path(args.receipt)
    if not receipt.is_absolute():
        receipt = ROOT / receipt
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    print(json.dumps(doc, sort_keys=True))
    print(f"AUTONOMIC_CROWN_PLAN_ALIVE changed={doc['changed_count']} authority=gitlinks+lock-only apply={str(args.apply).lower()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
