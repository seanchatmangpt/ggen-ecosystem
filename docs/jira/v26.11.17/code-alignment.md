# code-alignment — ggen-ecosystem v26.11.17

Standing: PASS

## Identity
- Path: `/Users/sac/ggen-ecosystem`
- Branch at generation: main
- HEAD: f4003e4c746198f4cb4c5ef86ec942e3806feb92
- Tracked files: 4003
- Tracked docs markdown: 83

## Build manifests (tracked at the commit above)
- `Makefile`
- `Justfile`
- `Dockerfile`
- `ggen.toml`
- `CLAUDE.md`
- `AGENTS.md`
- `README.md`

## Top-level layout (tracked file counts)
- `.`: 26
- `.devcontainer`: 1
- `.github`: 34
- `.qme`: 1
- `admission`: 55
- `bin`: 1
- `certification`: 3
- `contracts`: 375
- `docs`: 85
- `generated`: 2
- `macro`: 3
- `manufacturing`: 4
- `ontology`: 484
- `packs`: 11
- `planning`: 55
- `profiles`: 8
- `queries`: 1666
- `receipts`: 32
- `schemas`: 1
- `scripts`: 26
- `semantic`: 1
- `templates`: 1
- `tests`: 857
- `tools`: 259
- `tps`: 6
- `vendor`: 6

## Prior doc waves
- `docs/jira/v26.9.19`
- `docs/jira/v26.10.1`
- `docs/jira/v26.11.16`

## Falsifiers
- Any tracked path above absent at HEAD, or a count differing from `git ls-files`.
- HEAD sha not equal to or an ancestor of the live HEAD.

## Acceptance
```bash
python3 ~/zcode-cli/scripts/docs_v261117.py validate /Users/sac/ggen-ecosystem
```
Expected: exit 0 and `PASS`.

## See Also
- `~/zcode-cli/scripts/docs_v261117.py`
