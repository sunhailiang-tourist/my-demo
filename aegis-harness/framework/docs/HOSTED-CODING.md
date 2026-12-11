# HOSTED CODING — 前后端自动托管写码（v0.5.2）

> **一句话**：脚手架落入 `src/server` / `src/apps` 后，只要本仓已 `setup`/`init` 且 IDE hooks 生效，写码即按 **lane + stamp** 自动拦截托管。  
> 陌生人主盲测不强制 fullstack；见 [STRANGER-BLIND-TEST.md](./STRANGER-BLIND-TEST.md)。

## 托管闭环

```text
aegisctl setup --mode solo --profile fullstack
        │
        ├─ init（hooks · rules · solo Pack）
        ├─ 双轨 lanes：backend(_aegis_pipeline) / frontend(_web_pipeline)
        ├─ 布局：src/server · src/apps · src/tests
        ├─ 官方栈：fastapi → src/server · react-ts → src/apps/web
        └─ MCP：.cursor/mcp.json 含 aegis
                │
                ▼
Cursor / Claude / Codex 写文件
                │
protect-paths 按路径绑定 lane
                │
无对应 lane 的 code.ok → DENY
有 stamp → ALLOW（仍须步步流口令节奏）
```

## 一条命令

```bash
cd your-project
pip install -e path/to/aegis-harness[dev]   # 或已发布的 aegis-govern
aegisctl setup --yes --mode solo --profile fullstack
# setup 默认：git init · 尝试 pre-commit · scripts/activate.sh stub
aegisctl ready
aegisctl solo
# phase：aegisctl phase set PLANNING|CAN_TEST|CAN_CODE（或 aegisctl go 跟随 next）
```

等价 UI：

```bash
aegisctl console
# 第一页点「一键 setup」→ 第二页 guide.html 可脱离界面
```

## 路径 × lane

| 写哪里 | lane | pipeline | Agent 口令 |
|--------|------|----------|------------|
| `src/server/**` | backend | `_aegis_pipeline` | `【Dev模式启动】` |
| `src/apps/**` | frontend | `_web_pipeline` | `【WebDev模式启动】` |
| `src/tests/**` | 两侧 test_prefixes | — | Test / WebTest |

```bash
aegisctl --lane frontend gate status
aegisctl --lane backend next
```

## 只装骨架 / 换栈

```bash
aegisctl scaffold --list
aegisctl scaffold --layout --lanes
aegisctl scaffold --stack fastapi
aegisctl scaffold --stack react-ts   # 与 vue3-ts 互斥
```

## 不是什么

- **不是** PaaS：不替你跑生产部署
- **不是** 页内 Agent：Console 不写业务、不写 `.gates/*`
- **不是**「只拷模板就算托管」：缺 hooks / 缺 lanes → `doctor` 红

## 验收

- [ ] `setup` 后 `doctor` 无 hosting ERR
- [ ] 无 `code.ok` 时 hook 拒写 `src/server/*.py` / `src/apps/**/*.tsx`
- [ ] `--lane frontend` 与 `--lane backend` stamp 独立
- [ ] Console `/api/setup` 与 CLI setup 同真源（`aegis_govern.core.hosting`）

关联：[ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md) · [CONSOLE.md](./CONSOLE.md) · [SOLO-CLOSURE.md](./SOLO-CLOSURE.md)
