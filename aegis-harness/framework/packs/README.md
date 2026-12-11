# `packs/` — 行业 / 场景 Pack

**核心问题**：不同合规强度如何用 `final_defaults` 一次打满，而不改内核？

| Pack | 用途 |
|------|------|
| `solo/` | 一人成军默认硬 |
| `finance/` · `insurance/` · `manufacturing-regulated/` | 强合规 enforce |

```bash
aegisctl pack apply solo|finance|…
```
