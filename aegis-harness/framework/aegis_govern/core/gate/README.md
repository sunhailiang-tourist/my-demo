# `gate/` — Stamp 与写路径真源

**核心问题**：如何保证 `materials → plan → test → code` 不可跳，且只有 CLI 能写 `.gates/*`？

## 职责

- `stamps.py`：四戳读写与校验
- `policy.py`：WritePolicy（业务/测试/证据路径）
- `step_chain.py`：Dev→Test→Verify 联动
- `step_flow` 相关：与 workflow_state 对齐

## 不负责

- 不执行 LLM；不替代宿主沙箱
- 不写业务代码

## 用法

```bash
aegisctl gate materials|plan|test|start|step|delivery|pr
```

上游：`cli/gate.py` · hooks · PolicyEngine  
下游：pipeline evidence · doctor/commit-check
