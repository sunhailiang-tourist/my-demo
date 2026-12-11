# Insurance Pack — 交货清单

保险宿主。`aegisctl pack apply insurance` → regulated + S1 enforce 默认。

## 必跑

```bash
aegisctl pack apply insurance
aegisctl doctor
aegisctl runtime attest
export AEGIS_RUNTIME_RING=2
aegisctl independence attest --reviewer codex --reviewer human
aegisctl certify --level gold
aegisctl gate pr
aegisctl gate delivery
```

## 强制控制

与 finance 同级的 hooks / independence / circuit / operating_model / ring；另强调 plan AC 可追溯（`plan_ac_traceability`）。

## Hook

Cursor 必装；Claude 建议装（见 `templates/claude/`）。

见 [USABLE.md](../docs/USABLE.md) · [CAB.md](../docs/CAB.md)。
