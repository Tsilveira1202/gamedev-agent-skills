#!/usr/bin/env python3
"""Consolidated distribution validator and metadata metrics reporter.

Verifies:
  1. Byte-for-byte preservation of all 79 specialties and router resources.
  2. Agent Skills specification compliance for Router and Full distributions.
  3. Single discoverable SKILL.md invariant in Router distribution.
  4. Manifest SHA-256 integrity for both Router and Full distributions.
  5. Local reference, script, asset, and catalog link resolution.
  6. Reproducible build verification against a clean temporary build.
  7. Root discovery manifests (skills.sh.json & .claude-plugin/marketplace.json).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build as build_mod  # noqa: E402

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
CODE_PATH_RE = re.compile(r"`((?:references|scripts|assets|catalog|templates)/[^`\s]+)`")
YAML_VALUE_RE = re.compile(r'^\s{2}([a-z_]+):\s*["\'](.*)["\']\s*$')
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_LINES = 500


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def without_fenced_code(text: str) -> str:
    kept: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        marker = "```" if stripped.startswith("```") else "~~~" if stripped.startswith("~~~") else None
        if marker:
            fence = None if fence == marker else marker if fence is None else fence
            continue
        if fence is None:
            kept.append(line)
    return "\n".join(kept)


def local_link_target(target: str) -> str | None:
    link = target.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
    if not link or link.startswith(("http://", "https://", "mailto:", "#")):
        return None
    if "*" in link or "<" in link or ">" in link:
        return None
    if "/" not in link and not link.startswith(".") and Path(link).suffix == "":
        return None
    return link


def split_frontmatter(text: str) -> tuple[dict[str, str] | None, str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "", ""
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        return None, "", ""

    fields: dict[str, str] = {}
    key_re = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
    i = 1
    while i < end:
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#") or raw[:1] in (" ", "\t"):
            i += 1
            continue
        m = key_re.match(raw)
        if not m:
            i += 1
            continue
        key, inline = m.group(1), m.group(2).strip()
        if key in fields:
            fields[f"__duplicate__{key}"] = ""
        if inline in {">", "|", ">-", "|-", ">+", "|+"}:
            block: list[str] = []
            i += 1
            while i < end and (not lines[i].strip() or lines[i][:1] in (" ", "\t")):
                if lines[i].strip():
                    block.append(lines[i].strip())
                i += 1
            fields[key] = " ".join(block).strip()
            continue
        fields[key] = inline.strip('"\'')
        i += 1
    raw_fm = "\n".join(lines[0 : end + 1])
    body = "\n".join(lines[end + 1 :])
    return fields, raw_fm, body


def validate_skill_md(path: Path, expected_parent: str | None = None) -> list[str]:
    errors: list[str] = []
    rel = path.relative_to(REPO_ROOT).as_posix()
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if len(lines) >= MAX_LINES:
        errors.append(f"{rel}: {len(lines)} lines (must be < {MAX_LINES})")

    fields, _, body = split_frontmatter(text)
    if fields is None:
        return [f"{rel}: missing or malformed frontmatter"]

    actual = {k for k in fields if not k.startswith("__duplicate__")}
    if actual != {"name", "description"}:
        errors.append(f"{rel}: frontmatter keys {sorted(actual)} != ['description', 'name']")
    name = fields.get("name", "")
    desc = fields.get("description", "")
    if not name or len(name) > MAX_NAME or not NAME_RE.fullmatch(name):
        errors.append(f"{rel}: invalid 'name' {name!r}")
    if expected_parent and name != expected_parent:
        errors.append(f"{rel}: name {name!r} != folder {expected_parent!r}")
    if not desc or len(desc) > MAX_DESCRIPTION or "<" in desc or ">" in desc:
        errors.append(f"{rel}: invalid 'description' (len={len(desc)})")

    # Local links & resource paths
    targets = set(MD_LINK_RE.findall(without_fenced_code(body))) | set(CODE_PATH_RE.findall(body))
    for t in sorted(targets):
        link = local_link_target(t)
        if link is None:
            continue
        if "*" in link:
            continue
        # Only verify links rooted inside the skill directory
        if link.startswith(("references/", "scripts/", "assets/", "catalog/", "templates/")):
            resolved = (path.parent / link).resolve()
            if not resolved.exists():
                errors.append(f"{rel}: broken resource reference {t!r}")

    # openai.yaml if present
    oai = path.parent / "agents" / "openai.yaml"
    if oai.is_file():
        otxt = oai.read_text(encoding="utf-8")
        if not otxt.startswith("interface:\n"):
            errors.append(f"{rel}: agents/openai.yaml must start with 'interface:'")
        vals = {m.group(1): m.group(2) for m in map(YAML_VALUE_RE.match, otxt.splitlines()) if m}
        for req in ("display_name", "short_description", "default_prompt"):
            if req not in vals:
                errors.append(f"{rel}: agents/openai.yaml missing {req}")
        short = vals.get("short_description", "")
        if short and not 25 <= len(short) <= 64:
            errors.append(f"{rel}: openai.yaml short_description len={len(short)} (must be 25-64)")
        prompt = vals.get("default_prompt", "")
        if prompt and f"${name}" not in prompt:
            errors.append(f"{rel}: openai.yaml default_prompt must mention ${name}")

    return errors


def verify_manifest(root: Path) -> list[str]:
    errors: list[str] = []
    mpath = root / "manifest.json"
    if not mpath.is_file():
        return [f"{root}: missing manifest.json"]
    data = json.loads(mpath.read_text(encoding="utf-8"))
    recorded = {entry["path"]: entry for entry in data.get("files", [])}
    actual_files = sorted(
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    if set(recorded) != set(actual_files):
        missing = sorted(set(recorded) - set(actual_files))
        extra = sorted(set(actual_files) - set(recorded))
        errors.append(f"{root}: manifest file mismatch missing={missing[:5]} extra={extra[:5]}")
        return errors
    for rel in actual_files:
        p = root / rel
        if sha256_file(p) != recorded[rel]["sha256"]:
            errors.append(f"{root}: checksum mismatch for {rel}")
    return errors


def verify_preservation(repo_root: Path) -> list[str]:
    errors: list[str] = []
    up_skills = repo_root / "upstream" / "skills"
    router_cat = repo_root / "dist" / "router" / "using-gamedev" / "catalog"
    full_skills = repo_root / "dist" / "full" / "skills"

    upstream_specs = sorted(up_skills.rglob("SKILL.md"))
    if len(upstream_specs) != 79:
        errors.append(f"Expected 79 upstream specialties, found {len(upstream_specs)}")

    for spec_skill in upstream_specs:
        spec_dir = spec_skill.parent
        rel_spec = spec_dir.relative_to(up_skills)
        for item in sorted(spec_dir.rglob("*")):
            if not item.is_file() or "__pycache__" in item.parts or item.suffix == ".pyc":
                continue
            rel_item = item.relative_to(spec_dir)
            src_hash = sha256_file(item)

            # Router copy (SKILL.md -> SPECIALTY.md)
            r_target = router_cat / rel_spec / ("SPECIALTY.md" if rel_item.as_posix() == "SKILL.md" else rel_item)
            if not r_target.is_file():
                errors.append(f"Router missing preserved file: {r_target.relative_to(repo_root)}")
            elif sha256_file(r_target) != src_hash:
                errors.append(f"Router content altered: {r_target.relative_to(repo_root)}")

            # Full copy
            f_target = full_skills / rel_spec / rel_item
            if not f_target.is_file():
                errors.append(f"Full missing preserved file: {f_target.relative_to(repo_root)}")
            elif sha256_file(f_target) != src_hash:
                errors.append(f"Full content altered: {f_target.relative_to(repo_root)}")

        # Also check cross-specialty relative script paths inside SPECIALTY.md
        spec_router_md = router_cat / rel_spec / "SPECIALTY.md"
        if spec_router_md.is_file():
            txt = spec_router_md.read_text(encoding="utf-8")
            for m in re.findall(r"\.\./godot-nodes-scenes/scripts/[A-Za-z0-9_.-]+", txt):
                resolved = (spec_router_md.parent / m).resolve()
                if not resolved.is_file():
                    errors.append(f"{spec_router_md.relative_to(repo_root)}: broken relative script {m}")

    # Full router preservation
    for item in sorted((repo_root / "upstream" / "router").rglob("*")):
        if not item.is_file():
            continue
        rel = item.relative_to(repo_root / "upstream" / "router")
        f_item = repo_root / "dist" / "full" / "router" / rel
        if not f_item.is_file() or sha256_file(f_item) != sha256_file(item):
            errors.append(f"Full router mismatch: {rel}")

    return errors


def verify_router_invariants(repo_root: Path) -> list[str]:
    errors: list[str] = []
    router_dist = repo_root / "dist" / "router"
    router_skill = router_dist / "using-gamedev"

    skill_mds = sorted(p for p in router_dist.rglob("*") if p.is_file() and p.name.lower() == "skill.md")
    if skill_mds != [router_skill / "SKILL.md"]:
        errors.append(f"Router mode must have exactly one SKILL.md, found: {skill_mds}")

    errors.extend(validate_skill_md(router_skill / "SKILL.md", expected_parent="using-gamedev"))

    for req in (
        "LICENSE",
        "NOTICE",
        "UPSTREAM.json",
        "manifest.json",
        "agents/openai.yaml",
        "templates/SKILL.template.md",
        "references/catalog-index.md",
        "references/routing-table.md",
        "references/engine-detection.md",
        "references/custom-engines.md",
        "references/version-support.md",
        "scripts/batch_route.py",
        "scripts/check_compat.py",
        "scripts/telemetry.py",
        "scripts/verify_web_game.py",
    ):
        if not (router_skill / req).is_file():
            errors.append(f"using-gamedev missing required bundled file: {req}")

    # Verify every specialty appears in catalog-index.md and routing-table.md
    idx_text = (router_skill / "references" / "catalog-index.md").read_text(encoding="utf-8")
    rt_text = (router_skill / "references" / "routing-table.md").read_text(encoding="utf-8")
    for spec_md in sorted((router_skill / "catalog").rglob("SPECIALTY.md")):
        name = spec_md.parent.name
        cat = spec_md.parent.parent.name
        expected_entry = f"`catalog/{cat}/{name}/SPECIALTY.md`"
        if expected_entry not in idx_text:
            errors.append(f"catalog-index.md missing entry {expected_entry}")
        if f"`{name}`" not in rt_text:
            errors.append(f"routing-table.md missing specialty `{name}`")

    # Root discovery configs
    skills_sh = json.loads((repo_root / "skills.sh.json").read_text(encoding="utf-8"))
    if skills_sh.get("paths") != ["./dist/router"]:
        errors.append(f"skills.sh.json paths must be ['./dist/router'], got {skills_sh.get('paths')}")

    mp = json.loads((repo_root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    plugins = mp.get("plugins", [])
    if len(plugins) != 1 or plugins[0].get("skills") != ["./dist/router/using-gamedev"]:
        errors.append("Root .claude-plugin/marketplace.json must expose only ./dist/router/using-gamedev")

    return errors


def verify_reproducible_build(repo_root: Path) -> list[str]:
    errors: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dist = Path(tmp) / "dist"
        build_mod.build_all(out_dir=tmp_dist, repo_root=repo_root)
        for sub in ("router", "full"):
            real_sub = repo_root / "dist" / sub
            test_sub = tmp_dist / sub
            real_files = {p.relative_to(real_sub).as_posix(): sha256_file(p) for p in sorted(real_sub.rglob("*")) if p.is_file()}
            test_files = {p.relative_to(test_sub).as_posix(): sha256_file(p) for p in sorted(test_sub.rglob("*")) if p.is_file()}
            if real_files != test_files:
                diff_keys = sorted(set(real_files) ^ set(test_files))
                changed = sorted(k for k in (set(real_files) & set(test_files)) if real_files[k] != test_files[k])
                errors.append(f"Non-reproducible build in dist/{sub}: missing/extra={diff_keys[:5]}, diff={changed[:5]}")
    return errors


def measure_metrics(repo_root: Path) -> dict:
    full_root = repo_root / "dist" / "full"
    router_root = repo_root / "dist" / "router" / "using-gamedev"

    full_skill_mds = [full_root / "router" / "SKILL.md"] + sorted((full_root / "skills").rglob("SKILL.md"))
    full_fm_raw_bytes = 0
    full_name_desc_bytes = 0
    for p in full_skill_mds:
        fields, raw_fm, _ = split_frontmatter(p.read_text(encoding="utf-8"))
        full_fm_raw_bytes += len(raw_fm.encode("utf-8"))
        assert fields is not None
        full_name_desc_bytes += len((fields["name"] + "\n" + fields["description"]).encode("utf-8"))

    r_skill_text = (router_root / "SKILL.md").read_text(encoding="utf-8")
    r_fields, r_raw_fm, r_body = split_frontmatter(r_skill_text)
    assert r_fields is not None
    router_fm_raw_bytes = len(r_raw_fm.encode("utf-8"))
    router_name_desc_bytes = len((r_fields["name"] + "\n" + r_fields["description"]).encode("utf-8"))

    refs_sizes = {
        p.name: p.stat().st_size for p in sorted((router_root / "references").glob("*.md"))
    }

    return {
        "discoverable_skills_full": len(full_skill_mds),
        "discoverable_skills_router": 1,
        "preserved_specialties": len(sorted((router_root / "catalog").rglob("SPECIALTY.md"))),
        "discovery_entries_reduction_pct": round((1 - 1 / len(full_skill_mds)) * 100, 2),
        "initial_frontmatter_raw_bytes_full": full_fm_raw_bytes,
        "initial_frontmatter_raw_bytes_router": router_fm_raw_bytes,
        "initial_frontmatter_raw_bytes_reduction_pct": round(
            (1 - router_fm_raw_bytes / full_fm_raw_bytes) * 100, 2
        ),
        "initial_name_desc_bytes_full": full_name_desc_bytes,
        "initial_name_desc_bytes_router": router_name_desc_bytes,
        "initial_name_desc_bytes_reduction_pct": round(
            (1 - router_name_desc_bytes / full_name_desc_bytes) * 100, 2
        ),
        "router_skill_md_bytes": (router_root / "SKILL.md").stat().st_size,
        "router_skill_md_lines": len(r_skill_text.splitlines()),
        "router_body_bytes": len(r_body.encode("utf-8")),
        "level3_references_bytes": refs_sizes,
        "level3_references_total_bytes": sum(refs_sizes.values()),
        "full_mode_approx_discovery_tokens": round(full_name_desc_bytes / 4),
        "router_mode_approx_discovery_tokens": round(router_name_desc_bytes / 4),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate gamedev-agent-skills distributions and report metrics.")
    parser.add_argument("--metrics-json", action="store_true", help="Print measured distribution metrics as JSON")
    parser.add_argument("--skip-repro", action="store_true", help="Skip temporary rebuild reproducibility check")
    args = parser.parse_args(argv)

    errors: list[str] = []
    errors.extend(verify_preservation(REPO_ROOT))
    errors.extend(verify_router_invariants(REPO_ROOT))
    errors.extend(verify_manifest(REPO_ROOT / "dist" / "router" / "using-gamedev"))
    errors.extend(verify_manifest(REPO_ROOT / "dist" / "full"))

    # Validate every SKILL.md in Full distribution
    for skill_md in sorted((REPO_ROOT / "dist" / "full" / "skills").rglob("SKILL.md")):
        errors.extend(validate_skill_md(skill_md, expected_parent=skill_md.parent.name))
    errors.extend(validate_skill_md(REPO_ROOT / "dist" / "full" / "router" / "SKILL.md", expected_parent="router"))

    if not args.skip_repro:
        errors.extend(verify_reproducible_build(REPO_ROOT))

    metrics = measure_metrics(REPO_ROOT)

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for e in errors[:30]:
            print(f"  - {e}", file=sys.stderr)
        return 1

    if args.metrics_json:
        print(json.dumps(metrics, indent=2))
    else:
        print("All distribution validation checks passed.")
        print(
            f"Skills: Full={metrics['discoverable_skills_full']} -> Router={metrics['discoverable_skills_router']} "
            f"(-{metrics['discovery_entries_reduction_pct']}%)"
        )
        print(
            f"Initial discovery metadata (name+description bytes): "
            f"Full={metrics['initial_name_desc_bytes_full']} B -> Router={metrics['initial_name_desc_bytes_router']} B "
            f"(-{metrics['initial_name_desc_bytes_reduction_pct']}%)"
        )
        print(
            f"Preserved specialties: {metrics['preserved_specialties']}, "
            f"Router SKILL.md lines: {metrics['router_skill_md_lines']}, "
            f"Level 3 references total: {metrics['level3_references_total_bytes']} B"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
