# Compatibility

[Versão em Português](COMPATIBILITY.pt-BR.md)

This document explicitly separates **structural compatibility** (format, frontmatter, and directory conventions verified against specifications) from **operationally verified compatibility** (commands actually executed and observed in this environment).

## 1. Structural compatibility (Agent Skills open standard)

Both distributions conform to the [Agent Skills specification](https://agentskills.io/specification) portable subset (`name` + `description` frontmatter only, `< 500` lines per `SKILL.md`, valid naming, optional `agents/openai.yaml`, `references/`, `scripts/`, `assets/`):

| Target / Tool | Project path | Global path | Support status |
|---------------|--------------|-------------|----------------|
| Universal `.agents/skills` (Codex, Gemini CLI, Cursor, Antigravity, Copilot, OpenCode, omp) | `.agents/skills/` | `~/.agents/skills/` | Structurally compatible |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` | Structurally compatible (installer path tested in isolated fake home) |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` | Structurally compatible; verified locally via `npx skills add` in isolated project |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` | Structurally compatible |
| Gemini CLI | `.gemini/skills/` | `~/.gemini/skills/` | Structurally compatible |
| GitHub Copilot | `.github/skills/` | `~/.copilot/skills/` | Structurally compatible |
| Kiro | `.kiro/skills/` | `~/.kiro/skills/` | Structurally compatible |
| Windsurf / Devin Desktop | `.devin/skills/` | `~/.config/devin/skills/` | Structurally compatible |
| Cline | `.cline/skills/` | `~/.cline/skills/` | Structurally compatible |
| OpenCode | `.opencode/skills/` | `~/.config/opencode/skills/` | Structurally compatible |
| Oh My Pi (omp) | `.omp/skills/` | `~/.omp/agent/skills/` | Structurally compatible |

> **Windows / Linux / macOS:** `scripts/build.py`, `scripts/install.py`, `scripts/sync_upstream.py`, and `scripts/validate.py` use Python 3.10+ standard library only (`pathlib`, `shutil`, `hashlib`, `json`) with POSIX-normalized manifest paths. Executed on Windows; structurally compatible with Linux and macOS (not executed on Linux/macOS in this session).

## 2. Operationally verified commands (executed in this session)

The following commands were executed and observed to pass on Windows 11 (Python 3.14.7, Node.js v24.18.0, `skills` CLI `1.9.1`):

| Command | Scope | Observed result |
|---------|-------|-----------------|
| `python scripts/build.py` | Local repo | Built `dist/router/using-gamedev` and `dist/full` cleanly |
| `python scripts/validate.py` | Local repo | Verified 79 specialties preserved (SHA-256), 1 `SKILL.md` in Router, 80 in Full, spec compliance, link resolution, and reproducible rebuild |
| `python -m unittest tests/test_distribution.py -v` | Local repo + isolated temp dirs | Passed all 10 essential tests (preservation, spec, single-skill Router, manifests, refs, reproducibility, isolated project/global install & uninstall, third-party preservation, path traversal protection, controlled sync) |
| `npx --yes skills add . --list` | Local repo | Discovered **1** skill (`using-gamedev`) |
| `npx --yes skills add ./dist/full --list` | Local repo | Discovered **80** skills (`router` + 79 specialties) |
| `npx --yes skills add <repo> -a claude-code --copy -y` | Isolated temp project dir | Installed `using-gamedev` with `79` `SPECIALTY.md` files, `1` `SKILL.md`, `LICENSE`, `NOTICE`, `references/catalog-index.md`, `templates/SKILL.template.md` |
| `npx --yes skills list` / `remove using-gamedev -a claude-code -y` | Isolated temp project dir | Listed `using-gamedev` only and cleanly removed it |

## 3. Not executed in this session (unverified at runtime)

- Remote GitHub installs (`npx skills add Tsilveira1202/gamedev-agent-skills`) before pushing to GitHub.
- Live agent LLM sessions across external clients (Claude Code, Cursor, Windsurf, Codex, Gemini CLI, Kiro, Cline).
- Target game engine builds/tests (Godot, Unity, Unreal, etc.) — upstream technical content was preserved verbatim without re-testing engines.
- Linux and macOS host executions.
