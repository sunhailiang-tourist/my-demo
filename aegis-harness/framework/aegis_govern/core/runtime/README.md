# `runtime/` — Runtime Port（委托隔离）

**核心问题**：如何要求沙箱/ring **存在**，又不自研 Seatbelt/bubblewrap？

## 职责

探测 / attest / ring 门槛；ASI05 保持 **Delegated**。

```bash
aegisctl runtime check|attest
```

关联：[docs/RUNTIME.md](../../../docs/RUNTIME.md)
