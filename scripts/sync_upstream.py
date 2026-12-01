#!/usr/bin/env python3
"""Controlled upstream synchronization workflow for awesome-gamedev-agent-skills.

Never auto-syncs without explicit --confirm. Inspects upstream differences,
checks adapter anchors before regenerating distributions, and verifies integrity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build as build_mod  # noqa: E402

ADAPTER_WATCHED_FILES = {
    "router/SKILL.md",
    "router/references/engine-detection.md",
    "router/references/routing-table.md",
    "docs/VERSION-SUPPORT.md",
    "templates/SKILL.template.md",
    "LICENSE",
    "NOTICE",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hashes(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        result[rel] = sha256_file(p)
    return result


def diff_trees(current_dir: Path, candidate_dir: Path) -> dict[str, list[str]]:
    cur = tree_hashes(current_dir)
    cand = tree_hashes(candidate_dir)
    added = sorted(set(cand) - set(cur))
    removed = sorted(set(cur) - set(cand))
    modified = sorted(k for k in (set(cur) & set(cand)) if cur[k] != cand[k])
    watched_hits = sorted(k for k in (added + removed + modified) if k in ADAPTER_WATCHED_FILES)
    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "adapter_watched_changes": watched_hits,
    }


def fetch_upstream_temp(repo_url: str, ref: str, dest: Path) -> tuple[str, str, str]:
    subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", ref, repo_url, str(dest)],
        check=True,
        capture_output=True,
        text=True,
    )
    sha = subprocess.check_output(["git", "-C", str(dest), "rev-parse", "HEAD"], text=True).strip()
    date = subprocess.check_output(["git", "-C", str(dest), "show", "-s", "--format=%ci", "HEAD"], text=True).strip()
    msg = subprocess.check_output(["git", "-C", str(dest), "show", "-s", "--format=%s", "HEAD"], text=True).strip()
    return sha, date, msg


def count_upstream_inventory(up_dir: Path) -> dict[str, int]:
    skills_dir = up_dir / "skills"
    cats = [p for p in skills_dir.iterdir() if p.is_dir()]
    specs = list(skills_dir.rglob("SKILL.md"))
    router = 1 if (up_dir / "router" / "SKILL.md").is_file() else 0
    return {
        "specialties": len(specs),
        "router": router,
        "categories": len(cats),
    }


def cmd_status(repo_root: Path) -> int:
    meta = json.loads((repo_root / "UPSTREAM.json").read_text(encoding="utf-8"))
    print(f"Upstream repository: {meta['upstream_repository']}")
    print(f"Upstream branch:     {meta['upstream_branch']}")
    print(f"Recorded commit:     {meta['upstream_commit']}")
    print(f"Commit date:         {meta['upstream_commit_date']}")
    print(f"Distribution ver:    {meta['distribution_version']}")
    print(f"Inventory:           {meta['inventory']}")
    return 0


def cmd_check(repo_root: Path, ref: str | None, from_dir: Path | None) -> int:
    meta = json.loads((repo_root / "UPSTREAM.json").read_text(encoding="utf-8"))
    branch = ref or meta["upstream_branch"]

    if from_dir is not None:
        cand = from_dir.resolve()
        diff = diff_trees(repo_root / "upstream", cand)
        print(json.dumps({"source": str(cand), **diff}, indent=2))
        return 0

    remote_out = subprocess.check_output(
        ["git", "ls-remote", meta["upstream_repository"], f"refs/heads/{branch}"],
        text=True,
    ).strip()
    remote_sha = remote_out.split()[0] if remote_out else "unknown"
    print(f"Recorded commit: {meta['upstream_commit']}")
    print(f"Remote {branch}: {remote_sha}")
    if remote_sha == meta["upstream_commit"]:
        print("Upstream is up to date (no new commits).")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_up = Path(tmp) / "upstream"
        sha, date, msg = fetch_upstream_temp(meta["upstream_repository"], branch, tmp_up)
        diff = diff_trees(repo_root / "upstream", tmp_up)
        print(f"Available commit: {sha} ({date}) {msg}")
        print(
            f"Changes: +{len(diff['added'])} added, ~{len(diff['modified'])} modified, "
            f"-{len(diff['removed'])} removed"
        )
        if diff["adapter_watched_changes"]:
            print("Adapter-watched files changed (review required):")
            for item in diff["adapter_watched_changes"]:
                print(f"  - {item}")
    return 0


def cmd_apply(repo_root: Path, ref: str | None, from_dir: Path | None, confirm: bool) -> int:
    if not confirm:
        print(
            "Refusing to modify upstream/ without --confirm. Run 'check' first to review changes.",
            file=sys.stderr,
        )
        return 2

    meta = json.loads((repo_root / "UPSTREAM.json").read_text(encoding="utf-8"))
    branch = ref or meta["upstream_branch"]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if from_dir is not None:
            cand = from_dir.resolve()
            sha = meta["upstream_commit"]
            date = meta["upstream_commit_date"]
            msg = meta["upstream_commit_message"]
            git_dir = cand / ".git"
            if git_dir.exists():
                sha = subprocess.check_output(["git", "-C", str(cand), "rev-parse", "HEAD"], text=True).strip()
                date = subprocess.check_output(["git", "-C", str(cand), "show", "-s", "--format=%ci", "HEAD"], text=True).strip()
                msg = subprocess.check_output(["git", "-C", str(cand), "show", "-s", "--format=%s", "HEAD"], text=True).strip()
        else:
            cand = tmp_path / "upstream-clone"
            sha, date, msg = fetch_upstream_temp(meta["upstream_repository"], branch, cand)

        diff = diff_trees(repo_root / "upstream", cand)
        inv = count_upstream_inventory(cand)

        # Stage candidate upstream + adapter build in temp before touching workspace
        stage = tmp_path / "stage"
        shutil.copytree(
            cand,
            stage / "upstream",
            ignore=shutil.ignore_patterns(".git"),
            copy_function=shutil.copy2,
        )
        shutil.copytree(repo_root / "adapter", stage / "adapter", copy_function=shutil.copy2)
        shutil.copy2(repo_root / "LICENSE", stage / "LICENSE")
        shutil.copy2(repo_root / "NOTICE", stage / "NOTICE")

        new_meta = dict(meta)
        new_meta["upstream_commit"] = sha
        new_meta["upstream_commit_date"] = date
        new_meta["upstream_commit_message"] = msg
        new_meta["inventory"] = {
            **meta["inventory"],
            "specialties": inv["specialties"],
            "router": inv["router"],
            "categories": inv["categories"],
        }
        (stage / "UPSTREAM.json").write_bytes((json.dumps(new_meta, indent=2) + "\n").encode("utf-8"))

        # Test build against staged upstream to detect adapter anchor conflicts early
        try:
            build_mod.build_all(out_dir=stage / "dist", repo_root=stage)
        except Exception as exc:
            print(f"CONFLICT during adapter build on staged upstream: {exc}", file=sys.stderr)
            return 1

        # Apply staged upstream and regenerate real distributions
        up_dst = repo_root / "upstream"
        if up_dst.exists():
            shutil.rmtree(up_dst)
        shutil.copytree(stage / "upstream", up_dst, copy_function=shutil.copy2)
        shutil.copy2(cand / "LICENSE", repo_root / "LICENSE")
        (repo_root / "UPSTREAM.json").write_bytes((json.dumps(new_meta, indent=2) + "\n").encode("utf-8"))
        build_mod.build_all(repo_root=repo_root)

        print(
            f"Applied upstream {sha[:12]} (+{len(diff['added'])} ~{len(diff['modified'])} -{len(diff['removed'])}) "
            "and regenerated dist/router and dist/full."
        )
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Controlled upstream sync for gamedev-agent-skills.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT, help="Repository root")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show recorded upstream commit and inventory")

    p_chk = sub.add_parser("check", help="Check upstream for available updates without modifying files")
    p_chk.add_argument("--ref", default=None, help="Upstream branch or ref")
    p_chk.add_argument("--from-dir", type=Path, default=None, help="Compare against a local upstream directory")

    p_app = sub.add_parser("apply", help="Apply reviewed upstream update and rebuild distributions")
    p_app.add_argument("--ref", default=None, help="Upstream branch or tag")
    p_app.add_argument("--from-dir", type=Path, default=None, help="Apply from a local upstream directory")
    p_app.add_argument("--confirm", action="store_true", help="Explicit confirmation required to apply")

    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    if args.command == "status":
        return cmd_status(root)
    if args.command == "check":
        return cmd_check(root, args.ref, args.from_dir)
    if args.command == "apply":
        return cmd_apply(root, args.ref, args.from_dir, args.confirm)
    return 1


if __name__ == "__main__":
    sys.exit(main())
