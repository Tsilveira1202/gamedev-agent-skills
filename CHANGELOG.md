# Changelog

## `0.2.0-alpha` — Batch Routing & Deterministic Disclosure (2026-12-01)

- **Batch Routing in `scripts/build.py` (`transform_router_skill_md`):**
  - Updated `using-gamedev/SKILL.md` (`373` lines, `27,886` bytes) to enforce single-read router usage, deterministic `catalog/<category>/<name>/SPECIALTY.md` path resolution across all 9 categories (`disciplines`, `genres`, `workflows`, and engines), and parallel single-turn reading of selected specialties without directory listings (`ls`, `Get-ChildItem`, `find`).
  - Preserved all 79 upstream specialties verbatim and kept `name` + `description` discovery metadata at `492` bytes (`-98.42%` vs Full).
  - Verified with `python -B scripts/build.py` and `python -B scripts/validate.py --metrics-json`.

## `0.1.0-alpha` — Initial Progressive Disclosure Distribution (2026-12-01)

### English

- **Upstream baseline:** `gamedev-skills/awesome-gamedev-agent-skills` commit `93d39af1870675611f2542b4aa417cd42b2314a0` (79 specialties, 1 master router, 12 engines, 9 categories).
- **Added `using-gamedev` Router distribution (`dist/router/using-gamedev/`):**
  - Single discoverable `SKILL.md` (`name: using-gamedev`) preserving upstream routing algorithm, engine/version detection, ownership rules, composition order, vendor tool boundaries, and fallback rules.
  - 5-level Progressive Disclosure layout with auto-generated `references/catalog-index.md`, adapted `references/routing-table.md` and `references/engine-detection.md`, bundled `references/custom-engines.md`, `references/version-support.md`, `templates/SKILL.template.md`, `LICENSE`, `NOTICE`, `UPSTREAM.json`, and deterministic `manifest.json`.
  - All 79 specialties preserved verbatim under `catalog/<category>/<name>/SPECIALTY.md` along with all `references/`, `scripts/`, `assets/`, and `agents/` files.
- **Added generated Full distribution (`dist/full/`):**
  - Reproducible build mirroring upstream's 80-skill layout (`router` + 79 individual `SKILL.md` specialties) and `.claude-plugin/marketplace.json`.
- **Added universal tooling:**
  - `scripts/build.py`: deterministic, reproducible generator from canonical `upstream/` + `adapter/`.
  - `scripts/install.py`: stdlib-only cross-platform installer defaulting to single-command non-interactive global Router install (`python scripts/install.py install`), auto-detecting installed agents and official discovery paths, sharing canonical `~/.agents/skills/using-gamedev` via symlink/junction without duplicate registrations, preserving third-party skills, reporting detected/served/incompatible environments, and managing automatic updates/uninstalls across all destinations.
  - `scripts/sync_upstream.py`: controlled upstream check/review/apply workflow with anchor conflict detection.
  - `scripts/validate.py` and `tests/test_distribution.py`: consolidated validation and essential test suite.
- **Behavioral validation (`using-gamedev` Router mode, 3/3 synthetic scenarios passed in an isolated workspace):**
  - Automatic discovery and activation of `using-gamedev/SKILL.md` confirmed without mentioning `using-gamedev` or specialty names in prompts.
  - Scenario 1 (unknown engine): routed to `save-systems` (`1/1`) and Level 5 `versioning-and-migration.md` without guessing an engine.
  - Scenario 2 (multidisciplinary, Godot 4.7 project fingerprint): detected Godot 4.7, loaded all `6/6` required specialties (`godot-nodes-scenes`, `godot-2d-movement`, `platformer`, `ai-behavior-trees-utility-ai`, `godot-ui-control`, `game-ui-ux`) with paired dependencies, and ran `check_godot_project.py --json` read-only (`exit 0`, `files_checked: 3`, `error_count: 0`).
  - Scenario 3 (proprietary C++20/SDL2 fallback): applied `references/custom-engines.md`, consulted Level 3 `references/catalog-index.md`, and loaded `rpg` + `save-systems` (`2/2`) while preserving the custom engine.
  - Progressive Disclosure verified across all 3 scenarios with zero bulk category or unnecessary reference loads.
