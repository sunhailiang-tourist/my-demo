# `conformance/` — 仓库级红队用例

**核心问题**：对抗用例与 HE/WHE 黄金题放哪？

- `redteam/cases/RT-*.yaml`：红队场景
- 代码执行器在 `aegis_govern/core/conformance/`
- 用例数据在本目录 `redteam/cases/`

```bash
aegisctl gate conformance
```
