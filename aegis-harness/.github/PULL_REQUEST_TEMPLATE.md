## Summary

<!-- Why this PR exists -->

## Type

- [ ] Bug fix
- [ ] Pack / Profile / red-team
- [ ] Host adapter / docs
- [ ] Security / fail-open regression

## Freeze / capability

- [ ] Does **not** add G*/H* kernel tables or agent-loop/sandbox/routing
- [ ] Touches gate/hook/plan/taxonomy ⇒ `aegisctl gate conformance` green
- [ ] User-facing text uses four verbs (`solo` · `next` · `go` · `check`)

## Test plan

- [ ] `pip install -e '.[dev]'`
- [ ] `pytest -q`
- [ ] `aegisctl freeze status` (ACTIVE)
- [ ] (if relevant) golden path: `aegisctl new … && ready && next && check`

See [CONTRIBUTING.md](../CONTRIBUTING.md).
