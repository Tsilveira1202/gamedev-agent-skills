# gamedev-agent-skills

**[Português (PT-BR)](README.pt-BR.md)** · **[Quick Start](docs/QUICKSTART.md)** · **[Distribution & Adaptations](docs/DISTRIBUTION.md)** · **[Catalog (79 Specialties)](docs/CATALOG.md)** · **[Compatibility](docs/COMPATIBILITY.md)** · **[Upstream Sync](docs/UPSTREAM-SYNC.md)** · **[Changelog](CHANGELOG.md)**

> **Alternative distribution notice:** `gamedev-agent-skills` (`0.1.0-alpha`) is an alternative **Progressive Disclosure** packaging and distribution of [**Awesome GameDev Agent Skills**](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (pinned upstream commit [`93d39af1870675611f2542b4aa417cd42b2314a0`](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commit/93d39af1870675611f2542b4aa417cd42b2314a0)). It is **not** a rewrite or a technically superior replacement of upstream; all 79 specialties, routing logic, engine baselines, references, scripts, and assets are preserved verbatim.

## What this distribution solves

In the standard layout, all 79 specialties and the master router (`80` total `SKILL.md` files) are registered individually at agent startup. This distribution adds a **Router mode** (`using-gamedev`, recommended) that exposes **1** discoverable `SKILL.md` entry point while bundling the entire 79-specialty catalog internally for on-demand loading, alongside a generated **Full mode** (`dist/full`) that preserves upstream's 80-skill individual discovery layout.

## Quick start

### Option A — Universal Python installer (recommended, non-interactive, zero external dependencies)

Requires Python 3.10+ (standard library only). Automatically detects installed agents and their official global discovery paths, stores one shared canonical copy in `~/.agents/skills/using-gamedev`, links (symlink or Windows directory junction) into every distinct compatible agent directory without duplicate registrations, and preserves third-party skills:

```bash
# Single non-interactive global Router install (auto-detects all compatible agents; no agent selection needed)
git clone --depth 1 https://github.com/Tsilveira1202/gamedev-agent-skills.git && python gamedev-agent-skills/scripts/install.py install

# Inside an already-cloned repository:
python scripts/install.py install

# Status (detected, served, incompatible), verify, automatic update, selective uninstall across all managed destinations
python scripts/install.py status
python scripts/install.py verify
python scripts/install.py update
python scripts/install.py uninstall

# Optional: project scope or Full mode
python scripts/install.py install --scope project
python scripts/install.py install --mode full
```

### Option B — External `skills` CLI (alternative)

Requires Node.js 22.20+. Note that `npx skills add -g` prompts for agent selection unless `-a '*' -y` is supplied:

```bash
# Non-interactive global Router install via external skills CLI
npx skills add Tsilveira1202/gamedev-agent-skills -g -a '*' -y

# Project-local install
npx skills add Tsilveira1202/gamedev-agent-skills -y

# Preview discovered skill(s) without installing
npx skills add Tsilveira1202/gamedev-agent-skills --list

# Install Full mode (router + all 79 individual skills)
npx skills add https://github.com/Tsilveira1202/gamedev-agent-skills/tree/main/dist/full
```

See [Quick Start](docs/QUICKSTART.md) for backup, restore, conflict handling, and `--copy` options.

## Distribution modes

| Mode | Discoverable `SKILL.md` count | Target layout | When to use |
|------|-------------------------------|---------------|-------------|
| **Router (recommended)** | `1` (`using-gamedev`) | `dist/router/using-gamedev/` | Default for Progressive Disclosure and minimal startup discovery metadata |
| **Full (alternative)** | `80` (`router` + `79` skills) | `dist/full/` | Clients or workflows requiring individual per-skill discovery |

Both modes are deterministically generated from the single canonical source in `upstream/` and the `using-gamedev` adapter in `adapter/` via:

```bash
python scripts/build.py
```

## Progressive Disclosure (5 levels)

1. **Level 1 (Preloaded metadata):** Only `using-gamedev` (`name` + `description` frontmatter) is registered at agent discovery time.
2. **Level 2 (Router instructions):** `dist/router/using-gamedev/SKILL.md` contains the preserved Master Router algorithm (§1–§7, ownership rules, composition, fallbacks).
3. **Level 3 (Compact indexes):** `references/catalog-index.md`, `references/routing-table.md`, `references/engine-detection.md`, `references/custom-engines.md`, and `references/version-support.md` are opened on demand to locate entries and baselines.
4. **Level 4 (Selected specialty):** Only the selected `catalog/<category>/<name>/SPECIALTY.md` file(s) are read (never a whole category).
5. **Level 5 (Bundled resources):** `catalog/<category>/<name>/references/*`, `scripts/*`, `assets/*`, and `templates/SKILL.template.md` are loaded or executed only when needed.

## Measured initial discovery footprint

Measurements below were taken directly from the generated packages using `python scripts/validate.py --metrics-json` (excluding runtime execution tokens and model quota, which depend on each client and session and were not benchmarked):

| Metric | Full mode | Router mode | Measured delta |
|--------|-----------|-------------|----------------|
| Discoverable `SKILL.md` entries | `80` | `1` | `-98.75%` |
| Initial `name` + `description` bytes | `31,142 B` | `492 B` | `-98.42%` |
| Initial raw YAML frontmatter bytes | `34,176 B` | `533 B` | `-98.44%` |
| Preserved specialties | `79` | `79` | `0%` loss (SHA-256 identical) |

## Covered engines (12) and specialties (79)

- **Engines (12):** Godot, Unity, Unreal Engine, Ebitengine, Bevy, Phaser, PixiJS, three.js, Defold, LÖVE, pygame, Roblox.
- **Categories (9):** `godot` (16), `unity` (9), `unreal` (6), `ebitengine` (1), `web-engines` (6), `other-engines` (12), `disciplines` (15), `genres` (9), `workflows` (5).

See [Catalog](docs/CATALOG.md) for the full list.

## Validation status (`0.1.0-alpha`)

- **Structural & integrity checks:** All 79 specialties and 1 router verified byte-for-byte against upstream (`SHA-256`), single-`SKILL.md` Router discovery verified via `npx skills add`, and reproducible build + isolated install/uninstall tests passed.
- **Behavioral validation (Antigravity, isolated disposable workspace):** `3/3` synthetic scenarios passed without mentioning `using-gamedev` or specialty names — confirming automatic activation, Progressive Disclosure (`0` bulk/unnecessary loads), paired dependency resolution, §7 fallbacks (unknown engine and proprietary C++20/SDL2 engine), and read-only execution of `check_godot_project.py`. See [Compatibility](docs/COMPATIBILITY.md) for scope and limitations.

## Licenses and attributions

- Licensed under the **Apache License, Version 2.0** — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
- Upstream source: [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (Copyright 2026 Abhishek Barali and contributors), pinned at commit `93d39af1870675611f2542b4aa417cd42b2314a0` (recorded in [UPSTREAM.json](UPSTREAM.json)).
