# `compat/` — FactoryOS 兼容

**核心问题**：旧 `scripts/*` 调用方如何过渡到 `aegis_govern`，又不鼓励新依赖 shim？

`factoryos.py` 为 legacy shim；**新集成请直接用 `aegisctl` / 公开 API**。
