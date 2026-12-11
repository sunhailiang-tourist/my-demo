# Manufacturing Regulated Pack — 交货清单

制造 / OT-IT 边界宿主。建议叠加 `manufacturing` profile。

```bash
aegisctl init --profile manufacturing --tier regulated
aegisctl pack apply manufacturing-regulated
aegisctl doctor
aegisctl runtime attest
export AEGIS_RUNTIME_RING=2
aegisctl independence attest --reviewer codex --reviewer human
aegisctl architecture / harness  # profile 脚本
aegisctl gate pr
aegisctl gate delivery
```

## 强制控制

hooks / independence / circuit / operating_model / ring enforce；另含 architecture_lock · import_boundaries。

工艺高风险路径写入宿主 `REDLINES` / path policy，不进 kernel。

见 [USABLE.md](../docs/USABLE.md)。