- **Status:** `0.1.0-alpha` — ready for controlled field testing.

---

### Português (PT-BR)

- **Base upstream:** `gamedev-skills/awesome-gamedev-agent-skills` commit `93d39af1870675611f2542b4aa417cd42b2314a0` (79 especialidades, 1 roteador, 12 engines, 9 categorias).
- **Adicionada distribuição Router `using-gamedev` (`dist/router/using-gamedev/`):**
  - Único arquivo `SKILL.md` descobrível (`name: using-gamedev`) preservando algoritmo de roteamento, detecção de engine/versão, regras de propriedade, ordem de composição, fronteira de ferramentas oficiais e fallbacks do upstream.
  - Estrutura de Progressive Disclosure em 5 níveis com `references/catalog-index.md` gerado automaticamente, `references/routing-table.md` e `references/engine-detection.md` adaptados, `references/custom-engines.md`, `references/version-support.md`, `templates/SKILL.template.md`, `LICENSE`, `NOTICE`, `UPSTREAM.json` e `manifest.json` determinístico.
  - Todas as 79 especialidades preservadas integralmente em `catalog/<categoria>/<nome>/SPECIALTY.md` com todos os seus `references/`, `scripts/`, `assets/` e `agents/`.
- **Adicionada distribuição Full gerada (`dist/full/`):**
  - Pacote reproduzível espelhando a estrutura de 80 skills do upstream (`router` + 79 `SKILL.md` individuais) e `.claude-plugin/marketplace.json`.
- **Adicionado ferramental universal:**
  - `scripts/build.py`: gerador determinístico e reproduzível a partir de `upstream/` + `adapter/`.
  - `scripts/install.py`: instalador multiplataforma em Python stdlib com comando único global e não interativo por padrão (`python scripts/install.py install`), detecção automática de agentes instalados e diretórios oficiais de descoberta, compartilhamento canônico em `~/.agents/skills/using-gamedev` via symlink/junction sem registros duplicados, preservação de terceiros, relatório de ambientes detectados/atendidos/incompatíveis e atualização/remoção automáticas em todos os destinos gerenciados.
  - `scripts/sync_upstream.py`: fluxo controlado de verificação, revisão e aplicação de atualizações upstream com detecção de conflitos de âncoras.
  - `scripts/validate.py` e `tests/test_distribution.py`: validador consolidado e suíte essencial de testes.
- **Validação comportamental (modo Router `using-gamedev`, 3/3 cenários sintéticos aprovados em workspace isolado):**
  - Descoberta e ativação automática de `using-gamedev/SKILL.md` confirmadas sem citar `using-gamedev` ou nomes de especialidades nos prompts.
  - Cenário 1 (sem engine informada): roteou para `save-systems` (`1/1`) e referência Nível 5 `versioning-and-migration.md` sem inventar engine.
  - Cenário 2 (multidisciplinar com fingerprint Godot 4.7): detectou Godot 4.7, carregou todas as `6/6` especialidades obrigatórias (`godot-nodes-scenes`, `godot-2d-movement`, `platformer`, `ai-behavior-trees-utility-ai`, `godot-ui-control`, `game-ui-ux`) com dependências pareadas e executou `check_godot_project.py --json` em modo somente leitura (`exit 0`, `files_checked: 3`, `error_count: 0`).
  - Cenário 3 (fallback para engine proprietária C++20/SDL2): aplicou `references/custom-engines.md`, consultou o índice Nível 3 `references/catalog-index.md` e carregou `rpg` + `save-systems` (`2/2`) mantendo a engine própria.
  - Progressive Disclosure verificado nos 3 cenários com zero carregamentos em massa ou referências desnecessárias.
- **Classificação:** `0.1.0-alpha` — apta para testes em campo controlados.
