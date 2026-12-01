# Changelog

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
  - `scripts/install.py`: stdlib-only cross-platform installer supporting project/global scopes, Router/Full modes, multi-agent paths, conflict detection, third-party preservation, selective uninstall, integrity verification, and backup/restore.
  - `scripts/sync_upstream.py`: controlled upstream check/review/apply workflow with anchor conflict detection.
  - `scripts/validate.py` and `tests/test_distribution.py`: consolidated validation and essential test suite.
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
  - `scripts/install.py`: instalador multiplataforma em Python stdlib com suporte a escopo por projeto/global, modos Router/Full, múltiplos agentes, detecção de conflitos, preservação de terceiros, desinstalação seletiva, verificação de integridade e backup/restauração.
  - `scripts/sync_upstream.py`: fluxo controlado de verificação, revisão e aplicação de atualizações upstream com detecção de conflitos de âncoras.
  - `scripts/validate.py` e `tests/test_distribution.py`: validador consolidado e suíte essencial de testes.
- **Classificação:** `0.1.0-alpha` — apta para testes em campo controlados.
