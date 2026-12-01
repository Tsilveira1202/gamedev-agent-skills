# Arquitetura da Distribuição e Adaptações

[English Version](DISTRIBUTION.md)

## Visão geral

`gamedev-agent-skills` oferece uma distribuição alternativa do [**Awesome GameDev Agent Skills**](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (commit fixado `93d39af1870675611f2542b4aa417cd42b2314a0`), projetada para reduzir os metadados iniciais de descoberta via **Progressive Disclosure**, sem alterar o conhecimento técnico, regras de roteamento ou cobertura de engines.

## Fonte canônica única e geração reproduzível

```text
upstream/                  # Cópia canônica intocada de awesome-gamedev-agent-skills
adapter/using-gamedev/     # Configuração mínima do adaptador e openai.yaml
scripts/build.py           # Gerador determinístico
  ├── dist/router/using-gamedev/   # Distribuição Router recomendada (1 SKILL.md)
  └── dist/full/                   # Distribuição Full alternativa (80 SKILL.md)
```

Não existem **fontes editáveis duplicadas** das 79 especialidades. Executar `python scripts/build.py` regenera de forma reproduzível `dist/router/using-gamedev/` e `dist/full/`.

## Modo Router vs. Modo Full

| Aspecto | Router (`dist/router/using-gamedev/`) | Full (`dist/full/`) |
|---------|----------------------------------------|---------------------|
| Arquivos `SKILL.md` descobríveis | `1` (`using-gamedev/SKILL.md`) | `80` (`router/SKILL.md` + 79 `skills/<cat>/<name>/SKILL.md`) |
| Arquivo principal da especialidade | `catalog/<cat>/<name>/SPECIALTY.md` | `skills/<cat>/<name>/SKILL.md` |
| Manifestos de descoberta na raiz | `skills.sh.json` + `.claude-plugin/marketplace.json` | `dist/full/.claude-plugin/marketplace.json` |
| Conteúdo das especialidades | Idêntico byte a byte ao upstream | Idêntico byte a byte ao upstream |
| Lógica de roteamento | Preservada de `upstream/router/SKILL.md` | Cópia fiel de `upstream/router/SKILL.md` |

## Progressive Disclosure em 5 níveis

1. **Nível 1 — Metadados de descoberta:** Apenas o frontmatter `name` + `description` de `using-gamedev` (`492 B` de nome+descrição; `533 B` de frontmatter YAML bruto).
2. **Nível 2 — Instruções do roteador:** `dist/router/using-gamedev/SKILL.md` (`371` linhas, `27.417 B`) preserva integralmente §1–§7 do roteador upstream (detecção de engine, leitura de versão fixada, classificação da tarefa, regras de propriedade, divisão com ferramentas oficiais, ordem de composição, fallbacks, exemplos e gotchas).
3. **Nível 3 — Índices compactos:**
   - `references/catalog-index.md` (`38.863 B`): índice gerado automaticamente com todas as 79 especialidades, caminhos de entrada, descrições exatas do upstream e contagem de recursos internos.
   - `references/routing-table.md` (`23.071 B`): tabela exaustiva de gatilhos e lacunas de binding.
   - `references/engine-detection.md` (`7.032 B`): fingerprints completos, fontes de versão e regras de desambiguação.
   - `references/version-support.md` (`5.646 B`): versões-base de todas as engines.
   - `references/custom-engines.md` (`3.866 B`): fluxo de integração para engines proprietárias/customizadas.
4. **Nível 4 — Especialidade selecionada:** `catalog/<categoria>/<nome>/SPECIALTY.md` lido apenas para a(s) especialidade(s) escolhida(s).
5. **Nível 5 — Recursos internos:** `catalog/<categoria>/<nome>/references/*`, `scripts/*`, `assets/*` e `templates/SKILL.template.md` acessados ou executados somente sob demanda.

## Adaptações exatas em relação ao upstream

Apenas adaptações estritamente ligadas à distribuição foram realizadas:

1. **Renomeação do ponto de entrada:** `router` foi empacotado como `using-gamedev` (`name: using-gamedev`) com frontmatter próprio (`492 B`) e `agents/openai.yaml`.
2. **Arquivo não-descobrível para especialidades no modo Router:** Em `dist/router/using-gamedev/catalog/`, o `SKILL.md` de cada especialidade é armazenado integralmente como `SPECIALTY.md` para evitar que scanners Agent Skills registrem as 79 especialidades separadamente.
3. **Ajuste de caminhos no roteador:** Referências a `skills/<categoria>/<nome>/SKILL.md` foram apontadas para `catalog/<categoria>/<nome>/SPECIALTY.md`, e `docs/VERSION-SUPPORT.md` foi incluído como `references/version-support.md`.
4. **Índice Nível 3 gerado:** `references/catalog-index.md` é gerado automaticamente a partir do frontmatter dos 79 `SKILL.md` e seus diretórios de recursos.
5. **Manifestos na raiz do repositório:** `skills.sh.json` (`paths: ["./dist/router"]`) e `.claude-plugin/marketplace.json` na raiz expõem exclusivamente `using-gamedev` para que `npx skills add` instale o modo Router por padrão sem registrar as 79 skills individuais.
6. **Ferramental de distribuição:** Adicionados `scripts/build.py`, `scripts/install.py`, `scripts/sync_upstream.py` e `scripts/validate.py`.

## Limitações conhecidas

- **Leitura sob demanda obrigatória:** Como as especialidades não são pré-registradas individualmente na inicialização do modo Router, o agente hospedeiro precisa conseguir ler arquivos relativos dentro de `using-gamedev/` (`catalog/.../SPECIALTY.md` e `references/...`).
- **Flag `--full-depth` na `skills` CLI:** Executar `npx skills add Tsilveira1202/gamedev-agent-skills --full-depth` força varredura recursiva completa no repositório (incluindo `upstream/` e `dist/full/`). O comando padrão sem `--full-depth` descobre apenas `using-gamedev`.
- **Escopo da validação comportamental:** A validação comportamental controlada (`3/3` cenários sintéticos aprovados: arquitetura de save sem engine, tarefa multidisciplinar Godot 4.7 com `check_godot_project.py` somente leitura e fallback para engine própria C++20/SDL2) foi conduzida no Antigravity sobre fixtures sintéticos com um modelo. Não houve benchmark comparativo Full vs. Router em runtime, compilação nas engines ou testes em outros clientes de agente.
- **Comportamentos preexistentes do upstream preservados:** Os arquivos `ebitengine-game/references/*.md` do upstream contêm referências textuais a caminhos `skills/...`; 6 skills Godot referenciam `../godot-nodes-scenes/scripts/check_godot_project.py` (que continua resolvendo normalmente dentro de `catalog/godot/`). Nenhum conteúdo técnico das especialidades foi alterado.
