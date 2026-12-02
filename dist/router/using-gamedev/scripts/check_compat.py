#!/usr/bin/env python3
"""Detect project engine, pinned version, and local toolchain compatibility."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import sys


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def detect_project(project_dir: Path) -> dict:
    result = {
        "project_dir": str(project_dir),
        "engine": "unknown",
        "pinned_version": None,
        "signal": None,
        "cli_available": False,
        "cli_path": None,
        "notes": [],
    }
    if not project_dir.is_dir():
        result["notes"].append("Target directory does not exist.")
        return result

    godot_proj = project_dir / "project.godot"
    if godot_proj.is_file():
        txt = _read_text(godot_proj)
        m = re.search(r'config/features=PackedStringArray\(([^)]+)\)', txt)
        cli = shutil.which("godot") or shutil.which("godot4")
        result.update({
            "engine": "godot",
            "pinned_version": m[1].replace('"', "").strip() if m else None,
            "signal": "project.godot",
            "cli_available": bool(cli),
            "cli_path": cli,
        })
        return result

    unity_ver = project_dir / "ProjectSettings" / "ProjectVersion.txt"
    if (project_dir / "Assets").is_dir() and unity_ver.is_file():
        txt = _read_text(unity_ver)
        m = re.search(r"m_EditorVersion:\s*(\S+)", txt)
        cli = shutil.which("unity") or shutil.which("Unity")
        result.update({
            "engine": "unity",
            "pinned_version": m[1] if m else None,
            "signal": "ProjectSettings/ProjectVersion.txt",
            "cli_available": bool(cli),
            "cli_path": cli,
        })
        return result

    uprojects = list(project_dir.glob("*.uproject"))
    if uprojects:
        try:
            data = json.loads(_read_text(uprojects[0]) or "{}")
        except json.JSONDecodeError:
            data = {}
        cli = shutil.which("UnrealEditor-Cmd") or shutil.which("UE4Editor-Cmd")
        result.update({
            "engine": "unreal",
            "pinned_version": str(data.get("EngineAssociation")) if data.get("EngineAssociation") else None,
            "signal": uprojects[0].name,
            "cli_available": bool(cli),
            "cli_path": cli,
        })
        return result

    go_mod = project_dir / "go.mod"
    if go_mod.is_file() and "github.com/hajimehoshi/ebiten/v2" in _read_text(go_mod):
        m = re.search(r"github\.com/hajimehoshi/ebiten/v2\s+(v[\d.]+)", _read_text(go_mod))
        cli = shutil.which("go")
        result.update({
            "engine": "ebitengine",
            "pinned_version": m[1] if m else None,
            "signal": "go.mod",
            "cli_available": bool(cli),
            "cli_path": cli,
        })
        return result

    cargo_toml = project_dir / "Cargo.toml"
    if cargo_toml.is_file() and re.search(r'(?m)^\s*bevy\s*=', _read_text(cargo_toml)):
        m = re.search(r'(?m)^\s*bevy\s*=\s*(?:"([^"]+)"|\{[^}]*version\s*=\s*"([^"]+)")', _read_text(cargo_toml))
        cli = shutil.which("cargo")
        result.update({
            "engine": "bevy",
            "pinned_version": (m[1] or m[2]) if m else None,
            "signal": "Cargo.toml",
            "cli_available": bool(cli),
            "cli_path": cli,
        })
        return result

    pkg_json = project_dir / "package.json"
    if pkg_json.is_file():
        try:
            pkg = json.loads(_read_text(pkg_json) or "{}")
        except json.JSONDecodeError:
            pkg = {}
        deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
        for dep, eng in (("phaser", "phaser"), ("pixi.js", "pixijs"), ("three", "threejs")):
            if dep in deps:
                cli = shutil.which("node")
                result.update({
                    "engine": eng,
                    "pinned_version": str(deps[dep]),
                    "signal": f"package.json ({dep})",
                    "cli_available": bool(cli),
                    "cli_path": cli,
                })
                return result

    if (project_dir / "game.project").is_file():
        result.update({"engine": "defold", "signal": "game.project"})
        return result

    if list(project_dir.glob("*.project.json")) or list(project_dir.glob("*.rbxl*")):
        cli = shutil.which("rojo")
        result.update({"engine": "roblox", "signal": "Rojo/place", "cli_available": bool(cli), "cli_path": cli})
        return result

    if (project_dir / "conf.lua").is_file() or (project_dir / "main.lua").is_file():
        cli = shutil.which("love")
        result.update({"engine": "love2d", "signal": "conf.lua/main.lua", "cli_available": bool(cli), "cli_path": cli})
        return result

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("."), help="Target project directory")
    args = parser.parse_args()
    print(json.dumps(detect_project(args.project.resolve()), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
