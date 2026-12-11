# `templates/` — init 落盘模板

**核心问题**：`aegisctl init` 往宿主拷什么？

| 子目录 | 内容 |
|--------|------|
| `cursor/` · `claude/` · `codex/` | hooks / rules / write gate |
| `pipeline/` | plan/test/verify 等 md 模板 |
| `aegis/` | config · architecture.lock |
| `git/` | pre-commit（含 solo） |
| `compliance/` | CAB 映射骨架（非证书） |
