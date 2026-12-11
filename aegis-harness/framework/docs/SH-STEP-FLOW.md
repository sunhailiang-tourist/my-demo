# Aegis 步步流（研发总纲 · 前后端自治）

> **真源**：本文件 · `GATES.md` · `GOVERNANCE-ESSENCE.md` · `.aegis/config.yaml`  
> **CLI**：`aegisctl gate` · 多轨：`aegisctl --lane backend|frontend`

## 公式

```text
L1 人机关键词闸 + L2 Spec/落盘 + L3 Harness/stamp
```

每 Step：`Dev step-stop → Test 验收 → Verify → gate step`；终轮：`gate delivery`。

## 垂直链（不可跳 · 每 lane 独立）

```text
材料已齐 → gate materials → materials.ok
  → plan → 确认规划 → gate plan → plan.ok
  → Test test-plan → gate test → test.ok
  → 可以开始 → gate start --step N → code.ok
  → 实现 → step-stop → Test·Step N → Verify → gate step
  → … → 终轮 Test → gate delivery → 可以提交
```

`.gates/*` **仅** `aegisctl gate` 可写；Agent 禁止伪造 phase。

## 前后端自治（双轨）

| 轨 | Profile | Pipeline | 仪式 | 终轮 |
|----|---------|----------|------|------|
| backend | minimal / manufacturing | `_aegis_pipeline` | standard · plan v2 · HE-01..10 | pytest / profile delivery |
| frontend | frontend-react | `_web_pipeline` | web · plan web-lite · WHE-01..11 | activate / check |

两套 stamp、两套 `workflow_state`、两套 harness；**禁止**用一轨验收盘阻塞另一轨业务。

```bash
aegisctl --lane backend gate status
aegisctl --lane frontend gate status
```

配置见 `templates/aegis/config.dual-lane.yaml`。

## 四 Agent

| Agent | 口令 | 细则 |
|-------|------|------|
| PM | `【PM模式启动】` | PM-GATES |
| Dev | `【Dev模式启动】` / 前端 `【WebDev模式启动】` | DEV-GATES · STEP0 |
| Test | `【Test模式启动】` / `【Test·Step N 验收】` | TEST-GATES |
| Verify | `【Verify回合】Step N` | VERIFY-GATES |

## 关键词（缺一不可）

见 `GATES.md`。前端额外：`确认结构变更` · `确认越权`。

## 改门禁后

```bash
aegisctl gate conformance
aegisctl --lane frontend gate harness-eval
aegisctl taxonomy validate
```
