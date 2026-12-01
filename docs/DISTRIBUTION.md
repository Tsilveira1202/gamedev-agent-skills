# Distribution Architecture & Adaptations

[Versão em Português](DISTRIBUTION.pt-BR.md)

## Overview

`gamedev-agent-skills` provides an alternative distribution of [**Awesome GameDev Agent Skills**](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (pinned commit `93d39af1870675611f2542b4aa417cd42b2314a0`) designed to minimize initial agent discovery metadata via **Progressive Disclosure**, without altering any technical content, routing rules, or engine coverage.

## Single canonical source and reproducible generation

```text
upstream/                  # Pristine canonical snapshot of awesome-gamedev-agent-skills
adapter/using-gamedev/     # Minimal distribution-only adapter config & openai.yaml
scripts/build.py           # Deterministic generator
  ├── dist/router/using-gamedev/   # Recommended Router distribution (1 SKILL.md)
  └── dist/full/                   # Alternative Full distribution (80 SKILL.md files)
```

There are **no duplicated editable copies** of the 79 specialties. Running `python scripts/build.py` deterministically regenerates both `dist/router/using-gamedev/` and `dist/full/`.

## Router mode vs. Full mode

| Aspect | Router (`dist/router/using-gamedev/`) | Full (`dist/full/`) |
|--------|----------------------------------------|---------------------|
| Discoverable `SKILL.md` files | `1` (`using-gamedev/SKILL.md`) | `80` (`router/SKILL.md` + 79 `skills/<cat>/<name>/SKILL.md`) |
| Specialty document filename | `catalog/<cat>/<name>/SPECIALTY.md` | `skills/<cat>/<name>/SKILL.md` |
| Discovery configs at repo root | `skills.sh.json` + `.claude-plugin/marketplace.json` | `dist/full/.claude-plugin/marketplace.json` |
| Specialty content | Byte-for-byte identical to upstream | Byte-for-byte identical to upstream |
| Routing logic | Preserved from `upstream/router/SKILL.md` | Verbatim `upstream/router/SKILL.md` |

## 5-level Progressive Disclosure

1. **Level 1 — Discovery metadata:** Only `using-gamedev`'s `name` + `description` frontmatter (`492 B` name+description; `533 B` raw YAML frontmatter).
2. **Level 2 — Router instructions:** `dist/router/using-gamedev/SKILL.md` (`371` lines, `27,417 B`) preserves §1–§7 of the upstream router (engine detection, pinned version check, task classification, ownership rules, vendor tool split, composition order, fallback rules, worked examples, gotchas).
3. **Level 3 — Compact indexes:**
   - `references/catalog-index.md` (`38,863 B`): auto-generated summary of all 79 specialties, entry paths, exact upstream frontmatter descriptions, and bundled resource counts.
   - `references/routing-table.md` (`23,071 B`): exhaustive trigger table and binding gaps.
   - `references/engine-detection.md` (`7,032 B`): full project fingerprints, version sources, and disambiguation rules.
   - `references/version-support.md` (`5,646 B`): catalog-wide engine baselines.
   - `references/custom-engines.md` (`3,866 B`): integration workflow for proprietary/custom engines.
4. **Level 4 — Selected specialty:** `catalog/<category>/<name>/SPECIALTY.md` read only for the chosen specialty/specialties.
5. **Level 5 — Bundled resources:** `catalog/<category>/<name>/references/*`, `scripts/*`, `assets/*`, and `templates/SKILL.template.md` loaded or executed only on demand.

## Exact adaptations from upstream

Only distribution-mechanical adaptations were made:

1. **Entry point renaming:** `router` was packaged as `using-gamedev` (`name: using-gamedev`) with updated frontmatter description (`492 B`) and `agents/openai.yaml`.
2. **Non-discovery specialty filenames in Router mode:** Inside `dist/router/using-gamedev/catalog/`, each specialty's `SKILL.md` is stored verbatim as `SPECIALTY.md` so no Agent Skills scanner registers the 79 specialties as independent skills.
3. **Path updates in router documents:** References to `skills/<category>/<name>/SKILL.md` were mapped to `catalog/<category>/<name>/SPECIALTY.md`, and `docs/VERSION-SUPPORT.md` was bundled as `references/version-support.md`.
4. **Generated Level 3 index:** `references/catalog-index.md` is automatically generated from upstream `SKILL.md` frontmatter and resource directories.
5. **Root discovery manifests:** `skills.sh.json` (`paths: ["./dist/router"]`) and root `.claude-plugin/marketplace.json` expose only `using-gamedev` so `npx skills add` installs Router mode by default without registering the 79 individual skills.
6. **Tooling added for distribution:** `scripts/build.py`, `scripts/install.py`, `scripts/sync_upstream.py`, and `scripts/validate.py`.

## Known limitations

- **On-demand read required for specialties:** Because individual specialties are not pre-registered at startup in Router mode, the host agent must support reading files relative to `using-gamedev/` (`catalog/.../SPECIALTY.md` and `references/...`).
- **`--full-depth` override in `skills` CLI:** Running `npx skills add Tsilveira1202/gamedev-agent-skills --full-depth` forces the CLI to scan all directories recursively (including `upstream/` and `dist/full/`). Normal `npx skills add Tsilveira1202/gamedev-agent-skills` (without `--full-depth`) discovers only `using-gamedev`.
- **Behavioral validation scope:** Controlled behavioral validation (`3/3` synthetic scenarios passed: engine-agnostic save architecture, multidisciplinary Godot 4.7 task with read-only `check_godot_project.py`, and proprietary C++20/SDL2 fallback) was conducted in Antigravity on synthetic fixtures with one model. It did not benchmark runtime Full vs. Router token savings, run live engine compilations, or test external agent harnesses.
- **Pre-existing upstream behavior preserved:** Upstream's `ebitengine-game/references/*.md` contain upstream citation strings mentioning `skills/...`; upstream's 6 Godot skills reference `../godot-nodes-scenes/scripts/check_godot_project.py` (which continues to resolve inside `catalog/godot/`). No upstream specialty content was modified.
