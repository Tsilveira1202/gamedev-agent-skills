# Upstream Synchronization Procedure

[Versão em Português](UPSTREAM-SYNC.pt-BR.md)

Upstream updates from [`gamedev-skills/awesome-gamedev-agent-skills`](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) are incorporated through a **controlled, review-first workflow** (`scripts/sync_upstream.py`). Automatic unreviewed syncing is intentionally disallowed.

## 1. Check currently recorded upstream commit

```bash
python scripts/sync_upstream.py status
```

This reads `UPSTREAM.json` (`upstream_commit`, `upstream_branch`, `inventory`).

## 2. Check for upstream changes without modifying the repo

```bash
python scripts/sync_upstream.py check
```

This compares `UPSTREAM.json` against the remote upstream branch, clones into a temporary directory, reports added/modified/removed files, and highlights changes to adapter-watched files (`router/SKILL.md`, `router/references/engine-detection.md`, `router/references/routing-table.md`, `docs/VERSION-SUPPORT.md`, `templates/SKILL.template.md`, `LICENSE`, `NOTICE`).

## 3. Review and apply explicitly

After reviewing the diff:

```bash
python scripts/sync_upstream.py apply --confirm
```

What `apply --confirm` does:

1. Stages the candidate upstream snapshot alongside `adapter/` in a temporary directory.
2. Runs `scripts/build.py` in the staging directory first. If an upstream change breaks an adapter anchor in `router/SKILL.md`, `engine-detection.md`, or `routing-table.md`, it aborts with a `CONFLICT` error before touching `upstream/` or `dist/`.
3. Only if the staged build succeeds does it update `upstream/`, `UPSTREAM.json`, and `LICENSE`, then regenerates `dist/router/using-gamedev/` and `dist/full/`.

## 4. Verify integrity after sync

```bash
python scripts/validate.py
python -m unittest tests/test_distribution.py -v
```
