# Quick Start Guide

[Versão em Português](QUICKSTART.pt-BR.md)

## 1. Universal, non-interactive global install (recommended)

Requires Python 3.10+ (standard library only; no external dependencies).

```bash
# From a fresh machine (one-line non-interactive Router install across all detected agents)
git clone --depth 1 https://github.com/Tsilveira1202/gamedev-agent-skills.git && python gamedev-agent-skills/scripts/install.py install

# Inside an existing clone
python scripts/install.py install
```

What `python scripts/install.py install` does by default:

1. Uses **Router mode** (`using-gamedev` with all 79 specialties bundled) and **global scope**.
2. Automatically detects installed agents and their official global discovery directories (e.g. `~/.agents/skills`, `~/.gemini/config/skills`, `~/.claude/skills`, `~/.cursor/skills`, `~/.gemini/skills`, `~/.copilot/skills`, `~/.cline/skills`, `~/.kiro/skills`, `~/.codeium/windsurf/skills`, `~/.config/opencode/skills`, `~/.omp/agent/skills`, `~/.roo/skills`, etc.).
3. Stores **one** shared canonical copy in `~/.agents/skills/using-gamedev` (serving Codex, Warp, Zed, Pi, Kimi natively without extra files).
4. Links (POSIX relative symlink or Windows directory junction; verified copy only with `--copy` or if linking fails) into each distinct detected agent directory, preventing duplicate registrations and preserving all third-party skills.
5. Prints a per-environment report of detected, served, and incompatible environments (e.g. project-only tools).

## 2. Project-local & Full mode options

```bash
# Project-local Router install (writes .agents/skills/using-gamedev and links any existing project-specific agent dirs)
python scripts/install.py install --scope project

# Full mode globally across all detected agents (router + 79 individual skills)
python scripts/install.py install --mode full

# Copy instead of symlink/junction
python scripts/install.py install --copy

# Custom target directory
python scripts/install.py install --target-dir /path/to/custom/skills
```

## 3. Automatic status, verify, update, uninstall, and backup

All management commands default to `--scope global` and operate automatically across every managed destination:

```bash
# Report detected, served, and incompatible environments + third-party counts
python scripts/install.py status

# Verify checksums, links/junctions, and single-SKILL.md Router invariant across all destinations
python scripts/install.py verify

# Update all managed destinations and automatically link any newly installed agents
python scripts/install.py update

# Selectively remove managed files/links from all destinations (third-party skills untouched)
python scripts/install.py uninstall

# Switch safely between Router and Full with automatic backup
python scripts/install.py install --mode full --replace-mode --backup

# Manual backup and restore
python scripts/install.py backup
python scripts/install.py restore --from-backup /path/to/.gamedev-skills-backups/<timestamp>
```

## 4. Alternative: external `skills` CLI

Requires Node.js 22.20+. Pass `-a '*' -y` for non-interactive multi-agent install:

```bash
npx skills add Tsilveira1202/gamedev-agent-skills -g -a '*' -y
npx skills add Tsilveira1202/gamedev-agent-skills --list
npx skills add https://github.com/Tsilveira1202/gamedev-agent-skills/tree/main/dist/full
```
