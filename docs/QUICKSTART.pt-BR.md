# Guia Rápido

[English Version](QUICKSTART.md)

## 1. Instalação via `skills` CLI (universal)

Requer Node.js 22.20+.

### Modo Router (recomendado — instala apenas `using-gamedev`)

```bash
# Instalação por projeto (detecta agentes automaticamente)
npx skills add Tsilveira1202/gamedev-agent-skills

# Instalação global para todos os projetos
npx skills add Tsilveira1202/gamedev-agent-skills -g

# Direcionar agente(s) específico(s) sem prompts
npx skills add Tsilveira1202/gamedev-agent-skills -a claude-code -a cursor -y

# Pré-visualizar skill(s) descoberta(s) sem instalar
npx skills add Tsilveira1202/gamedev-agent-skills --list

# Atualizar ou remover pela skills CLI
npx skills update
npx skills remove using-gamedev
```

### Modo Full (alternativo — instala `router` + 79 skills individuais)

```bash
npx skills add https://github.com/Tsilveira1202/gamedev-agent-skills/tree/main/dist/full
```

## 2. Instalação com o instalador Python incluído

Requer Python 3.10+ (apenas biblioteca padrão, sem dependências externas).

### Instalação por projeto

```bash
# Modo Router em .agents/skills/using-gamedev (padrão)
python scripts/install.py install --mode router --scope project

# Agente específico (agents, codex, antigravity, claude, cursor, gemini, copilot, kiro, windsurf, cline, opencode, omp)
python scripts/install.py install --mode router --scope project -a claude

# Modo Full em .agents/skills/
python scripts/install.py install --mode full --scope project
```

### Instalação global

```bash
# Modo Router em ~/.agents/skills/using-gamedev
python scripts/install.py install --mode router --scope global -a agents

# Antigravity global (~/.gemini/config/skills/using-gamedev)
python scripts/install.py install --mode router --scope global -a antigravity

# Claude Code global (~/.claude/skills/using-gamedev)
python scripts/install.py install --mode router --scope global -a claude
```

### Diretório personalizado

```bash
python scripts/install.py install --mode router --target-dir /caminho/para/skills
```

## 3. Atualização, verificação, troca de modo e desinstalação

```bash
# Consultar status da instalação e isolamento de terceiros
python scripts/install.py status --scope project

# Verificar checksums SHA-256 e invariante de SKILL.md único no modo Router
python scripts/install.py verify --scope project

# Atualizar instalação gerenciada existente
python scripts/install.py update --scope project

# Trocar entre Router e Full com backup automático
python scripts/install.py install --mode full --replace-mode --backup --scope project

# Desinstalação seletiva (remove apenas arquivos gerenciados; skills de terceiros permanecem intactas)
python scripts/install.py uninstall --scope project

# Backup e restauração manuais
python scripts/install.py backup --scope project
python scripts/install.py restore --from-backup /caminho/para/.gamedev-skills-backups/<timestamp>
```
