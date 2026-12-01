# Procedimento de Atualização do Upstream

[English Version](UPSTREAM-SYNC.md)

Atualizações vindas do repositório original [`gamedev-skills/awesome-gamedev-agent-skills`](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) são incorporadas por meio de um **fluxo controlado e com revisão prévia** (`scripts/sync_upstream.py`). Sincronização automática irrestrita é intencionalmente proibida.

## 1. Consultar o commit upstream registrado

```bash
python scripts/sync_upstream.py status
```

Lê `UPSTREAM.json` (`upstream_commit`, `upstream_branch`, `inventory`).

## 2. Verificar alterações disponíveis sem modificar o repositório

```bash
python scripts/sync_upstream.py check
```

Compara `UPSTREAM.json` com o branch remoto do upstream, baixa em diretório temporário, lista arquivos adicionados/modificados/removidos e destaca alterações em arquivos observados pelo adaptador (`router/SKILL.md`, `router/references/engine-detection.md`, `router/references/routing-table.md`, `docs/VERSION-SUPPORT.md`, `templates/SKILL.template.md`, `LICENSE`, `NOTICE`).

## 3. Revisar e aplicar explicitamente

Após revisar o diff:

```bash
python scripts/sync_upstream.py apply --confirm
```

O que `apply --confirm` executa:

1. Prepara o candidato do upstream com `adapter/` em um diretório temporário de staging.
2. Executa `scripts/build.py` no staging antes de alterar o repositório. Se alguma mudança no upstream quebrar uma âncora do adaptador em `router/SKILL.md`, `engine-detection.md` ou `routing-table.md`, aborta com erro `CONFLICT` sem tocar em `upstream/` ou `dist/`.
3. Somente após o sucesso do staging, atualiza `upstream/`, `UPSTREAM.json` e `LICENSE`, e regenera `dist/router/using-gamedev/` e `dist/full/`.

## 4. Verificar integridade após a atualização

```bash
python scripts/validate.py
python -m unittest tests/test_distribution.py -v
```
