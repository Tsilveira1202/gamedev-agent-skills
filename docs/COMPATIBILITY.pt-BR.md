# Compatibilidade

[English Version](COMPATIBILITY.md)

Este documento separa explicitamente **compatibilidade estrutural** (formato, frontmatter e convenções de diretórios verificadas contra as especificações) de **compatibilidade operacional comprovada** (comandos efetivamente executados e observados nesta sessão).

## 1. Compatibilidade estrutural (padrão aberto Agent Skills)

Ambas as distribuições seguem o subconjunto portátil da [especificação Agent Skills](https://agentskills.io/specification) (apenas `name` + `description` no frontmatter, `< 500` linhas por `SKILL.md`, nomenclatura válida, `agents/openai.yaml` opcional, `references/`, `scripts/`, `assets/`):

| Destino / Ferramenta | Caminho por projeto | Caminho global | Status de suporte |
|----------------------|---------------------|----------------|-------------------|
| Universal `.agents/skills` (Codex, Gemini CLI, Cursor, Antigravity, Copilot, OpenCode, omp) | `.agents/skills/` | `~/.agents/skills/` | Estruturalmente compatível |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` | Estruturalmente compatível (caminho global testado em home isolada) |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` | Estruturalmente compatível; verificado localmente via `npx skills add` em projeto isolado |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` | Estruturalmente compatível |
| Gemini CLI | `.gemini/skills/` | `~/.gemini/skills/` | Estruturalmente compatível |
| GitHub Copilot | `.github/skills/` | `~/.copilot/skills/` | Estruturalmente compatível |
| Kiro | `.kiro/skills/` | `~/.kiro/skills/` | Estruturalmente compatível |
| Windsurf / Devin Desktop | `.devin/skills/` | `~/.config/devin/skills/` | Estruturalmente compatível |
| Cline | `.cline/skills/` | `~/.cline/skills/` | Estruturalmente compatível |
| OpenCode | `.opencode/skills/` | `~/.config/opencode/skills/` | Estruturalmente compatível |
| Oh My Pi (omp) | `.omp/skills/` | `~/.omp/agent/skills/` | Estruturalmente compatível |

> **Windows / Linux / macOS:** `scripts/build.py`, `scripts/install.py`, `scripts/sync_upstream.py` e `scripts/validate.py` usam apenas biblioteca padrão do Python 3.10+ (`pathlib`, `shutil`, `hashlib`, `json`) com caminhos POSIX nos manifestos. Executado no Windows; estruturalmente compatível com Linux e macOS (não executado em Linux/macOS nesta sessão).

## 2. Comandos operacionalmente verificados (executados nesta sessão)

Os comandos abaixo foram executados e aprovados no Windows (Python 3.14.7, Node.js v24.18.0, `skills` CLI `1.9.1`):

| Comando | Escopo | Resultado observado |
|---------|--------|---------------------|
| `python scripts/build.py` | Repositório local | Gerou `dist/router/using-gamedev` e `dist/full` sem erros |
| `python scripts/validate.py` | Repositório local | Verificou 79 especialidades preservadas (SHA-256), 1 `SKILL.md` no Router, 80 no Full, conformidade, links e rebuild reproduzível |
| `python -m unittest tests/test_distribution.py -v` | Repositório + diretórios temporários isolados | Todos os 10 testes essenciais aprovados (preservação, spec, skill única no Router, manifestos, referências, reprodutibilidade, instalação/desinstalação isolada por projeto/global, preservação de terceiros, proteção contra path traversal, sync controlado) |
| `npx --yes skills add . --list` | Repositório local | Descobriu **1** skill (`using-gamedev`) |
| `npx --yes skills add ./dist/full --list` | Repositório local | Descobriu **80** skills (`router` + 79 especialidades) |
| `npx --yes skills add <repo> -a claude-code --copy -y` | Projeto temporário isolado | Instalou `using-gamedev` com `79` arquivos `SPECIALTY.md`, `1` `SKILL.md`, `LICENSE`, `NOTICE`, `references/catalog-index.md`, `templates/SKILL.template.md` |
| `npx --yes skills list` / `remove using-gamedev -a claude-code -y` | Projeto temporário isolado | Listou apenas `using-gamedev` e removeu-a integralmente |

## 3. Não executado nesta sessão (não comprovado em runtime)

- Instalação remota via GitHub (`npx skills add Tsilveira1202/gamedev-agent-skills`) antes do push para o repositório remoto.
- Sessões reais com LLMs em outros agentes externos (Claude Code, Cursor, Windsurf, Codex, Gemini CLI, Kiro, Cline).
- Compilação ou testes dentro das engines-alvo (Godot, Unity, Unreal etc.) — o conteúdo técnico original foi preservado sem modificações e sem reexecução de engines.
- Execução em hosts Linux e macOS.
