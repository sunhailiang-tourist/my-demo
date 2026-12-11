# Aegis workflow state

```yaml
phase: STEP0
agent: dev
step: 0
plan: null
test_plan: null
materials: null
updated: null
goal: null
```

## 说明

- stamp 真源：`_aegis_pipeline/.gates/*.ok`（仅 `aegisctl gate` 可写）
- 垂直链：materials → plan → test → code
