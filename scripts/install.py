#!/usr/bin/env python3
"""Universal, portable, non-interactive installer for gamedev-agent-skills.

Defaults to a single-command global Router installation that automatically
detects installed AI coding agents and their official discovery directories,
stores one shared canonical copy in ~/.agents/skills/, and links (symlink or
Windows directory junction, falling back to verified copy) into every distinct
compatible agent discovery directory without duplicate registrations or
touching third-party skills.

Pure Python 3.10+ standard library.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
import shutil
import stat
import sys
from pathlib import Path
from typing import Callable, NamedTuple

REPO_ROOT = Path(__file__).resolve().parent.parent
MANAGED_FILE = ".gamedev-skills-managed.json"
REGISTRY_FILE = ".gamedev-skills-registry.json"
BACKUP_DIR_NAME = ".gamedev-skills-backups"


class AgentSpec(NamedTuple):
    id: str
    display_name: str
    project_skills_dir: str
    global_dir_fn: Callable[[Path, dict[str, str]], Path | None]
    detect_fn: Callable[[Path, Path, dict[str, str]], bool]
    aliases: tuple[str, ...] = ()
    reads_canonical_globally: bool = False
    note: str = ""


def _xdg_config(home: Path, env: dict[str, str]) -> Path:
    val = env.get("XDG_CONFIG_HOME", "").strip()
    return Path(val) if val else (home / ".config")


def _claude_home(home: Path, env: dict[str, str]) -> Path:
    val = env.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(val) if val else (home / ".claude")


def _codex_home(home: Path, env: dict[str, str]) -> Path:
    val = env.get("CODEX_HOME", "").strip()
    return Path(val) if val else (home / ".codex")


def _appdata(home: Path, env: dict[str, str]) -> Path:
    val = env.get("APPDATA", "").strip()
    return Path(val) if val else (home / "AppData" / "Roaming")


def _pkg_has_dep(pkg_json: Path, dep: str) -> bool:
    if not pkg_json.is_file():
        return False
    try:
        data = json.loads(pkg_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return bool((data.get("dependencies") or {}).get(dep) or (data.get("devDependencies") or {}).get(dep))


def _detect_gemini_cli(home: Path, _proj: Path, _env: dict[str, str]) -> bool:
    g = home / ".gemini"
    return any(
        (g / marker).exists()
        for marker in ("settings.json", "oauth_creds.json", "GEMINI.md", "skills", "gemini-cli")
    )


AGENT_SPECS: tuple[AgentSpec, ...] = (
    # Agents that read ~/.agents/skills natively in global scope
    AgentSpec(
        id="codex",
        display_name="OpenAI Codex",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".agents" / "skills",
        detect_fn=lambda h, p, e: _codex_home(h, e).exists() or (os.name != "nt" and Path("/etc/codex").exists()),
        reads_canonical_globally=True,
    ),
    AgentSpec(
        id="warp",
        display_name="Warp",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".agents" / "skills",
        detect_fn=lambda h, p, e: (h / ".warp").exists(),
        reads_canonical_globally=True,
    ),
    AgentSpec(
        id="zed",
        display_name="Zed",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".agents" / "skills",
        detect_fn=lambda h, p, e: (_xdg_config(h, e) / "zed").exists() or (_appdata(h, e) / "Zed").exists(),
        reads_canonical_globally=True,
    ),
    AgentSpec(
        id="pi",
        display_name="Pi",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".agents" / "skills",
        detect_fn=lambda h, p, e: (h / ".pi" / "agent").exists(),
        reads_canonical_globally=True,
    ),
    AgentSpec(
        id="kimi-code-cli",
        display_name="Kimi Code CLI",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".agents" / "skills",
        detect_fn=lambda h, p, e: (h / ".kimi-code").exists() or (h / ".kimi").exists(),
        reads_canonical_globally=True,
    ),
    # Agents with dedicated global discovery directories
    AgentSpec(
        id="antigravity",
        display_name="Antigravity",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".gemini" / "config" / "skills",
        detect_fn=lambda h, p, e: (h / ".gemini" / "antigravity").exists() or (h / ".gemini" / "config").exists(),
    ),
    AgentSpec(
        id="claude-code",
        display_name="Claude Code",
        aliases=("claude",),
        project_skills_dir=".claude/skills",
        global_dir_fn=lambda h, e: _claude_home(h, e) / "skills",
        detect_fn=lambda h, p, e: _claude_home(h, e).exists(),
    ),
    AgentSpec(
        id="cursor",
        display_name="Cursor",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".cursor" / "skills",
        detect_fn=lambda h, p, e: (h / ".cursor").exists(),
    ),
    AgentSpec(
        id="gemini-cli",
        display_name="Gemini CLI",
        aliases=("gemini",),
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".gemini" / "skills",
        detect_fn=_detect_gemini_cli,
    ),
    AgentSpec(
        id="github-copilot",
        display_name="GitHub Copilot",
        aliases=("copilot",),
        project_skills_dir=".github/skills",
        global_dir_fn=lambda h, e: h / ".copilot" / "skills",
        detect_fn=lambda h, p, e: (h / ".copilot").exists(),
    ),
    AgentSpec(
        id="cline",
        display_name="Cline",
        project_skills_dir=".cline/skills",
        global_dir_fn=lambda h, e: h / ".cline" / "skills",
        detect_fn=lambda h, p, e: (h / ".cline").exists(),
    ),
    AgentSpec(
        id="kiro-cli",
        display_name="Kiro",
        aliases=("kiro",),
        project_skills_dir=".kiro/skills",
        global_dir_fn=lambda h, e: h / ".kiro" / "skills",
        detect_fn=lambda h, p, e: (h / ".kiro").exists(),
    ),
    AgentSpec(
        id="windsurf",
        display_name="Windsurf",
        project_skills_dir=".windsurf/skills",
        global_dir_fn=lambda h, e: h / ".codeium" / "windsurf" / "skills",
        detect_fn=lambda h, p, e: (h / ".codeium" / "windsurf").exists(),
    ),
    AgentSpec(
        id="devin",
        display_name="Devin Desktop",
        project_skills_dir=".devin/skills",
        global_dir_fn=lambda h, e: _xdg_config(h, e) / "devin" / "skills",
        detect_fn=lambda h, p, e: (_xdg_config(h, e) / "devin").exists(),
    ),
    AgentSpec(
        id="opencode",
        display_name="OpenCode",
        project_skills_dir=".opencode/skills",
        global_dir_fn=lambda h, e: _xdg_config(h, e) / "opencode" / "skills",
        detect_fn=lambda h, p, e: (_xdg_config(h, e) / "opencode").exists(),
    ),
    AgentSpec(
        id="omp",
        display_name="Oh My Pi (omp)",
        project_skills_dir=".omp/skills",
        global_dir_fn=lambda h, e: h / ".omp" / "agent" / "skills",
        detect_fn=lambda h, p, e: (h / ".omp").exists(),
    ),
    AgentSpec(
        id="roo",
        display_name="Roo Code",
        project_skills_dir=".roo/skills",
        global_dir_fn=lambda h, e: h / ".roo" / "skills",
        detect_fn=lambda h, p, e: (h / ".roo").exists(),
    ),
    AgentSpec(
        id="trae",
        display_name="Trae",
        project_skills_dir=".trae/skills",
        global_dir_fn=lambda h, e: h / ".trae" / "skills",
        detect_fn=lambda h, p, e: (h / ".trae").exists(),
    ),
    AgentSpec(
        id="continue",
        display_name="Continue",
        project_skills_dir=".continue/skills",
        global_dir_fn=lambda h, e: h / ".continue" / "skills",
        detect_fn=lambda h, p, e: (h / ".continue").exists() or (p / ".continue").exists(),
    ),
    AgentSpec(
        id="augment",
        display_name="Augment",
        project_skills_dir=".augment/skills",
        global_dir_fn=lambda h, e: h / ".augment" / "skills",
        detect_fn=lambda h, p, e: (h / ".augment").exists(),
    ),
    AgentSpec(
        id="droid",
        display_name="Droid (Factory)",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".factory" / "skills",
        detect_fn=lambda h, p, e: (h / ".factory").exists(),
    ),
    AgentSpec(
        id="goose",
        display_name="Goose",
        project_skills_dir=".goose/skills",
        global_dir_fn=lambda h, e: _xdg_config(h, e) / "goose" / "skills",
        detect_fn=lambda h, p, e: (_xdg_config(h, e) / "goose").exists(),
    ),
    AgentSpec(
        id="amp",
        display_name="Amp",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: _xdg_config(h, e) / "agents" / "skills",
        detect_fn=lambda h, p, e: (_xdg_config(h, e) / "amp").exists(),
    ),
    AgentSpec(
        id="junie",
        display_name="Junie",
        project_skills_dir=".junie/skills",
        global_dir_fn=lambda h, e: h / ".junie" / "skills",
        detect_fn=lambda h, p, e: (h / ".junie").exists(),
    ),
    AgentSpec(
        id="kilo",
        display_name="Kilo Code",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: h / ".kilo" / "skills",
        detect_fn=lambda h, p, e: (h / ".kilo").exists() or (h / ".kilocode").exists(),
    ),
    AgentSpec(
        id="qwen-code",
        display_name="Qwen Code",
        project_skills_dir=".qwen/skills",
        global_dir_fn=lambda h, e: h / ".qwen" / "skills",
        detect_fn=lambda h, p, e: (h / ".qwen").exists(),
    ),
    # Project-only environments (detected to report incompatibility with global scope)
    AgentSpec(
        id="eve",
        display_name="Eve",
        project_skills_dir="agent/skills",
        global_dir_fn=lambda h, e: None,
        detect_fn=lambda h, p, e: (p / "agent").exists() and _pkg_has_dep(p / "package.json", "eve"),
        note="project-only discovery (no global skills directory)",
    ),
    AgentSpec(
        id="replit",
        display_name="Replit",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: None,
        detect_fn=lambda h, p, e: (p / ".replit").exists(),
        note="project-only discovery (no global skills directory)",
    ),
    AgentSpec(
        id="promptscript",
        display_name="PromptScript",
        project_skills_dir=".agents/skills",
        global_dir_fn=lambda h, e: None,
        detect_fn=lambda h, p, e: (p / ".promptscript").exists() or (p / "promptscript.yaml").exists(),
        note="project-only discovery (no global skills directory)",
    ),
)

AGENT_BY_NAME: dict[str, AgentSpec] = {}
for _spec in AGENT_SPECS:
    AGENT_BY_NAME[_spec.id] = _spec
    for _alias in _spec.aliases:
        AGENT_BY_NAME[_alias] = _spec

CANONICAL_AGENT_ALIASES = frozenset({"agents", "universal"})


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


def safe_unit_entry(target_dir: Path, name: str) -> Path:
    """Resolve direct child entry under target_dir without following a final symlink/junction."""
    validate_skill_name(name)
    root_resolved = target_dir.resolve()
    entry = root_resolved / name
    if entry.parent != root_resolved:
        raise ValueError(f"Unsafe unit entry path: {name!r}")
    return entry


def is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    if hasattr(os.path, "isjunction") and os.path.isjunction(path):
        return True
    if os.name == "nt" and path.exists():
        try:
            attrs = os.lstat(path).st_file_attributes
            return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except OSError:
            return False
    return False


def safe_remove_entry(path: Path) -> None:
    if not path.exists() and not is_link_or_junction(path):
        return
    if path.is_symlink():
        path.unlink()
    elif is_link_or_junction(path):
        os.rmdir(path)
    elif path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def create_dir_link(canonical_unit: Path, link_path: Path) -> str | None:
    """Link link_path -> canonical_unit. Returns 'symlink', 'junction', or None."""
    link_path.parent.mkdir(parents=True, exist_ok=True)
    if link_path.exists() or is_link_or_junction(link_path):
        safe_remove_entry(link_path)

    canon_real = canonical_unit.resolve()
    try:
        if os.name == "nt":
            os.symlink(str(canon_real), str(link_path), target_is_directory=True)
        else:
            rel_target = os.path.relpath(canon_real, start=link_path.parent.resolve())
            os.symlink(rel_target, str(link_path), target_is_directory=True)
        return "symlink"
    except OSError:
        if os.name == "nt":
            try:
                import _winapi  # type: ignore[attr-defined]

                _winapi.CreateJunction(str(canon_real), str(link_path))
                return "junction"
            except Exception:
                return None
        return None


def get_effective_env(home_dir: Path | None) -> dict[str, str]:
    """Keep tests with --home-dir completely isolated from host environment overrides."""
    if home_dir is not None:
        return {}
    return dict(os.environ)


def get_canonical_dir(scope: str, project_dir: Path, home_dir: Path | None) -> Path:
    if scope == "project":
        return (project_dir.resolve() / ".agents" / "skills").resolve()
    home = (home_dir or Path.home()).resolve()
    return (home / ".agents" / "skills").resolve()


class TargetPlan(NamedTuple):
    target_dir: Path
    agents: list[str]
    is_canonical: bool


class IncompatibleReport(NamedTuple):
    agent_id: str
    display_name: str
    reason: str


def plan_targets(
    scope: str,
    requested_agents: list[str] | None,
    project_dir: Path,
    target_dir: Path | None,
    home_dir: Path | None,
) -> tuple[Path, list[TargetPlan], list[IncompatibleReport], list[str]]:
    """Return (canonical_dir, deduplicated TargetPlans, incompatible_agents, detected_agent_ids)."""
    home = (home_dir or Path.home()).resolve()
    proj = project_dir.resolve()
    env = get_effective_env(home_dir)
    canonical_dir = get_canonical_dir(scope, proj, home_dir)

    if target_dir is not None:
        t = target_dir.resolve()
        return t, [TargetPlan(target_dir=t, agents=["custom-target"], is_canonical=True)], [], []

    detected_ids: list[str] = []
    incompatible: list[IncompatibleReport] = []
    dir_to_agents: dict[Path, list[str]] = {}
    seen_agent_ids: set[str] = set()

    def _add_dir(d: Path, label: str) -> None:
        try:
            key = d.resolve()
        except OSError:
            key = d
        bucket = dir_to_agents.setdefault(key, [])
        if label not in bucket:
            bucket.append(label)

    if not requested_agents or requested_agents == ["auto"]:
        if scope == "global":
            for spec in AGENT_SPECS:
                if not spec.detect_fn(home, proj, env):
                    continue
                detected_ids.append(spec.id)
                gdir = spec.global_dir_fn(home, env)
                if gdir is None:
                    incompatible.append(
                        IncompatibleReport(spec.id, spec.display_name, spec.note or "no global skills directory")
                    )
                    continue
                _add_dir(gdir, spec.id)
        else:
            # In project scope, only attach non-.agents project dirs that already exist in proj
            for spec in AGENT_SPECS:
                if spec.project_skills_dir == ".agents/skills":
                    continue
                agent_root = proj / Path(spec.project_skills_dir).parts[0]
                if spec.project_skills_dir == ".github/skills":
                    if (proj / ".github" / "skills").exists():
                        detected_ids.append(spec.id)
                        _add_dir(proj / spec.project_skills_dir, spec.id)
                elif agent_root.exists():
                    detected_ids.append(spec.id)
                    _add_dir(proj / spec.project_skills_dir, spec.id)

        _add_dir(canonical_dir, "shared-canonical")
    else:
        for req in requested_agents:
            if req in CANONICAL_AGENT_ALIASES:
                _add_dir(canonical_dir, req)
                continue
            if req not in AGENT_BY_NAME:
                valid = sorted(set(AGENT_BY_NAME) | CANONICAL_AGENT_ALIASES | {"auto"})
                raise ValueError(f"Unknown agent {req!r}. Valid: {', '.join(valid)}")
            spec = AGENT_BY_NAME[req]
            if spec.id in seen_agent_ids:
                continue
            seen_agent_ids.add(spec.id)
            if scope == "global":
                gdir = spec.global_dir_fn(home, env)
                if gdir is None:
                    incompatible.append(
                        IncompatibleReport(spec.id, spec.display_name, spec.note or "no global skills directory")
                    )
                    continue
                _add_dir(gdir, spec.id)
            else:
                _add_dir(proj / spec.project_skills_dir, spec.id)

    plans: list[TargetPlan] = []
    canon_resolved = canonical_dir.resolve()
    if canon_resolved in dir_to_agents:
        plans.append(TargetPlan(target_dir=canon_resolved, agents=dir_to_agents.pop(canon_resolved), is_canonical=True))
    for d in sorted(dir_to_agents):
        plans.append(TargetPlan(target_dir=d, agents=dir_to_agents[d], is_canonical=False))

    return canonical_dir, plans, incompatible, detected_ids


def collect_package_units(mode: str, dist_root: Path) -> tuple[dict, dict[str, Path]]:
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


def load_json_if_file(path: Path) -> dict | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, indent=2, sort_keys=False) + "\n").encode("utf-8"))


def load_managed(target_dir: Path) -> dict | None:
    return load_json_if_file(target_dir / MANAGED_FILE)


def save_managed(target_dir: Path, data: dict) -> None:
    save_json(target_dir / MANAGED_FILE, data)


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
        src = safe_unit_entry(target_dir, name)
        if src.exists() and not is_link_or_junction(src):
            shutil.copytree(src, dest / name, symlinks=False)
            backed_up.append(name)

    managed_file = target_dir / MANAGED_FILE
    if managed_file.is_file():
        shutil.copy2(managed_file, dest / MANAGED_FILE)

    save_json(
        dest / "backup-manifest.json",
        {"created_utc": stamp, "target_dir": str(target_dir), "units": backed_up},
    )
    return dest


def copy_unit_verified(src_dir: Path, dst_dir: Path) -> dict[str, str]:
    src_resolved = src_dir.resolve()
    hashes: dict[str, str] = {}
    safe_remove_entry(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)

    for item in sorted(src_dir.rglob("*")):
        if item.is_symlink():
            real_target = item.resolve()
            if not real_target.is_relative_to(src_resolved):
                raise ValueError(f"Refusing symlink escaping source unit: {item}")
        if item.is_dir():
            continue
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


def _existing_entry_points_to(entry: Path, target_dir: Path) -> bool:
    if not (entry.exists() or is_link_or_junction(entry)):
        return False
    try:
        return entry.resolve() == target_dir.resolve()
    except OSError:
        return False


def _prepare_target_for_install(
    target_dir: Path,
    units: dict[str, Path],
    canonical_dir: Path,
    mode: str,
    replace_mode: bool,
    force: bool,
    backup: bool,
    backup_dir: Path | None,
) -> tuple[bool, str, dict]:
    managed = load_managed(target_dir)
    managed_units: dict = managed.get("units", {}) if managed else {}

    if managed and managed.get("mode") != mode and managed_units:
        if not (replace_mode or force):
            return (
                False,
                f"mode '{managed.get('mode')}' is already installed (use --replace-mode or --force)",
                managed_units,
            )
        if backup:
            create_backup(target_dir, list(managed_units.keys()), backup_dir)
        for old_name in sorted(managed_units.keys()):
            old_dir = safe_unit_entry(target_dir, old_name)
            safe_remove_entry(old_dir)
        managed_units = {}

    unmanaged_conflicts: list[str] = []
    modified_conflicts: list[str] = []
    for name in sorted(units.keys()):
        dest = safe_unit_entry(target_dir, name)
        if dest.exists() or is_link_or_junction(dest):
            if (
                target_dir.resolve() != canonical_dir.resolve()
                and is_link_or_junction(dest)
                and _existing_entry_points_to(dest, canonical_dir / name)
                and (canonical_dir / name).exists()
            ):
                continue
            if name not in managed_units:
                unmanaged_conflicts.append(name)
            else:
                info = managed_units[name]
                if info.get("kind", "copy") == "copy":
                    mods = detect_local_modifications(dest, info.get("files", {}))
                    if mods:
                        modified_conflicts.append(f"{name} ({len(mods)} changed file(s))")

    if (unmanaged_conflicts or modified_conflicts) and not force:
        parts: list[str] = []
        if unmanaged_conflicts:
            parts.append(f"unmanaged existing skill(s): {', '.join(unmanaged_conflicts)}")
        if modified_conflicts:
            parts.append(f"locally modified skill(s): {', '.join(modified_conflicts)}")
        return False, "; ".join(parts), managed_units

    if backup and (unmanaged_conflicts or modified_conflicts or managed_units):
        to_backup = [n for n in units if (target_dir / n).exists() and not is_link_or_junction(target_dir / n)]
        if to_backup:
            create_backup(target_dir, to_backup, backup_dir)

    return True, "ok", managed_units


def _list_third_party(target_dir: Path, managed_names: set[str]) -> list[str]:
    if not target_dir.is_dir():
        return []
    out: list[str] = []
    for entry in sorted(target_dir.iterdir()):
        if entry.name in (MANAGED_FILE, REGISTRY_FILE, BACKUP_DIR_NAME):
            continue
        if (entry.is_dir() or is_link_or_junction(entry)) and entry.name not in managed_names:
            out.append(entry.name)
    return out


def cmd_install(args: argparse.Namespace, dist_root: Path) -> int:
    meta, units = collect_package_units(args.mode, dist_root)
    canonical_dir, plans, incompatible, detected_ids = plan_targets(
        args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir
    )

    is_auto_multi = args.target_dir is None and (not args.agent or args.agent == ["auto"])
    canonical_plan = next((p for p in plans if p.is_canonical), None)
    canonical_available = False

    served_reports: list[dict] = []
    conflict_reports: list[dict] = []
    registry_destinations: list[dict] = []

    if canonical_plan is not None and not args.copy:
        canonical_dir.mkdir(parents=True, exist_ok=True)
        ok, msg, _ = _prepare_target_for_install(
            canonical_dir,
            units,
            canonical_dir,
            args.mode,
            args.replace_mode,
            args.force,
            args.backup,
            args.backup_dir,
        )
        if not ok:
            print(f"CONFLICT in {canonical_dir}: {msg}. Refusing to overwrite without --force.", file=sys.stderr)
            return 1

        new_units_meta: dict[str, dict] = {}
        for name, src_dir in units.items():
            dst_dir = safe_unit_entry(canonical_dir, name)
            file_hashes = copy_unit_verified(src_dir, dst_dir)
            new_units_meta[name] = {"kind": "copy", "file_count": len(file_hashes), "files": file_hashes}

        save_managed(
            canonical_dir,
            {
                "schema_version": 2,
                "managed_by": "gamedev-agent-skills",
                "mode": args.mode,
                "distribution_version": meta["distribution_version"],
                "upstream_commit": meta["upstream_commit"],
                "canonical_dir": str(canonical_dir),
                "units": new_units_meta,
            },
        )
        canonical_available = True
        tp = _list_third_party(canonical_dir, set(new_units_meta))
        served_reports.append(
            {
                "target_dir": str(canonical_dir),
                "agents": canonical_plan.agents,
                "method": "canonical-copy",
                "units": len(new_units_meta),
                "third_party_preserved": len(tp),
            }
        )
        registry_destinations.append(
            {"target_dir": str(canonical_dir), "agents": canonical_plan.agents, "method": "canonical-copy"}
        )

    for plan in plans:
        if plan.is_canonical and canonical_available:
            continue
        tdir = plan.target_dir
        try:
            tdir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            incompatible.append(
                IncompatibleReport(", ".join(plan.agents), ", ".join(plan.agents), f"target not writable: {exc}")
            )
            continue

        ok, msg, _ = _prepare_target_for_install(
            tdir, units, canonical_dir, args.mode, args.replace_mode, args.force, args.backup, args.backup_dir
        )
        if not ok:
            conflict_reports.append({"target_dir": str(tdir), "agents": plan.agents, "reason": msg})
            print(
                f"CONFLICT in {tdir} ({', '.join(plan.agents)}): {msg}. Third-party/modified files preserved.",
                file=sys.stderr,
            )
            if not is_auto_multi:
                return 1
            continue

        new_units_meta = {}
        methods_used: set[str] = set()
        for name, src_dir in units.items():
            dst_dir = safe_unit_entry(tdir, name)
            canon_unit = canonical_dir / name
            linked_kind: str | None = None
            if canonical_available and not args.copy and canon_unit.is_dir():
                linked_kind = create_dir_link(canon_unit, dst_dir)
            if linked_kind is not None:
                methods_used.add(linked_kind)
                new_units_meta[name] = {
                    "kind": linked_kind,
                    "target": str(canon_unit.resolve()),
                    "file_count": len(list(src_dir.rglob("*"))),
                }
            else:
                methods_used.add("copy")
                file_hashes = copy_unit_verified(src_dir, dst_dir)
                new_units_meta[name] = {"kind": "copy", "file_count": len(file_hashes), "files": file_hashes}

        save_managed(
            tdir,
            {
                "schema_version": 2,
                "managed_by": "gamedev-agent-skills",
                "mode": args.mode,
                "distribution_version": meta["distribution_version"],
                "upstream_commit": meta["upstream_commit"],
                "canonical_dir": str(canonical_dir),
                "units": new_units_meta,
            },
        )
        method_label = "+".join(sorted(methods_used))
        tp = _list_third_party(tdir, set(new_units_meta))
        served_reports.append(
            {
                "target_dir": str(tdir),
                "agents": plan.agents,
                "method": method_label,
                "units": len(new_units_meta),
                "third_party_preserved": len(tp),
            }
        )
        registry_destinations.append({"target_dir": str(tdir), "agents": plan.agents, "method": method_label})

    if registry_destinations and args.target_dir is None:
        save_json(
            canonical_dir / REGISTRY_FILE,
            {
                "schema_version": 2,
                "managed_by": "gamedev-agent-skills",
                "scope": args.scope,
                "mode": args.mode,
                "distribution_version": meta["distribution_version"],
                "upstream_commit": meta["upstream_commit"],
                "destinations": registry_destinations,
            },
        )

    print(
        f"Installed mode={args.mode} (scope={args.scope}, version={meta['distribution_version']}, "
        f"{len(units)} unit(s) per target)"
    )
    print(f"Detected agents ({len(detected_ids)}): {', '.join(detected_ids) if detected_ids else 'none (canonical shared dir used)'}")
    for rep in served_reports:
        print(
            f"  SERVED [{rep['method']}] {rep['target_dir']} <- agents: {', '.join(rep['agents'])} "
            f"(third-party preserved: {rep['third_party_preserved']})"
        )
    for inc in incompatible:
        print(f"  INCOMPATIBLE {inc.agent_id} ({inc.display_name}): {inc.reason}")
    for conf in conflict_reports:
        print(f"  SKIPPED_CONFLICT {conf['target_dir']} ({', '.join(conf['agents'])}): {conf['reason']}")

    if not served_reports:
        return 1
    if conflict_reports and not is_auto_multi:
        return 1
    return 0


def _discover_managed_dirs(
    scope: str,
    requested_agents: list[str] | None,
    project_dir: Path,
    target_dir: Path | None,
    home_dir: Path | None,
) -> tuple[Path, list[Path]]:
    canonical_dir, plans, _, _ = plan_targets(scope, requested_agents, project_dir, target_dir, home_dir)
    found: list[Path] = []
    seen: set[Path] = set()

    def _add(p: Path) -> None:
        try:
            rp = p.resolve()
        except OSError:
            rp = p
        if rp not in seen:
            seen.add(rp)
            found.append(rp)

    reg = load_json_if_file(canonical_dir / REGISTRY_FILE)
    if reg and target_dir is None and (not requested_agents or requested_agents == ["auto"]):
        for dest in reg.get("destinations", []):
            p = Path(dest["target_dir"])
            if p.is_dir():
                _add(p)

    for plan in plans:
        if plan.target_dir.is_dir():
            _add(plan.target_dir)

    canon_r = canonical_dir.resolve()
    ordered = [p for p in found if p != canon_r]
    if canon_r in found:
        ordered.append(canon_r)
    return canonical_dir, ordered


def cmd_update(args: argparse.Namespace, dist_root: Path) -> int:
    canonical_dir, dirs = _discover_managed_dirs(
        args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir
    )
    reg = load_json_if_file(canonical_dir / REGISTRY_FILE)
    detected_mode = args.mode or (reg.get("mode") if reg else None)
    if not detected_mode:
        for d in dirs:
            m = load_managed(d)
            if m:
                detected_mode = m.get("mode")
                break
    if not detected_mode:
        print(f"No gamedev-agent-skills installation found in scope={args.scope}", file=sys.stderr)
        return 1

    ns = argparse.Namespace(
        mode=detected_mode,
        scope=args.scope,
        agent=args.agent,
        project_dir=args.project_dir,
        target_dir=args.target_dir,
        home_dir=args.home_dir,
        copy=args.copy,
        force=args.force,
        replace_mode=True,
        backup=args.backup,
        backup_dir=args.backup_dir,
    )
    return cmd_install(ns, dist_root)


def cmd_uninstall(args: argparse.Namespace) -> int:
    canonical_dir, dirs = _discover_managed_dirs(
        args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir
    )
    total_removed = 0
    for target_dir in dirs:
        managed = load_managed(target_dir)
        if not managed:
            continue
        if args.mode and managed.get("mode") != args.mode:
            print(f"Skipping {target_dir}: installed mode is '{managed.get('mode')}', requested '{args.mode}'.")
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
            create_backup(target_dir, selected, args.backup_dir)

        removed: list[str] = []
        for name in selected:
            unit_dir = safe_unit_entry(target_dir, name)
            if unit_dir.exists() or is_link_or_junction(unit_dir):
                safe_remove_entry(unit_dir)
                removed.append(name)
            units.pop(name, None)

        if units:
            managed["units"] = units
            save_managed(target_dir, managed)
        else:
            mpath = target_dir / MANAGED_FILE
            if mpath.is_file():
                mpath.unlink()
        total_removed += len(removed)
        print(f"Uninstalled {len(removed)} managed unit(s) from {target_dir}")

    reg_path = canonical_dir / REGISTRY_FILE
    if reg_path.is_file() and not args.skill:
        canon_managed = load_managed(canonical_dir)
        if not canon_managed:
            reg_path.unlink()

    if total_removed == 0:
        print(f"Nothing managed by gamedev-agent-skills to uninstall (scope={args.scope}).")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    canonical_dir, plans, incompatible, detected_ids = plan_targets(
        args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir
    )
    print(f"Scope: {args.scope} | Canonical: {canonical_dir}")
    print(f"Detected agents ({len(detected_ids)}): {', '.join(detected_ids) if detected_ids else 'none'}")
    for plan in plans:
        managed = load_managed(plan.target_dir)
        managed_names = set(managed.get("units", {}).keys()) if managed else set()
        tp = _list_third_party(plan.target_dir, managed_names)
        if not managed:
            print(
                f"  NOT_INSTALLED {plan.target_dir} (agents: {', '.join(plan.agents)}, third_party: {len(tp)})"
            )
        else:
            print(
                f"  INSTALLED {plan.target_dir}: mode={managed['mode']}, version={managed['distribution_version']}, "
                f"units={len(managed_names)}, agents=[{', '.join(plan.agents)}], third_party={len(tp)}"
            )
    for inc in incompatible:
        print(f"  INCOMPATIBLE {inc.agent_id} ({inc.display_name}): {inc.reason}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    canonical_dir, dirs = _discover_managed_dirs(
        args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir
    )
    checked = 0
    all_ok = True
    for target_dir in dirs:
        managed = load_managed(target_dir)
        if not managed:
            continue
        checked += 1
        errors: list[str] = []
        for name, info in sorted(managed.get("units", {}).items()):
            unit_dir = safe_unit_entry(target_dir, name)
            kind = info.get("kind", "copy")
            if kind in ("symlink", "junction"):
                if not is_link_or_junction(unit_dir):
                    errors.append(f"{name}: expected {kind}, found non-link")
                elif not (unit_dir / "SKILL.md").is_file():
                    errors.append(f"{name}: broken {kind} target (missing SKILL.md)")
            else:
                for issue in detect_local_modifications(unit_dir, info.get("files", {})):
                    errors.append(f"{name}: {issue}")

        if managed.get("mode") == "router":
            router_dir = safe_unit_entry(target_dir, "using-gamedev")
            router_resolved = router_dir.resolve()
            skill_mds = [p for p in router_resolved.rglob("*") if p.is_file() and p.name.lower() == "skill.md"]
            if skill_mds != [router_resolved / "SKILL.md"]:
                errors.append(f"using-gamedev: unexpected SKILL.md files: {skill_mds}")
            for req in ("LICENSE", "NOTICE", "UPSTREAM.json", "references/catalog-index.md", "templates/SKILL.template.md"):
                if not safe_relpath(router_resolved, req).is_file():
                    errors.append(f"using-gamedev: missing required file {req}")

        if errors:
            all_ok = False
            print(f"FAIL {target_dir}: {len(errors)} issue(s):", file=sys.stderr)
            for err in errors[:20]:
                print(f"  - {err}", file=sys.stderr)
        else:
            print(f"PASS {target_dir}: mode={managed['mode']}, {len(managed['units'])} unit(s) verified")

    if checked == 0:
        print(f"FAIL: no managed installations found (scope={args.scope}, canonical={canonical_dir})", file=sys.stderr)
        return 1
    return 0 if all_ok else 1


def cmd_backup(args: argparse.Namespace) -> int:
    _, dirs = _discover_managed_dirs(
        args.scope, args.agent, args.project_dir, args.target_dir, args.home_dir
    )
    created = 0
    for target_dir in dirs:
        managed = load_managed(target_dir)
        if not managed:
            continue
        units = [
            name
            for name, info in managed.get("units", {}).items()
            if info.get("kind", "copy") == "copy"
        ]
        if not units:
            continue
        bpath = create_backup(target_dir, units, args.backup_dir)
        created += 1
        print(f"Backup created: {bpath}")
    if created == 0:
        print(f"Nothing managed to back up (scope={args.scope})", file=sys.stderr)
        return 1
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
        src = safe_relpath(backup_dir, name)
        dst = safe_unit_entry(target_dir, name)
        safe_remove_entry(dst)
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
    common.add_argument(
        "--scope",
        choices=("global", "project"),
        default="global",
        help="Installation scope (default: global)",
    )
    common.add_argument(
        "-a",
        "--agent",
        action="append",
        default=None,
        help="Target agent(s) or 'auto' to detect all installed compatible agents (default: auto)",
    )
    common.add_argument("--project-dir", type=Path, default=Path.cwd(), help="Project root for project scope")
    common.add_argument("--target-dir", type=Path, default=None, help="Explicit target skills directory")
    common.add_argument("--home-dir", type=Path, default=None, help="Override home directory (for isolated tests)")

    sub = parser.add_subparsers(dest="command", required=True)

    p_inst = sub.add_parser("install", parents=[common], help="Install router (default) or full mode")
    p_inst.add_argument("--mode", choices=("router", "full"), default="router")
    p_inst.add_argument("--copy", action="store_true", help="Copy files to each agent instead of linking to canonical")
    p_inst.add_argument("--force", action="store_true", help="Allow overwriting conflicting or modified files")
    p_inst.add_argument("--replace-mode", action="store_true", help="Replace previously installed mode cleanly")
    p_inst.add_argument("--backup", action="store_true", help="Back up existing targets before modifying")
    p_inst.add_argument("--backup-dir", type=Path, default=None, help="Custom backup root directory")

    p_upd = sub.add_parser("update", parents=[common], help="Update all managed destinations and detect new agents")
    p_upd.add_argument("--mode", choices=("router", "full"), default=None)
    p_upd.add_argument("--copy", action="store_true")
    p_upd.add_argument("--force", action="store_true")
    p_upd.add_argument("--backup", action="store_true")
    p_upd.add_argument("--backup-dir", type=Path, default=None)

    p_un = sub.add_parser("uninstall", parents=[common], help="Selectively uninstall managed skills")
    p_un.add_argument("--mode", choices=("router", "full"), default=None)
    p_un.add_argument("--skill", action="append", default=None, help="Uninstall specific managed unit(s)")
    p_un.add_argument("--backup", action="store_true")
    p_un.add_argument("--backup-dir", type=Path, default=None)

    sub.add_parser("status", parents=[common], help="Report detected, served, and incompatible environments")
    sub.add_parser("verify", parents=[common], help="Verify checksums, links, and structure across destinations")

    p_bak = sub.add_parser("backup", parents=[common], help="Create a backup of currently managed units")
    p_bak.add_argument("--backup-dir", type=Path, default=None)

    p_res = sub.add_parser("restore", parents=[common], help="Restore managed units from a backup directory")
    p_res.add_argument("--from-backup", type=Path, required=True, help="Backup snapshot directory")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "agent", None) is None:
        args.agent = ["auto"]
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
