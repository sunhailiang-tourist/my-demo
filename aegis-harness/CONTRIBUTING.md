# Contributing to Aegis

Aegis is an **Agentic SDLC control plane**, not a coding agent.

Please follow the [Code of Conduct](./CODE_OF_CONDUCT.md).

## Before you open a PR

1. Read [CAPABILITY.md](./framework/docs/CAPABILITY.md)（是 / 不是）  
2. Read [FEATURE-FREEZE.md](./framework/docs/FEATURE-FREEZE.md)  
3. Strangers validating usability: [STRANGER-BLIND-TEST.md](./framework/docs/STRANGER-BLIND-TEST.md)  
4. Run locally:

```bash
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
aegisctl freeze status
aegisctl gate conformance
```

## What we accept

| Type | Examples |
|------|----------|
| Packs / Profiles | industry defaults, path policy, check scripts |
| Red-team cases | `conformance/redteam/cases/RT-*.yaml` |
| Host adapters | thin Cursor / Claude / Codex / CI glue |
| Docs / templates | QUICKSTART fixes, pack READMEs |
| Bug / security fixes | fail-open, signature bypass, regressions |

## What we reject (by default)

- New **G\*/H\*** kernel mechanism tables
- Self-built **agent loop** / sandbox orchestrator / model routing
- Auto-writing stamps to “make CI green”
- Marketing claims of “唯一 / 最强” without dogfood evidence

## Daily drive (do not regress)

User-facing docs and `aegisctl ready` / `doctor` must stay on:

`solo` · `next` · `go` · `check` · (`phase set` when next says so)

Stranger entry must remain [STRANGER-BLIND-TEST.md](./framework/docs/STRANGER-BLIND-TEST.md).

## PR checklist

- [ ] No Feature Freeze violation  
- [ ] `pytest -q` green  
- [ ] If touching gate/hook/plan/taxonomy: `aegisctl gate conformance` green  
- [ ] Docs use four verbs (not the old three-command path)  
- [ ] Pack ids match real ids (`finance`, not `finance-regulated`)
