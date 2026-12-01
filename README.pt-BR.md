# gamedev-agent-skills

**[English](README.md)** · **[Guia Rápido](docs/QUICKSTART.pt-BR.md)** · **[Distribuição e Adaptações](docs/DISTRIBUTION.pt-BR.md)** · **[Catálogo (79 Especialidades)](docs/CATALOG.pt-BR.md)** · **[Compatibilidade](docs/COMPATIBILITY.pt-BR.md)** · **[Sincronização Upstream](docs/UPSTREAM-SYNC.pt-BR.md)** · **[Changelog](CHANGELOG.md)**

> **Aviso de distribuição alternativa:** `gamedev-agent-skills` (`0.1.0-alpha`) é uma distribuição alternativa com **Progressive Disclosure** do projeto [**Awesome GameDev Agent Skills**](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (commit upstream fixado: [`93d39af1870675611f2542b4aa417cd42b2314a0`](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commit/93d39af1870675611f2542b4aa417cd42b2314a0)). Este projeto **não** é uma reescrita nem uma versão tecnicamente superior ao upstream; todas as 79 especialidades, regras de roteamento, versões-base, referências, scripts e assets foram preservados integralmente.

## O que esta distribuição resolve

No formato padrão do upstream, todas as 79 especialidades e o roteador (`80` arquivos `SKILL.md`) são registrados individualmente na descoberta inicial do agente. Esta distribuição oferece o **modo Router** (`using-gamedev`, recomendado), que expõe apenas **1** arquivo `SKILL.md` descobrível enquanto mantém todo o catálogo de 79 especialidades empacotado internamente sob demanda, além de um **modo Full** gerado automaticamente (`dist/full`) que preserva a descoberta individual original.

## Guia rápido

### Opção A — Instalador Python universal (recomendado, não interativo e sem dependências externas)

Requer Python 3.10+ (apenas biblioteca padrão). Detecta automaticamente os agentes instalados e seus diretórios oficiais de descoberta global, mantém uma única cópia canônica compartilhada em `~/.agents/skills/using-gamedev`, vincula via symlink ou junction no Windows para cada diretório distinto de agente compatível sem registros duplicados, e preserva skills de terceiros:

```bash
# Comando único, global e não interativo em modo Router (detecta agentes automaticamente, sem seleção manual)
git clone --depth 1 https://github.com/Tsilveira1202/gamedev-agent-skills.git && python gamedev-agent-skills/scripts/install.py install

# Dentro do repositório já clonado:
python scripts/install.py install

# Status (detectados, atendidos, incompatíveis), verificação, atualização e remoção automáticas nos destinos gerenciados
python scripts/install.py status
python scripts/install.py verify
python scripts/install.py update
python scripts/install.py uninstall

# Opcionais: escopo por projeto ou modo Full
python scripts/install.py install --scope project
python scripts/install.py install --mode full
```

### Opção B — `skills` CLI externa (alternativa)

Requer Node.js 22.20+. Observe que `npx skills add -g` solicita seleção manual de agentes caso `-a '*' -y` não seja informado:

```bash
# Instalação global não interativa via skills CLI externa
npx skills add Tsilveira1202/gamedev-agent-skills -g -a '*' -y

# Instalação por projeto
npx skills add Tsilveira1202/gamedev-agent-skills -y

# Visualizar skill(s) descoberta(s) sem instalar
npx skills add Tsilveira1202/gamedev-agent-skills --list

# Instalar modo Full (router + 79 skills individuais)
npx skills add https://github.com/Tsilveira1202/gamedev-agent-skills/tree/main/dist/full
```

Consulte o [Guia Rápido](docs/QUICKSTART.pt-BR.md) para backup, restauração, detecção de conflitos e `--copy`.

## Modos de distribuição

| Modo | Quantidade de `SKILL.md` descobríveis | Caminho gerado | Quando usar |
|------|--------------------------------------|----------------|-------------|
| **Router (recomendado)** | `1` (`using-gamedev`) | `dist/router/using-gamedev/` | Padrão para Progressive Disclosure e metadados iniciais mínimos |
| **Full (alternativo)** | `80` (`router` + `79` skills) | `dist/full/` | Clientes ou fluxos que exijam descoberta individual |

Ambos os modos são gerados de forma determinística a partir da fonte canônica única em `upstream/` e do adaptador em `adapter/` via:

```bash
python scripts/build.py
```

## Progressive Disclosure (5 níveis)

1. **Nível 1 (Metadados pré-carregados):** apenas `using-gamedev` (`name` + `description`) é registrada na descoberta inicial.
2. **Nível 2 (Instruções do roteador):** `dist/router/using-gamedev/SKILL.md` preserva integralmente o algoritmo do Master Router (§1–§7, regras de propriedade, composição e fallbacks).
3. **Nível 3 (Índices compactos):** `references/catalog-index.md`, `references/routing-table.md`, `references/engine-detection.md`, `references/custom-engines.md` e `references/version-support.md` são lidos sob demanda para localizar especialidades e versões-base.
4. **Nível 4 (Especialidade selecionada):** apenas o(s) arquivo(s) `catalog/<categoria>/<nome>/SPECIALTY.md` escolhido(s) são carregados (nunca uma categoria inteira).
5. **Nível 5 (Recursos internos):** `catalog/<categoria>/<nome>/references/*`, `scripts/*`, `assets/*` e `templates/SKILL.template.md` são acessados apenas quando necessários.

## Redução medida nos metadados iniciais de descoberta

As medições abaixo foram obtidas diretamente dos pacotes gerados via `python scripts/validate.py --metrics-json` (não incluem consumo de tokens em execução nem consumo de cota, que variam por cliente/modelo e não foram medidos em benchmark):

| Métrica | Modo Full | Modo Router | Diferença medida |
|---------|-----------|-------------|------------------|
| Entradas `SKILL.md` descobríveis | `80` | `1` | `-98.75%` |
| Bytes iniciais (`name` + `description`) | `31.142 B` | `492 B` | `-98.42%` |
| Bytes iniciais de frontmatter YAML bruto | `34.176 B` | `533 B` | `-98.44%` |
| Especialidades preservadas | `79` | `79` | `0%` de perda (SHA-256 idêntico) |

## Engines cobertas (12) e especialidades (79)

- **Engines (12):** Godot, Unity, Unreal Engine, Ebitengine, Bevy, Phaser, PixiJS, three.js, Defold, LÖVE, pygame, Roblox.
- **Categorias (9):** `godot` (16), `unity` (9), `unreal` (6), `ebitengine` (1), `web-engines` (6), `other-engines` (12), `disciplines` (15), `genres` (9), `workflows` (5).

Veja a lista completa em [Catálogo](docs/CATALOG.pt-BR.md).

## Status de validação (`0.1.0-alpha`)

- **Verificações estruturais e de integridade:** Todas as 79 especialidades e 1 roteador preservados byte a byte (`SHA-256`), descoberta única no modo Router confirmada via `npx skills add`, e build reproduzível + instalação/remoção isoladas aprovados.
- **Validação comportamental (Antigravity, workspace descartável isolado):** `3/3` cenários sintéticos aprovados sem citar `using-gamedev` ou nomes de especialidades — comprovando ativação automática, Progressive Disclosure (`0` carregamentos em massa/desnecessários), resolução de dependências pareadas, fallbacks §7 (engine desconhecida e engine proprietária C++20/SDL2) e execução somente leitura de `check_godot_project.py`. Veja escopo e limitações em [Compatibilidade](docs/COMPATIBILITY.pt-BR.md).

## Licenças e atribuições

- Licenciado sob **Apache License, Version 2.0** — veja [LICENSE](LICENSE) e [NOTICE](NOTICE).
- Fonte upstream: [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (Copyright 2026 Abhishek Barali e contribuidores), fixado no commit `93d39af1870675611f2542b4aa417cd42b2314a0` (registrado em [UPSTREAM.json](UPSTREAM.json)).
