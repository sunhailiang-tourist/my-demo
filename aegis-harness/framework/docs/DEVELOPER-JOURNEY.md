# Developer Journey — 从 init 到 delivery

> **迁移历史文档**：通用旅程为主；文中 FactoryOS 差异节为可选宿主示例。
>
> **版本**：v0.1 · Phase 0  
> **读者**：接入 Aegis 的任何项目开发者（含 FactoryOS）

---

## 1. 五分钟初始化

```bash
cd your-repo
pip install aegis-govern          # Phase 1 发布后
aegisctl init --profile minimal --tier standard   # hotfix|standard|regulated
aegisctl doctor                   # hooks · stamp · 目录 · profile · HE 须全绿
aegisctl certify --level bronze   # M1：出具可核验证书
```

**生成物**：

```text
.aegis/
  config.yaml          # 含 ceremony_tier
  architecture.lock.yaml
  evidence/pdr.jsonl   # 策略判决记录（首次 gate/halt 后）
  certificates/        # certify 产出
  workflow.yaml
  profile.yaml
.cursor/
  rules/          # 四 Agent 模板
  hooks/          # protect-paths（含 halt 门禁）
_aegis_pipeline/
  workflow_state.md
  .gates/         # 仅 aegisctl 可写
```

**仪式档位**（易用核心）：

| Tier | 何时用 |
|------|--------|
| `hotfix` | 热修；允许 materials N/A |
| `standard` | 默认新功能（与既有步步流一致） |
| `regulated` | 金融/保险等；强制 human 归因、双人 resume 等 |

```bash
aegisctl ceremony show
aegisctl ceremony set regulated
```

---

## 2. 四 Agent · 四口令

| 口令 | 角色 | 写什么 |
|------|------|--------|
| `【PM模式启动】` | PM | `_aegis_pipeline/pm/` |
| `【Dev模式启动】` | Dev | plan · 本 Step 业务码 |
| `【Test模式启动】` | Test | `tests/**` · 回归 md |
| `【Verify回合】Step N` | Verify | `verify/` |

**人类关键词**（缺一不可）：

`材料已齐` → `可以继续` → `确认规划` → `可以开始` → … → `可以提交`

---

## 3. 新功能全链（标准仪式）

```text
1. 【PM模式启动】（可选）→ pm/ 材料
2. 【Dev模式启动】
3. 你：材料已齐 → aegisctl gate materials
4. Step0 → 你：可以继续
5. Dev 写 plan → 你：确认规划 → aegisctl gate plan
6. 【Test模式启动】→ failing tests → aegisctl gate test
7. ═══ 每 Step N ═══
   你：可以开始 → aegisctl gate start --step N
   Dev 实现 → step-stop 落盘
   【Test·Step N 验收】
   【Verify回合】Step N
   aegisctl gate step --step N -k 'AC-xxx'
   你：可以继续
8. change-summary → 【Test·终轮回归】
9. aegisctl gate delivery
10. 你：可以提交 → git commit / PR
```

---

## 4. 快路径（Bug 修复）

```bash
aegisctl ceremony set hotfix   # 或 init --tier hotfix
aegisctl gate materials --na
# 省略 PM · 缩短 plan · 仍须 test.ok + code.ok + step + delivery
```

## 4.1 事故停机（Kill Switch）

```bash
aegisctl halt --reason "suspicious agent write"
# … 排查 …
aegisctl resume --token <halt 时打印的一次性 token>
aegisctl explain <pdr-id>   # 解读策略判决
```

Profile 可声明 `ceremony: hotfix` 自动走快路径。

---

## 5. 日常命令

| 意图 | 命令 |
|------|------|
| 当前缺什么 stamp | `aegisctl status` |
| 改 API/契约 | `aegisctl harness --tier contracts` |
| 改目录/架构 | `aegisctl harness --tier boundaries` |
| 编码中快速检 | `aegisctl harness --tier auto` |
| PR 合并前 | `aegisctl gate pr` |
| 导出审计包 | `aegisctl audit export`（Phase 1） |
| MCP 查 stamp | Cursor 连 `aegis` MCP · `aegis_stamp_status` |

---

## 6. FactoryOS 接入差异

| 项 | minimal | manufacturing |
|----|---------|---------------|
| 业务路径 | 自定义 | `src/server/*` · `src/apps/*` |
| 前端轨 | — | `src/apps/web-admin` → L4 lane · `WebDev/WebTest` 口令 |
| 额外 harness | 无 | registry · openapi · import boundary |
| 证据目录 | `_aegis_pipeline/` | 同左（迁移自 `_factoryos_pipeline/`） |

```bash
aegisctl init --profile manufacturing
```

---

## 7. 何时被拦

| 场景 | 拦截层 |
|------|--------|
| 无 plan.ok 写 `src/**` | Cursor hook · MCP gate_check |
| Test 改业务实现 | hook · Agent rules |
| 缺 step regression | `gate step` 失败 |
| 缺 final regression | `gate delivery` 失败 |
| 越权 MCP（如 Figma 写设计） | MCP policy · audit |

---

## 8. 成功长什么样

- 每个 AC ID 有 plan 行 · test · 至少一条 step 证据  
- `aegisctl gate delivery` 绿  
- PR CI `aegisctl gate pr` 绿  
- `_aegis_pipeline/<date>/` 可独立审计，不依赖 chat 历史  

---

## 9. 关联文档

- [CHARTER.md](./CHARTER.md)  
- [MCP-SKILL-SPEC.md](./MCP-SKILL-SPEC.md)  
- [GAP-ROADMAP.md](./GAP-ROADMAP.md)
