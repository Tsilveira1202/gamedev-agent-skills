#!/usr/bin/env python3
"""Deterministic builder for Router (using-gamedev) and Full distributions.

Single canonical source: upstream/ + adapter/using-gamedev/.
Generates:
  - <out>/router/using-gamedev/   (single discoverable SKILL.md + 79 internal specialties)
  - <out>/full/                   (individual discovery layout mirroring upstream)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def copy_file_verbatim(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing YAML frontmatter")
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        raise ValueError("Unterminated YAML frontmatter")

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

    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return fields, body


def replace_exact(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise RuntimeError(
            f"Upstream adapter anchor mismatch ({label}): expected substring not found:\n{old[:200]}"
        )
    return text.replace(old, new, 1)


def wrap_description(desc: str, width: int = 94) -> str:
    words = desc.split()
    lines: list[str] = []
    cur = " "
    for w in words:
        if len(cur) + 1 + len(w) > width and cur.strip():
            lines.append(cur)
            cur = "  " + w
        else:
            cur = (cur + " " + w) if cur.strip() else ("  " + w)
    if cur.strip():
        lines.append(cur)
    return "\n".join(lines)


def transform_router_skill_md(raw_text: str, config: dict) -> str:
    text = raw_text.replace("\r\n", "\n")

    # 1. Replace frontmatter
    _, body = split_frontmatter(text)
    desc = config["description"].strip()
    if len(desc) > 1024:
        raise ValueError(f"using-gamedev description exceeds 1024 chars ({len(desc)})")
    if "<" in desc or ">" in desc:
        raise ValueError("using-gamedev description must not contain angle brackets")

    frontmatter = (
        "---\n"
        f"name: {config['skill_name']}\n"
        "description: >\n"
        f"{wrap_description(desc)}\n"
        "---\n\n"
    )

    # 2. Replace main heading & intro while keeping dispatch semantics
    body = replace_exact(
        body,
        "# Master Router — Game-Development Skill Dispatcher\n\n"
        "The entry point for game-development work. It fingerprints the project to pick **one** engine,\n"
        "classifies the task from the request, names the **minimal** set of specialized skills, and tells\n"
        "you to read them before acting. It **dispatches and composes** — it does not re-teach engine APIs.",
        "# using-gamedev — Universal Game-Development Skill Router\n\n"
        "Single-entry Progressive Disclosure router for the bundled Awesome GameDev Agent Skills\n"
        "catalog (79 specialties across 12 engines, disciplines, genres, and workflows). It fingerprints\n"
        "the project to pick **one** engine, classifies the task from the request, names the **minimal**\n"
        "set of specialized entries under `catalog/`, and tells you to read them on demand before\n"
        "acting. It **dispatches and composes** — it does not re-teach engine APIs.",
        "router heading",
    )

    # 2b. Inject Adaptive Routing & QA tiers right before ## Routing algorithm
    adaptive_section = (
        "## Adaptive routing & QA (auto-tiered)\n\n"
        "Match loaded context and verification depth to real task complexity:\n\n"
        "- **Direct (0 specialties):** Pure general code/math or trivial 1-step edits needing no engine/discipline pattern — answer or act directly.\n"
        "- **Lite (1 specialty):** Focused single-engine API or single-concept task — load **1** `SPECIALTY.md`, skip `catalog-index.md` / `routing-table.md`, run targeted syntax/unit check.\n"
        "- **Standard (2–3 specialties):** Feature work (1 engine skill + 1–2 disciplines) — use `batch_route.py` when loading 3+, run feature-level checks.\n"
        "- **Production (full composition):** Multi-system, genre + engine + workflow, 3D+animation runtime, CI, or optimization — use `batch_route.py` + full runtime/headless QA gate.\n"
        "- **Web / Three.js QA gate (mandatory):** Never stop at `node --check` or HTTP `200`. Run Playwright (`npm install --no-save playwright`) or `python -B scripts/verify_web_game.py <dir> --screenshot <out.png>` and inspect the PNG via `read_file`; calibrate IBL/ambient vs directional lights so shadows stay crisp, and include clear action/hit feedback. Cap fix loops at **2** attempts.\n"
        "- **Automatic fallback:** Never re-read `SPECIALTY.md` files already returned in full by `batch_route.py`. If any helper script (`batch_route.py`, `check_compat.py`, `verify_web_game.py`) fails or times out, fall back immediately to `read_file` on the needed `SPECIALTY.md` or direct `node --check` + `http.server` / Playwright check — never hang or retry a failing helper more than once.\n"
        "- **Cross-library cooperation:** When paired with `using-blender`, let `using-blender` own 3D asset/rig/animation/GLB QA and `using-gamedev` own engine/web runtime & gameplay QA.\n\n"
        "## Routing algorithm"
    )
    body = replace_exact(body, "## Routing algorithm", adaptive_section, "adaptive routing section")

    # 3. Update step 5 summary in Routing algorithm + add Batch Routing path rule
    body = replace_exact(
        body,
        "5. **Read (disclosure)** — open only the chosen `SKILL.md` bodies; `references/` only on demand. §5.",
        "5. **Read (batch disclosure)** — select all needed specialties in one planning step, resolve their exact `catalog/<category>/<name>/SPECIALTY.md` paths (§2, §3, §5), and read them **in parallel in a single turn** (no directory listings, no re-reading this file); open `references/`, `scripts/`, and `assets/` only on demand. §5.",
        "routing algorithm step 5",
    )

    # 3b. Add deterministic path patterns in §2 Task classification
    body = replace_exact(
        body,
        "- **disciplines** (cross-engine concepts):",
        "- **disciplines** (`catalog/disciplines/<name>/SPECIALTY.md`):",
        "task classification disciplines path",
    )
    body = replace_exact(
        body,
        "- **genres** (whole-game templates):",
        "- **genres** (`catalog/genres/<name>/SPECIALTY.md`):",
        "task classification genres path",
    )
    body = replace_exact(
        body,
        "- **workflows** (process/shipping):",
        "- **workflows** (`catalog/workflows/<name>/SPECIALTY.md`):",
        "task classification workflows path",
    )

    # 4. Update version-support path note
    body = replace_exact(
        body,
        "`docs/VERSION-SUPPORT.md` in the source repository (it is not installed with the router).",
        "`references/version-support.md` (bundled inside this skill directory).",
        "version-support pointer",
    )

    # 5. Update Read protocol (§5) to explicit 5-level Progressive Disclosure
    old_s5 = (
        "## 5. Read protocol (progressive disclosure)\n\n"
        "1. **Preloaded:** only each skill's `name` + `description` are in context. Decide from those plus\n"
        "   the fingerprint — do **not** pre-read bodies.\n"
        "2. **On selection:** read the body of **each chosen** `skills/<category>/<name>/SKILL.md` — and\n"
        "   only those. Never bulk-load a whole category.\n"
        "3. **On demand:** read a skill's bundled `references/` files only when the subtask needs that\n"
        "   depth (the skill body says when).\n"
        "4. **Re-route on pivot:** if the task changes (movement → saving), select and read the newly\n"
        "   relevant skill instead of keeping everything loaded."
    )
    new_s5 = (
        "## 5. Read protocol (progressive disclosure)\n\n"
        "1. **Level 1 (Preloaded metadata):** only `using-gamedev`'s `name` + `description` are in\n"
        "   context. Do **not** bulk-load the catalog.\n"
        "2. **Level 2 (Router instructions):** read this `SKILL.md` **once** — do not re-read it.\n"
        "   Resolve paths directly without directory listings (`ls`, `Get-ChildItem`, `find`):\n"
        "   `catalog/<category>/<name>/SPECIALTY.md` (categories: `godot`, `unity`, `unreal`, `ebitengine`,\n"
        "   `web-engines`, `other-engines`, `disciplines`, `genres`, `workflows`), or run\n"
        "   `python -B scripts/batch_route.py <names...>` to resolve, deduplicate, and read in one call.\n"
        "3. **Level 3 (Compact indexes):** read `references/catalog-index.md` (79-specialty summary\n"
        "   and resource map), `references/routing-table.md`, `references/engine-detection.md`,\n"
        "   `references/custom-engines.md`, or `references/version-support.md` only if a trigger or\n"
        "   engine version is ambiguous.\n"
        "4. **Level 4 (Batch disclosure of selected specialties):** select **all** needed\n"
        "   specialties in one planning step and read their `catalog/<category>/<name>/SPECIALTY.md`\n"
        "   files **in parallel in a single turn** — never bulk-load a whole category.\n"
        "5. **Level 5 (Bundled resources):** read `catalog/<category>/<name>/references/*`, run\n"
        "   `catalog/<category>/<name>/scripts/*` against the target project, or copy\n"
        "   `catalog/<category>/<name>/assets/*` / `templates/SKILL.template.md` only when the\n"
        "   subtask needs that depth. Cross-specialty relative paths such as\n"
        "   `../godot-nodes-scenes/scripts/check_godot_project.py` resolve inside `catalog/<category>/`.\n"
        "6. **Re-route on pivot:** only when a genuinely new requirement or pivot emerges, read the\n"
        "   newly relevant specialty instead of keeping everything loaded."
    )
    body = replace_exact(body, old_s5, new_s5, "read protocol §5")

    # 6. Map skills/ path prefixes in tables and prose -> catalog/
    # Order matters so specific prefixes don't double-replace
    for cat in (
        "godot",
        "unity",
        "unreal",
        "ebitengine",
        "web-engines",
        "other-engines",
        "disciplines",
        "genres",
        "workflows",
    ):
        body = body.replace(f"skills/{cat}/", f"catalog/{cat}/")

    # 7. Update ## References section to include catalog-index and version-support
    old_refs = (
        "## References\n\n"
        "- Full engine fingerprints, secondary signals, version sources and disambiguation:\n"
        "  `references/engine-detection.md`.\n"
        "- Exhaustive per-skill trigger words, engine bindings, and binding gaps: `references/routing-table.md`.\n"
        "- Custom/proprietary or unsupported engine integration: `references/custom-engines.md`."
    )
    new_refs = (
        "## References\n\n"
        "- Compact 79-specialty index (entry paths, triggers, paired skills, bundled resources):\n"
        "  `references/catalog-index.md`.\n"
        "- Full engine fingerprints, secondary signals, version sources and disambiguation:\n"
        "  `references/engine-detection.md`.\n"
        "- Exhaustive per-skill trigger words, engine bindings, and binding gaps: `references/routing-table.md`.\n"
        "- Custom/proprietary or unsupported engine integration: `references/custom-engines.md`.\n"
        "- Supported engine and tool baselines: `references/version-support.md`.\n"
        "- Upstream skill authoring template: `templates/SKILL.template.md`.\n"
        "- Helper scripts: `scripts/batch_route.py` (batch disclosure), `scripts/check_compat.py` (engine/version probe), `scripts/verify_web_game.py` (web/Three.js HTTP+screenshot smoke check), `scripts/telemetry.py` (execution metrics)."
    )
    body = replace_exact(body, old_refs, new_refs, "references footer")

    result = frontmatter + body.rstrip() + "\n"
    line_count = len(result.splitlines())
    if line_count >= 500:
        raise RuntimeError(f"Generated using-gamedev/SKILL.md is {line_count} lines (must be < 500)")

    # Verify essential upstream routing sections remain intact
    required_headings = [
        "## When to use",
        "## Trust boundary",
        "## Routing algorithm",
        "## 1. Engine detection (project fingerprint)",
        "## 2. Task classification (phrasing → category)",
        "## 3. Routing table (task → category → skill)",
        "### 3c. Ownership on shared requests",
        "### 3d. Genres",
        "### 3e. Workflows",
        "## 4. Official vendor tools",
        "## 5. Read protocol (progressive disclosure)",
        "## 6. Composition rules",
        "## 7. Unknown-engine & no-skill fallback",
        "## Worked examples",
        "## Gotchas",
        "## References",
    ]
    for heading in required_headings:
        if heading not in result:
            raise RuntimeError(f"Missing preserved section heading in using-gamedev/SKILL.md: {heading}")

    return result


def transform_engine_detection(raw_text: str) -> str:
    text = raw_text.replace("\r\n", "\n")
    text = replace_exact(
        text,
        "`docs/VERSION-SUPPORT.md` in the source repository",
        "`references/version-support.md`",
        "engine-detection version-support",
    )
    text = text.replace("skills/", "catalog/")
    return text


def transform_routing_table(raw_text: str) -> str:
    text = raw_text.replace("\r\n", "\n")
    text = replace_exact(
        text,
        "Every name here is\na real folder at `skills/<category>/<name>/SKILL.md`.",
        "Every name here is\na bundled specialty at `catalog/<category>/<name>/SPECIALTY.md`.",
        "routing-table folder note",
    )
    text = text.replace("skills/", "catalog/")
    return text


def build_catalog_index(upstream_dir: Path, category_order: list[str]) -> str:
    skills_root = upstream_dir / "skills"
    found_categories = sorted(p.name for p in skills_root.iterdir() if p.is_dir())
    ordered_cats = [c for c in category_order if c in found_categories] + [
        c for c in found_categories if c not in category_order
    ]

    lines: list[str] = [
        "# Catalog Index — Bundled GameDev Specialties",
        "",
        "Level 3 Progressive Disclosure index generated from the canonical `upstream/skills/`",
        "frontmatter. Load this index to locate exact `catalog/<category>/<name>/SPECIALTY.md` paths",
        "and bundled resources; open only the selected `SPECIALTY.md` file(s) at Level 4.",
        "",
        "## Contents",
        "",
    ]
    for cat in ordered_cats:
        lines.append(f"- [{cat}](#{cat})")
    lines.append("")

    total = 0
    for cat in ordered_cats:
        cat_dir = skills_root / cat
        specialties = sorted(p for p in cat_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
        lines.append(f"## {cat} ({len(specialties)})")
        lines.append("")
        lines.append("| Specialty | Entry (`SPECIALTY.md`) | Description & Triggers | Bundled |")
        lines.append("|-----------|------------------------|------------------------|---------|")
        for spec_dir in specialties:
            total += 1
            skill_md = spec_dir / "SKILL.md"
            fields, _ = split_frontmatter(skill_md.read_text(encoding="utf-8"))
            name = fields["name"]
            desc = " ".join(fields["description"].split()).replace("|", "\\|")
            entry = f"`catalog/{cat}/{spec_dir.name}/SPECIALTY.md`"

            res_parts: list[str] = []
            for sub in ("references", "scripts", "assets"):
                sub_dir = spec_dir / sub
                if sub_dir.is_dir():
                    cnt = sum(1 for f in sub_dir.rglob("*") if f.is_file())
                    if cnt:
                        res_parts.append(f"{sub}:{cnt}")
            bundled = ", ".join(res_parts) if res_parts else "—"
            lines.append(f"| `{name}` | {entry} | {desc} | {bundled} |")
        lines.append("")

    if total == 0:
        raise RuntimeError("No specialties discovered while generating catalog-index.md")
    return "\n".join(lines).rstrip() + "\n"


def generate_manifest(root: Path, upstream_meta: dict, mode: str) -> dict:
    files_list: list[dict[str, object]] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.name == "manifest.json":
            continue
        rel = p.relative_to(root).as_posix()
        files_list.append(
            {
                "path": rel,
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            }
        )
    return {
        "schema_version": 1,
        "mode": mode,
        "distribution_name": upstream_meta["distribution_name"],
        "distribution_version": upstream_meta["distribution_version"],
        "upstream_repository": upstream_meta["upstream_repository"],
        "upstream_commit": upstream_meta["upstream_commit"],
        "file_count": len(files_list),
        "files": files_list,
    }


def build_router(upstream_dir: Path, adapter_dir: Path, upstream_meta: dict, out_router_dir: Path) -> Path:
    config = json.loads((adapter_dir / "config.json").read_text(encoding="utf-8"))
    skill_root = out_router_dir / config["skill_name"]
    if skill_root.exists():
        shutil.rmtree(skill_root)
    skill_root.mkdir(parents=True, exist_ok=True)

    # 1. SKILL.md (the single discoverable SKILL.md in Router mode)
    router_raw = (upstream_dir / "router" / "SKILL.md").read_text(encoding="utf-8")
    write_lf(skill_root / "SKILL.md", transform_router_skill_md(router_raw, config))

    # 2. agents/openai.yaml
    copy_file_verbatim(adapter_dir / "openai.yaml", skill_root / "agents" / "openai.yaml")

    # 3. references/
    refs_dir = skill_root / "references"
    write_lf(
        refs_dir / "engine-detection.md",
        transform_engine_detection((upstream_dir / "router" / "references" / "engine-detection.md").read_text(encoding="utf-8")),
    )
    write_lf(
        refs_dir / "routing-table.md",
        transform_routing_table((upstream_dir / "router" / "references" / "routing-table.md").read_text(encoding="utf-8")),
    )
    copy_file_verbatim(
        upstream_dir / "router" / "references" / "custom-engines.md",
        refs_dir / "custom-engines.md",
    )
    copy_file_verbatim(
        upstream_dir / "docs" / "VERSION-SUPPORT.md",
        refs_dir / "version-support.md",
    )
    write_lf(
        refs_dir / "catalog-index.md",
        build_catalog_index(upstream_dir, config["category_order"]),
    )

    # 4. templates/
    copy_file_verbatim(
        upstream_dir / "templates" / "SKILL.template.md",
        skill_root / "templates" / "SKILL.template.md",
    )

    # 4b. scripts/ (adapter helpers: batch_route.py, check_compat.py, telemetry.py)
    adapter_scripts = adapter_dir / "scripts"
    if adapter_scripts.is_dir():
        for py_file in sorted(adapter_scripts.glob("*.py")):
            copy_file_verbatim(py_file, skill_root / "scripts" / py_file.name)

    # 5. catalog/<category>/<name>/ (verbatim preservation; SKILL.md -> SPECIALTY.md)
    catalog_root = skill_root / "catalog"
    skills_src = upstream_dir / "skills"
    specialty_count = 0
    for cat_dir in sorted(p for p in skills_src.iterdir() if p.is_dir()):
        for spec_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
            specialty_count += 1
            dst_spec = catalog_root / cat_dir.name / spec_dir.name
            for item in sorted(spec_dir.rglob("*")):
                if not item.is_file() or "__pycache__" in item.parts or item.suffix == ".pyc":
                    continue
                rel = item.relative_to(spec_dir)
                if rel.as_posix() == "SKILL.md":
                    copy_file_verbatim(item, dst_spec / "SPECIALTY.md")
                else:
                    copy_file_verbatim(item, dst_spec / rel)

    if specialty_count != upstream_meta["inventory"]["specialties"]:
        raise RuntimeError(
            f"Expected {upstream_meta['inventory']['specialties']} specialties, built {specialty_count}"
        )

    # Safety check: only ONE SKILL.md (case-insensitive) in entire Router output
    skill_md_files = [p for p in skill_root.rglob("*") if p.is_file() and p.name.lower() == "skill.md"]
    if skill_md_files != [skill_root / "SKILL.md"]:
        raise RuntimeError(f"Unexpected SKILL.md files in Router output: {skill_md_files}")

    # 6. Licenses, attribution, upstream metadata
    copy_file_verbatim(REPO_ROOT / "LICENSE", skill_root / "LICENSE")
    copy_file_verbatim(REPO_ROOT / "NOTICE", skill_root / "NOTICE")
    copy_file_verbatim(REPO_ROOT / "UPSTREAM.json", skill_root / "UPSTREAM.json")

    # 7. Deterministic manifest
    manifest = generate_manifest(skill_root, upstream_meta, mode="router")
    write_lf(skill_root / "manifest.json", json.dumps(manifest, indent=2, sort_keys=False) + "\n")
    return skill_root


def build_full(upstream_dir: Path, upstream_meta: dict, out_full_dir: Path) -> Path:
    if out_full_dir.exists():
        shutil.rmtree(out_full_dir)
    out_full_dir.mkdir(parents=True, exist_ok=True)

    # Mirror canonical upstream structure for Full mode
    for rel_dir in ("router", "skills", "docs", "templates", ".claude-plugin"):
        src = upstream_dir / rel_dir
        if src.is_dir():
            shutil.copytree(
                src,
                out_full_dir / rel_dir,
                copy_function=shutil.copy2,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )

    for rel_file in ("README.md", "CHANGELOG.md"):
        src_f = upstream_dir / rel_file
        if src_f.is_file():
            copy_file_verbatim(src_f, out_full_dir / rel_file)

    copy_file_verbatim(upstream_dir / "scripts" / "validate-skills.py", out_full_dir / "scripts" / "validate-skills.py")
    copy_file_verbatim(REPO_ROOT / "LICENSE", out_full_dir / "LICENSE")
    copy_file_verbatim(REPO_ROOT / "NOTICE", out_full_dir / "NOTICE")
    copy_file_verbatim(REPO_ROOT / "UPSTREAM.json", out_full_dir / "UPSTREAM.json")

    manifest = generate_manifest(out_full_dir, upstream_meta, mode="full")
    write_lf(out_full_dir / "manifest.json", json.dumps(manifest, indent=2, sort_keys=False) + "\n")
    return out_full_dir


def build_all(out_dir: Path | None = None, repo_root: Path = REPO_ROOT) -> tuple[Path, Path]:
    upstream_dir = repo_root / "upstream"
    adapter_dir = repo_root / "adapter" / "using-gamedev"
    upstream_meta = json.loads((repo_root / "UPSTREAM.json").read_text(encoding="utf-8"))
    target_dist = out_dir or (repo_root / "dist")
    target_dist.mkdir(parents=True, exist_ok=True)

    router_root = build_router(upstream_dir, adapter_dir, upstream_meta, target_dist / "router")
    full_root = build_full(upstream_dir, upstream_meta, target_dist / "full")
    return router_root, full_root


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Router (using-gamedev) and Full distributions.")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to ./dist)")
    args = parser.parse_args(argv)

    router_root, full_root = build_all(args.out_dir)
    print(f"Built Router distribution: {router_root}")
    print(f"Built Full distribution:   {full_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
