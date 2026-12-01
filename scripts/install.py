#!/usr/bin/env python3
"""Universal, portable, safe installer for gamedev-agent-skills.

Supports:
  - Modes: router (using-gamedev single skill, default) | full (router + 79 skills)
  - Scopes: project (default) | global
  - Multi-agent target directories or explicit --target-dir
  - Commands: install, update, uninstall, status, verify, backup, restore

Pure Python 3.10+ standard library. Never modifies unmanaged/third-party skills
without explicit --force (and supports --backup before overwriting).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANAGED_FILE = ".gamedev-skills-managed.json"
BACKUP_DIR_NAME = ".gamedev-skills-backups"

# Agent target paths relative to project root (project scope) or user home (global scope)
AGENT_PATHS: dict[str, tuple[str, str]] = {
    "agents": (".agents/skills", ".agents/skills"),
    "codex": (".agents/skills", ".agents/skills"),
    "antigravity": (".agents/skills", ".gemini/config/skills"),
    "claude": (".claude/skills", ".claude/skills"),
    "cursor": (".cursor/skills", ".cursor/skills"),
    "gemini": (".gemini/skills", ".gemini/skills"),
    "copilot": (".github/skills", ".copilot/skills"),
    "kiro": (".kiro/skills", ".kiro/skills"),
    "windsurf": (".devin/skills", ".config/devin/skills"),
    "cline": (".cline/skills", ".cline/skills"),
    "opencode": (".opencode/skills", ".config/opencode/skills"),
    "omp": (".omp/skills", ".omp/agent/skills"),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_relpath(root: Path, rel: str) -> Path:
    if not rel or Path(rel).is_absolute():
        raise ValueError(f"Unsafe absolute or empty path: {rel!r}")
    parts = Path(rel).parts
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"Unsafe path traversal component in {rel!r}")
    root_resolved = root.resolve()
    target = (root_resolved / rel).resolve()
    if not target.is_relative_to(root_resolved):
        raise ValueError(f"Path escapes target root: {rel!r}")
    return target


def validate_skill_name(name: str) -> str:
    if not name or "/" in name or "\\" in name or ".." in name or name.startswith("."):
        raise ValueError(f"Invalid skill directory name: {name!r}")
    return name


def resolve_target_dirs(
    scope: str,
    agents: list[str],
    project_dir: Path,
    target_dir: Path | None,
    home_dir: Path | None = None,
) -> list[Path]:
    if target_dir is not None:
        return [target_dir.resolve()]
    base = project_dir.resolve() if scope == "project" else (home_dir or Path.home()).resolve()
    idx = 0 if scope == "project" else 1
    dirs: list[Path] = []
    seen: set[Path] = set()
    for agent in agents:
        if agent not in AGENT_PATHS:
            raise ValueError(f"Unknown agent {agent!r}. Valid: {', '.join(sorted(AGENT_PATHS))}")
        p = (base / AGENT_PATHS[agent][idx]).resolve()
        if p not in seen:
            seen.add(p)
            dirs.append(p)
    return dirs


def collect_package_units(mode: str, dist_root: Path) -> tuple[dict, dict[str, Path]]:
    """Return (upstream_meta, {install_folder_name: source_dir})."""
    if mode == "router":
        src = dist_root / "router" / "using-gamedev"
        manifest_path = src / "manifest.json"
        if not (src / "SKILL.md").is_file() or not manifest_path.is_file():
            raise FileNotFoundError(
                f"Router package not found at {src}. Run 'python scripts/build.py' first."
            )
        meta = json.loads(manifest_path.read_text(encoding="utf-8"))
        return meta, {"using-gamedev": src}

    if mode == "full":
        full_root = dist_root / "full"
        manifest_path = full_root / "manifest.json"
        if not (full_root / "router" / "SKILL.md").is_file() or not manifest_path.is_file():
            raise FileNotFoundError(
                f"Full package not found at {full_root}. Run 'python scripts/build.py' first."
            )
        meta = json.loads(manifest_path.read_text(encoding="utf-8"))
        units: dict[str, Path] = {"router": full_root / "router"}
        for skill_md in sorted((full_root / "skills").rglob("SKILL.md")):
            unit_dir = skill_md.parent
            name = validate_skill_name(unit_dir.name)
            if name in units:
                raise RuntimeError(f"Duplicate skill name in Full package: {name}")
            units[name] = unit_dir
        return meta, units

    raise ValueError(f"Unsupported mode: {mode!r}")


def load_managed(target_dir: Path) -> dict | None:
    p = target_dir / MANAGED_FILE
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def save_managed(target_dir: Path, data: dict) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    p = target_dir / MANAGED_FILE
    p.write_bytes((json.dumps(data, indent=2, sort_keys=False) + "\n").encode("utf-8"))


def create_backup(target_dir: Path, unit_names: list[str], backup_root: Path | None = None) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    broot = (backup_root or (target_dir / BACKUP_DIR_NAME)).resolve()
    dest = broot / stamp
    suffix = 1
    while dest.exists():
        dest = broot / f"{stamp}-{suffix}"
        suffix += 1
    dest.mkdir(parents=True, exist_ok=True)

    backed_up: list[str] = []
    for name in sorted(set(unit_names)):
        validate_skill_name(name)
        src = safe_relpath(target_dir, name)
        if src.exists():
            shutil.copytree(src, dest / name, symlinks=False)
            backed_up.append(name)

    managed_file = target_dir / MANAGED_FILE
    if managed_file.is_file():
        shutil.copy2(managed_file, dest / MANAGED_FILE)

    meta = {
        "created_utc": stamp,
        "target_dir": str(target_dir),
        "units": backed_up,
    }
    (dest / "backup-manifest.json").write_bytes((json.dumps(meta, indent=2) + "\n").encode("utf-8"))
    return dest


def copy_unit_verified(src_dir: Path, dst_dir: Path) -> dict[str, str]:
    """Copy a skill unit safely (reject escaping symlinks) and return {relpath: sha256}."""
    src_resolved = src_dir.resolve()
    hashes: dict[str, str] = {}
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)

    for item in sorted(src_dir.rglob("*")):
        if item.is_symlink():
            real_target = item.resolve()
            if not real_target.is_relative_to(src_resolved):
                raise ValueError(f"Refusing symlink escaping source unit: {item}")
        if item.is_dir():
            continue
        if item.name == "manifest.json" and item.parent == src_dir:
            # Keep manifest.json inside using-gamedev for internal verification
            pass
        rel = item.relative_to(src_dir).as_posix()
        dst_file = safe_relpath(dst_dir, rel)
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, dst_file)
        expected_hash = sha256_file(item)
        actual_hash = sha256_file(dst_file)
        if expected_hash != actual_hash:
            raise IOError(f"Checksum mismatch after copy for {rel}")
        hashes[rel] = expected_hash
    return hashes


def detect_local_modifications(unit_dir: Path, recorded_hashes: dict[str, str]) -> list[str]:
    issues: list[str] = []
    if not unit_dir.is_dir():
        return ["directory missing"]
    for rel, expected in sorted(recorded_hashes.items()):
        p = safe_relpath(unit_dir, rel)
        if not p.is_file():
            issues.append(f"missing: {rel}")
        elif sha256_file(p) != expected:
            issues.append(f"modified: {rel}")
    return issues


def cmd_install(args: argparse.Namespace, dist_root: Path) -> int:
    meta, units = collect_package_units(args.mode, dist_root)
    targets = resolve_target_dirs(args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir)

    for target_dir in targets:
        target_dir.mkdir(parents=True, exist_ok=True)
        managed = load_managed(target_dir)
        managed_units: dict = managed.get("units", {}) if managed else {}

        # Check mode conflict
        if managed and managed.get("mode") != args.mode and managed_units:
            if not (args.replace_mode or args.force):
                print(
                    f"CONFLICT in {target_dir}: mode '{managed.get('mode')}' is already installed. "
                    f"Use --replace-mode or --force (and optionally --backup) to switch to '{args.mode}'.",
                    file=sys.stderr,
                )
                return 1
            if args.backup:
                bpath = create_backup(target_dir, list(managed_units.keys()), args.backup_dir)
                print(f"Backed up previous mode '{managed.get('mode')}' to {bpath}")
            for old_name in sorted(managed_units.keys()):
                old_dir = safe_relpath(target_dir, old_name)
                if old_dir.exists():
                    shutil.rmtree(old_dir)
            managed_units = {}

        # Check per-unit conflicts
        unmanaged_conflicts: list[str] = []
        modified_conflicts: list[str] = []
        for name in sorted(units.keys()):
            dest = safe_relpath(target_dir, name)
            if dest.exists():
                if name not in managed_units:
                    unmanaged_conflicts.append(name)
                else:
                    mods = detect_local_modifications(dest, managed_units[name].get("files", {}))
                    if mods:
                        modified_conflicts.append(f"{name} ({len(mods)} changed file(s))")

        if (unmanaged_conflicts or modified_conflicts) and not args.force:
            if unmanaged_conflicts:
                print(
                    f"CONFLICT in {target_dir}: unmanaged existing skill(s): {', '.join(unmanaged_conflicts)}. "
                    "Refusing to overwrite third-party files without --force.",
                    file=sys.stderr,
                )
            if modified_conflicts:
                print(
                    f"CONFLICT in {target_dir}: locally modified managed skill(s): {', '.join(modified_conflicts)}. "
                    "Use --force (and optionally --backup) to overwrite.",
                    file=sys.stderr,
                )
            return 1

        if args.backup and (unmanaged_conflicts or modified_conflicts or managed_units):
            to_backup = [n for n in units if (target_dir / n).exists()]
            if to_backup:
                bpath = create_backup(target_dir, to_backup, args.backup_dir)
                print(f"Created backup at {bpath}")

        new_units_meta: dict[str, dict] = {}
        for name, src_dir in units.items():
            dst_dir = safe_relpath(target_dir, name)
            file_hashes = copy_unit_verified(src_dir, dst_dir)
            new_units_meta[name] = {
                "file_count": len(file_hashes),
                "files": file_hashes,
            }

        save_managed(
            target_dir,
            {
                "schema_version": 1,
                "managed_by": "gamedev-agent-skills",
                "mode": args.mode,
                "distribution_version": meta["distribution_version"],
                "upstream_commit": meta["upstream_commit"],
                "units": new_units_meta,
            },
        )
        print(
            f"Installed mode={args.mode} ({len(new_units_meta)} unit(s), version={meta['distribution_version']}) -> {target_dir}"
        )
    return 0


def cmd_update(args: argparse.Namespace, dist_root: Path) -> int:
    targets = resolve_target_dirs(args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir)
    for target_dir in targets:
        managed = load_managed(target_dir)
        if not managed:
            print(f"No gamedev-agent-skills installation found at {target_dir}", file=sys.stderr)
            return 1
        mode = args.mode or managed["mode"]
        ns = argparse.Namespace(
            mode=mode,
            scope=args.scope,
            agent=args.agent,
            project_dir=args.project_dir,
            target_dir=target_dir,
            home_dir=args.home_dir,
            force=args.force,
            replace_mode=(mode != managed["mode"]),
            backup=args.backup,
            backup_dir=args.backup_dir,
        )
        rc = cmd_install(ns, dist_root)
        if rc != 0:
            return rc
    return 0


def cmd_uninstall(args: argparse.Namespace) -> int:
    targets = resolve_target_dirs(args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir)
    for target_dir in targets:
        managed = load_managed(target_dir)
        if not managed:
            print(f"Nothing managed by gamedev-agent-skills at {target_dir}")
            continue
        if args.mode and managed.get("mode") != args.mode:
            print(
                f"Skipping {target_dir}: installed mode is '{managed.get('mode')}', requested '{args.mode}'."
            )
            continue
        units: dict = managed.get("units", {})
        selected = sorted(args.skill) if args.skill else sorted(units.keys())
        unknown = [s for s in selected if s not in units]
        if unknown:
            print(
                f"Refusing to remove unmanaged skill(s) in {target_dir}: {', '.join(unknown)}",
                file=sys.stderr,
            )
            return 1

        if args.backup and selected:
            bpath = create_backup(target_dir, selected, args.backup_dir)
            print(f"Created backup before uninstall at {bpath}")

        removed: list[str] = []
        for name in selected:
            validate_skill_name(name)
            unit_dir = safe_relpath(target_dir, name)
            if unit_dir.exists():
                shutil.rmtree(unit_dir)
                removed.append(name)
            units.pop(name, None)

        if units:
            managed["units"] = units
            save_managed(target_dir, managed)
        else:
            managed_path = target_dir / MANAGED_FILE
            if managed_path.is_file():
                managed_path.unlink()
        print(f"Uninstalled {len(removed)} managed unit(s) from {target_dir}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    targets = resolve_target_dirs(args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir)
    for target_dir in targets:
        managed = load_managed(target_dir)
        third_party = []
        if target_dir.is_dir():
            managed_names = set(managed.get("units", {}).keys()) if managed else set()
            for entry in sorted(target_dir.iterdir()):
                if entry.name in (MANAGED_FILE, BACKUP_DIR_NAME):
                    continue
                if entry.is_dir() and entry.name not in managed_names:
                    third_party.append(entry.name)
        if not managed:
            print(f"{target_dir}: not installed (third-party dirs: {len(third_party)})")
        else:
            print(
                f"{target_dir}: mode={managed['mode']}, version={managed['distribution_version']}, "
                f"upstream={managed['upstream_commit'][:12]}, managed_units={len(managed['units'])}, "
                f"third_party_dirs={len(third_party)}"
            )
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    targets = resolve_target_dirs(args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir)
    all_ok = True
    for target_dir in targets:
        managed = load_managed(target_dir)
        if not managed:
            print(f"FAIL {target_dir}: {MANAGED_FILE} not found", file=sys.stderr)
            all_ok = False
            continue
        errors: list[str] = []
        for name, info in sorted(managed.get("units", {}).items()):
            unit_dir = safe_relpath(target_dir, name)
            for issue in detect_local_modifications(unit_dir, info.get("files", {})):
                errors.append(f"{name}: {issue}")
        if managed.get("mode") == "router":
            router_dir = safe_relpath(target_dir, "using-gamedev")
            skill_mds = [p for p in router_dir.rglob("*") if p.is_file() and p.name.lower() == "skill.md"]
            if skill_mds != [router_dir / "SKILL.md"]:
                errors.append(f"using-gamedev: unexpected SKILL.md files: {skill_mds}")
            for req in ("LICENSE", "NOTICE", "UPSTREAM.json", "references/catalog-index.md", "templates/SKILL.template.md"):
                if not safe_relpath(router_dir, req).is_file():
                    errors.append(f"using-gamedev: missing required file {req}")
        if errors:
            all_ok = False
            print(f"FAIL {target_dir}: {len(errors)} issue(s):", file=sys.stderr)
            for err in errors[:20]:
                print(f"  - {err}", file=sys.stderr)
        else:
            print(f"PASS {target_dir}: mode={managed['mode']}, {len(managed['units'])} unit(s) verified")
    return 0 if all_ok else 1


def cmd_backup(args: argparse.Namespace) -> int:
    targets = resolve_target_dirs(args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir)
    for target_dir in targets:
        managed = load_managed(target_dir)
        if not managed:
            print(f"Nothing managed at {target_dir}", file=sys.stderr)
            return 1
        bpath = create_backup(target_dir, list(managed.get("units", {}).keys()), args.backup_dir)
        print(f"Backup created: {bpath}")
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    backup_dir = args.from_backup.resolve()
    manifest_path = backup_dir / "backup-manifest.json"
    if not manifest_path.is_file():
        print(f"Invalid backup directory (missing backup-manifest.json): {backup_dir}", file=sys.stderr)
        return 1
    bmeta = json.loads(manifest_path.read_text(encoding="utf-8"))
    target_dir = (args.target_dir or Path(bmeta["target_dir"])).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    for name in bmeta.get("units", []):
        validate_skill_name(name)
        src = safe_relpath(backup_dir, name)
        dst = safe_relpath(target_dir, name)
        if dst.exists():
            shutil.rmtree(dst)
        if src.is_dir():
            shutil.copytree(src, dst, symlinks=False)
    managed_src = backup_dir / MANAGED_FILE
    if managed_src.is_file():
        shutil.copy2(managed_src, target_dir / MANAGED_FILE)
    print(f"Restored {len(bmeta.get('units', []))} unit(s) to {target_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Universal installer for gamedev-agent-skills.")
    parser.add_argument("--dist-dir", type=Path, default=REPO_ROOT / "dist", help="Path to built dist/ directory")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--scope", choices=("project", "global"), default="project", help="Installation scope")
    common.add_argument(
        "-a",
        "--agent",
        action="append",
        default=None,
        help=f"Target agent(s) ({', '.join(sorted(AGENT_PATHS))}). Defaults to 'agents' (.agents/skills).",
    )
    common.add_argument("--project-dir", type=Path, default=Path.cwd(), help="Project root for project scope")
    common.add_argument("--target-dir", type=Path, default=None, help="Explicit target skills directory")
    common.add_argument("--home-dir", type=Path, default=None, help="Override home directory (primarily for tests)")

    sub = parser.add_subparsers(dest="command", required=True)

    p_inst = sub.add_parser("install", parents=[common], help="Install router or full mode")
    p_inst.add_argument("--mode", choices=("router", "full"), default="router")
    p_inst.add_argument("--force", action="store_true", help="Allow overwriting conflicting or modified files")
    p_inst.add_argument("--replace-mode", action="store_true", help="Replace previously installed mode cleanly")
    p_inst.add_argument("--backup", action="store_true", help="Back up existing targets before modifying")
    p_inst.add_argument("--backup-dir", type=Path, default=None, help="Custom backup root directory")

    p_upd = sub.add_parser("update", parents=[common], help="Update managed installation")
    p_upd.add_argument("--mode", choices=("router", "full"), default=None)
    p_upd.add_argument("--force", action="store_true")
    p_upd.add_argument("--backup", action="store_true")
    p_upd.add_argument("--backup-dir", type=Path, default=None)

    p_un = sub.add_parser("uninstall", parents=[common], help="Selectively uninstall managed skills")
    p_un.add_argument("--mode", choices=("router", "full"), default=None)
    p_un.add_argument("--skill", action="append", default=None, help="Uninstall specific managed unit(s)")
    p_un.add_argument("--backup", action="store_true")
    p_un.add_argument("--backup-dir", type=Path, default=None)

    sub.add_parser("status", parents=[common], help="Show installation status and third-party isolation")
    sub.add_parser("verify", parents=[common], help="Verify checksums and structure of installed files")

    p_bak = sub.add_parser("backup", parents=[common], help="Create a backup of currently managed units")
    p_bak.add_argument("--backup-dir", type=Path, default=None)

    p_res = sub.add_parser("restore", parents=[common], help="Restore managed units from a backup directory")
    p_res.add_argument("--from-backup", type=Path, required=True, help="Backup snapshot directory")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "agent", None) is None:
        args.agent = ["agents"]
    dist_root = args.dist_dir.resolve()

    if args.command == "install":
        return cmd_install(args, dist_root)
    if args.command == "update":
        return cmd_update(args, dist_root)
    if args.command == "uninstall":
        return cmd_uninstall(args)
    if args.command == "status":
        return cmd_status(args)
    if args.command == "verify":
        return cmd_verify(args)
    if args.command == "backup":
        return cmd_backup(args)
    if args.command == "restore":
        return cmd_restore(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
