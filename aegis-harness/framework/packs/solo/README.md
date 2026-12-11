# Solo Pack — 单人成军

`aegisctl init --mode solo` 或 `aegisctl pack apply solo` 后启用。

- **ceremony = hotfix**（低仪式；`hard-solo` 升 standard + radius/sandbox）
- managed_hooks.enforce = true（Cursor + Claude protect-paths 必在）
- 仓库根自动安装 `.pre-commit-config.yaml`（含 commit-check）
- gate step / delivery 校验 approved fixtures（behaviour）
- radius 模板预填 step1=business_prefixes（默认不 enforce）
- **不**强制 independence DSSE / require_ring（一人不搞双人仪仗）

日常：`aegisctl solo` · `next` · `go` · `check`。见 [START-HERE.md](../../docs/START-HERE.md)。
