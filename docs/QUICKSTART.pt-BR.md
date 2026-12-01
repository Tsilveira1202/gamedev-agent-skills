# Guia Rápido

[English Version](QUICKSTART.md)

## 1. Instalação global universal e não interativa (recomendado)

Requer Python 3.10+ (apenas biblioteca padrão, sem dependências externas).

```bash
# Em outro computador sem clone prévio (comando único e não interativo para todos os agentes detectados)
git clone --depth 1 https://github.com/Tsilveira1202/gamedev-agent-skills.git && python gamedev-agent-skills/scripts/install.py install

# Dentro do repositório já clonado
python scripts/install.py install
```

O que `python scripts/install.py install` faz por padrão:

1. Usa **modo Router** (`using-gamedev` com todas as 79 especialidades internas) e **escopo global**.
2. Detecta automaticamente os agentes instalados e seus diretórios oficiais de descoberta global (ex.: `~/.agents/skills`, `~/.gemini/config/skills`, `~/.claude/skills`, `~/.cursor/skills`, `~/.gemini/skills`, `~/.copilot/skills`, `~/.cline/skills`, `~/.kiro/skills`, `~/.codeium/windsurf/skills`, `~/.config/opencode/skills`, `~/.omp/agent/skills`, `~/.roo/skills`, etc.).
3. Grava **uma única** cópia canônica compartilhada em `~/.agents/skills/using-gamedev` (atendendo Codex, Warp, Zed, Pi e Kimi nativamente sem arquivos extras).
4. Cria links (symlink relativo em POSIX ou directory junction no Windows; cópia verificada apenas com `--copy` ou fallback) para cada diretório distinto de agente compatível, evitando registros duplicados e preservando todas as skills de terceiros.
5. Imprime relatório com ambientes detectados, atendidos e eventualmente incompatíveis (ex.: ferramentas exclusivamente por projeto).

## 2. Opções de escopo por projeto e modo Full

```bash
# Instalação por projeto (grava .agents/skills/using-gamedev e vincula diretórios de agentes existentes no projeto)
python scripts/install.py install --scope project

# Modo Full global em todos os agentes detectados (router + 79 skills individuais)
python scripts/install.py install --mode full

# Copiar arquivos em vez de usar symlink/junction
python scripts/install.py install --copy

# Diretório personalizado
python scripts/install.py install --target-dir /caminho/para/skills
```

## 3. Status, verificação, atualização, desinstalação e backup automáticos

Todos os comandos de gerenciamento usam `--scope global` por padrão e operam automaticamente sobre todos os destinos gerenciados:

```bash
# Relatório de ambientes detectados, atendidos, incompatíveis e skills de terceiros
python scripts/install.py status

# Verificar checksums, links/junctions e invariante de SKILL.md único em todos os destinos
python scripts/install.py verify

# Atualizar todos os destinos gerenciados e incorporar novos agentes detectados
python scripts/install.py update

# Desinstalação seletiva em todos os destinos (skills de terceiros permanecem intactas)
python scripts/install.py uninstall

# Trocar entre Router e Full com backup automático
python scripts/install.py install --mode full --replace-mode --backup

# Backup e restauração manuais
python scripts/install.py backup
python scripts/install.py restore --from-backup /caminho/para/.gamedev-skills-backups/<timestamp>
```

## 4. Alternativa: `skills` CLI externa

Requer Node.js 22.20+. Informe `-a '*' -y` para instalação global não interativa:

```bash
npx skills add Tsilveira1202/gamedev-agent-skills -g -a '*' -y
npx skills add Tsilveira1202/gamedev-agent-skills --list
npx skills add https://github.com/Tsilveira1202/gamedev-agent-skills/tree/main/dist/full
```
