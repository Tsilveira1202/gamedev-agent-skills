# Quick Start Guide

[Versão em Português](QUICKSTART.pt-BR.md)

## 1. Install with `skills` CLI (universal)

Requires Node.js 22.20+.

### Router mode (recommended — installs only `using-gamedev`)

```bash
# Project-local install (auto-detects agents)
npx skills add Tsilveira1202/gamedev-agent-skills

# Global install for all projects
npx skills add Tsilveira1202/gamedev-agent-skills -g

# Target specific agent(s) without prompts
npx skills add Tsilveira1202/gamedev-agent-skills -a claude-code -a cursor -y

# Preview discovered skills without modifying anything
npx skills add Tsilveira1202/gamedev-agent-skills --list

# Update or remove via skills CLI
npx skills update
npx skills remove using-gamedev
```

### Full mode (alternative — installs `router` + 79 individual skills)

```bash
npx skills add https://github.com/Tsilveira1202/gamedev-agent-skills/tree/main/dist/full
```

## 2. Install with the bundled Python installer

Requires Python 3.10+ (no external packages).

### Project-local installation

```bash
# Router mode into .agents/skills/using-gamedev (default)
python scripts/install.py install --mode router --scope project

# Specific agent (agents, codex, antigravity, claude, cursor, gemini, copilot, kiro, windsurf, cline, opencode, omp)
python scripts/install.py install --mode router --scope project -a claude

# Full mode into .agents/skills/
python scripts/install.py install --mode full --scope project
```

### Global installation

```bash
# Router mode into ~/.agents/skills/using-gamedev
python scripts/install.py install --mode router --scope global -a agents

# Antigravity global (~/.gemini/config/skills/using-gamedev)
python scripts/install.py install --mode router --scope global -a antigravity

# Claude Code global (~/.claude/skills/using-gamedev)
python scripts/install.py install --mode router --scope global -a claude
```

### Custom target directory

```bash
python scripts/install.py install --mode router --target-dir /path/to/custom/skills
```

## 3. Update, verify, switch mode, and uninstall

```bash
# Check installation status and third-party isolation
python scripts/install.py status --scope project

# Verify SHA-256 checksums and Router single-SKILL.md invariant
python scripts/install.py verify --scope project

# Update an existing managed installation
python scripts/install.py update --scope project

# Switch safely between Router and Full with automatic backup
python scripts/install.py install --mode full --replace-mode --backup --scope project

# Selective uninstall (removes only managed files; third-party skills are untouched)
python scripts/install.py uninstall --scope project

# Manual backup and restore
python scripts/install.py backup --scope project
python scripts/install.py restore --from-backup /path/to/.gamedev-skills-backups/<timestamp>
```
