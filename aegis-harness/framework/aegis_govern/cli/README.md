# `cli/` — `aegisctl` 命令面

**核心问题**：陌生人如何用 ≤ 数条命令走完可控研发闭环？

## 职责

- `main.py`：参数解析与分发
- `gate.py` · `init_cmd.py` · `doctor.py` · `audit.py` 等子命令

## 主路径

```bash
aegisctl init --mode solo .
aegisctl doctor
aegisctl next|solo
aegisctl gate …
aegisctl commit-check
```

关联：[docs/ACTIVATION.md](../../../docs/ACTIVATION.md) · [docs/USABLE.md](../../../docs/USABLE.md)
