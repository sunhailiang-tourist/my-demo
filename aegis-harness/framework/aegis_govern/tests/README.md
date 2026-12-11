# `aegis_govern/tests/` — 引擎自测（框架开发用）

**核心问题**：机制回归如何不依赖宿主业务仓、又不与 `src/tests/` 混淆？

本目录 = **开发 / 维护 Aegis 引擎** 的 pytest，**不是** 业务产品测试。

```bash
# 在 aegis-harness 根
pytest -q
# 或
pytest aegis_govern/tests/ -q
```

含 gate / solo / hosted-coding / reach-radius / interceptor 等。改 stamp/policy/setup 后必跑。

| 目录 | 谁用 | 测什么 |
|------|------|--------|
| `aegis_govern/tests/` | 框架维护者 | 控制面机制 |
| `src/tests/` | 业务 Test Agent | 产品验收 |
| `examples/*/tests/` | 演示宿主 | 示例包 |
