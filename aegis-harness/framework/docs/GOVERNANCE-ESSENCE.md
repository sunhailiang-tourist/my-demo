# FactoryOS 治理精髓 · Aegis Harness 抽离真源

> **迁移历史文档**：治理精髓抽离对照；产品路径名可保留。内核日用真源见 CHARTER / GATES。
>
> **版本**：v1.0 · 全量核实（2026-07-31）  
> **范围**：18 条 `.cursor/rules` · 37+ `.cursor/factoryos` · 92 `scripts/` · web-admin L4 · hooks · CI  
> **目标**：抽离为 **全球唯一 AI Harness 控制面** — 可控 · 可追溯 · 步步可查

---

## 一、一句话公式（不可变内核）

```text
步步确认（材料已齐 → 可以继续 → 确认规划 → 可以开始 → 可以继续… → 可以提交）
  + 四重 stamp 垂直链（materials → plan → test → code · 仅 gate CLI 可写）
  + 四 Agent 写隔离（PM / Dev / Test / Verify）
  + 每 Step 联动链（Dev step-stop → Test regression → Verify → gate step）
  + Spec 轨（plan v2 · AC · 可选 contracts）
  + Harness 轨（tier L0–L2 静态 · L3 pytest · L4 eval/税则）
  + 证据落盘（_pipeline/<date>/{plan,test,step-stop,verify,summary}）
  = 节奏可快 · 次序不乱 · AI 不可越权
```

---

## 二、真源分层（L0–L7）

| 层 | FactoryOS 路径 | Aegis 通用化 |
|----|----------------|--------------|
| L0 机器契约 | Contract Registry + `contracts/` | Profile `contracts_dir`（可选） |
| L1 人机轨 | `GATES.md` 关键词 | `spec/keywords.yaml` |
| L2 Spec 轨 | plan-template · check_plan_spec | `PlanSpec` · templates |
| L3 Harness 轨 | check_harness tiers · gate step/delivery | `HarnessRunner` · profile checks |
| L4 Eval 外环 | harness_eval HE-* · failure_taxonomy | `conformance/eval.py` · FT-* |
| L5 证据 | `_factoryos_pipeline/` | `_aegis_pipeline/`（可配置） |
| L6 Agent 协议 | `.cursor/rules/*.mdc` + *-GATES.md | `templates/cursor/rules/` |
| L7 并行 Lane | web-admin `_web_pipeline/` + web_gate | Profile `lane: frontend` |

---

## 三、四重 Stamp 垂直链（绝对门禁）

```text
用户「材料已齐」  → gate materials → materials.ok
用户「确认规划」  → gate plan     → plan.ok      （须 materials.ok）
Test test-plan   → gate test     → test.ok      （须 plan.ok）
用户「可以开始」  → gate start    → code.ok      （须 test.ok · step 对齐）
gate step 绿     → 作废 code.ok   → 下一 Step 须重新 start
```

**Fail closed 三处**：
1. Cursor `protect-paths.py`（preToolUse）
2. `gate *_` CLI（机械 stamp 写入）
3. CI `gate pr` / `gate delivery`

**禁止**：Agent 写 `.gates/*` · 无 stamp 写业务码 · 自改 workflow_state 升 phase

---

## 四、四 Agent + 写路径隔离

| Agent | 口令 | 可写 | 不可写 |
|-------|------|------|--------|
| PM | `【PM模式启动】` | `_pipeline/pm/` | 业务码 · stamp |
| Dev | `【Dev模式启动】` | plan · step-stop · summary · 本 Step 业务（须 code.ok） | tests · verify |
| Test | `【Test·Step N】` / `【Test·终轮】` | `tests/**` · test 落盘 | 业务实现 |
| Verify | `【Verify回合】Step N` | `verify/` | 一切业务码 |

**节奏可快，次序不乱**：允许同会话，但落盘与 gate 顺序不变。

---

## 五、单 Step 联动链（Dev → Test → Verify）

```text
可以开始 → gate start --step N
Dev 实现（仅 plan §6 Step N）
Dev step-stop（10 项自检 + UI字段对账 + 运行时证据）
【Test·Step N 验收】→ test-*-stepN-regression.md（结论：通过）
【Verify回合】Step N → verify-*-stepN.md（结论：通过）
gate step --step N [-k AC-ID]
可以继续 → Step N+1
```

**step-stop 硬要求**（HE-06/07）：
- 第 11 项「UI字段对账」（未命中填 N/A）
- 「运行时证据」节（URL/日志/截图 或 N/A+理由）

---

## 六、整轮结束链（commit 前）

```text
全部 Step 可以继续
→ change-summary 落盘
→ workflow phase=DELIVERY
→ 【Test·终轮回归】→ test-*-final-regression.md
→ gate delivery（final regression + 可选 pytest 全量）
→ gate pr（harness full + 静态 + 追溯）
→ 用户「可以提交」→ git commit
```

---

## 七、Harness Tier 矩阵（L0–L3）

| Tier | 标签 | FactoryOS checks（16） |
|------|------|----------------------|
| **contracts** | L0 | openapi refs · cmv sync · error_registry |
| **boundaries** | L1 | + import boundaries · kernel/router/integration registry · registry_annotations |
| **step/full** | L2 | + legacy_paths · repo_structure · structure_change · directory_readmes · path_consistency · redundancy · python_comments · devkit_profiles |

**auto**：git diff 推断 tier（contracts → boundaries → step）。

**L3 行为**：`gate step` = harness + pytest -k AC + static + test regression + verify  
**L4 外环**：`gate conformance`（HE-01..10）· failure taxonomy · harness-gc · post-edit-sensor

---

## 八、前端并行 Lane（L4 自治）

| 维度 | 后端步步流 | 前端步步流 |
|------|------------|------------|
| CLI | `aegisctl --lane backend gate` | `aegisctl --lane frontend gate` |
| Pipeline | `_aegis_pipeline/` | `_web_pipeline/` |
| Harness | manufacturing 16 + pytest | architecture_lock · comments_ts · activate |
| Eval | HE-01..10 | WHE-01..11 |
| 额外关键词 | — | `确认结构变更` · `确认越权` |
| 终轮 | gate delivery + pr | profile `delivery_cmd`（activate/check） |

**Aegis 抽象**：`lanes` + 共享 stamp 引擎 · 独立 pipeline · 独立 harness 注册表。

---

## 九、落盘目录规范

```text
<pipeline_dir>/
  workflow_state.md
  .gates/{materials,plan,test,code}.ok    # 仅 aegisctl gate 可写
  <YYYY-MM-DD>/
    pm/
    plan/plan-<HHmm>-<slug>.md
    plan/materials-<HHmm>.md              # 新功能
    test/test-<HHmm>-<slug>.md            # test-plan
    test/test-<HHmm>-stepN-regression.md
    test/test-<HHmm>-final-regression.md
    step-stop/step-stop-<HHmm>-stepN.md
    verify/verify-<HHmm>-stepN.md
    summary/change-summary-<HHmm>.md
```

---

## 十、Plan v2 结构门禁（check_plan_spec 精髓）

| 检查 | 失败税则 |
|------|----------|
| §4 Step 总览 | FT-PLAN-STRUCTURE |
| 每 Step §6.3–6.7（函数/落位/入参/返回） | FT-PLAN-STRUCTURE |
| 新功能禁止 materials N/A | FT-MATERIALS-MISSING |
| UI 命中=是 → §8.2 无「待实现/未知」 | FT-PLAN-UI |
| AC ID ∈ contracts/acceptance（若配置） | FT-CONTRACT-AC |

---

## 十一、维护地图（改什么 → 跑什么）

| 改动 | 必跑 |
|------|------|
| contracts/ | harness --tier contracts |
| os_core/api/integration | harness --tier boundaries |
| 业务 .py 大面积 | harness --tier step |
| .cursor/factoryos 门禁 | gate conformance |
| 新 scripts 门禁 | 注册 harness profile + CI |
| workflow 关键词后 | 更新 workflow_state |

---

## 十二、抽离边界（Aegis 开源 vs FactoryOS 闭源）

### 进入 Aegis 内核（已/将迁移）

- stamp 链 · step 联动 · plan spec · pipeline check · write policy hook
- conformance HE-* · failure taxonomy FT-*
- init/doctor/gate CLI · 四 Agent 模板 · workflow schema
- Profile 机制（minimal · manufacturing · frontend-react）

### 留 FactoryOS（Profile 扩展脚本）

- os_core 13 模块 · ADR-002 写路径实现
- check_import_boundaries · kernel_registry · cmv · openapi
- STU/Studio/MVP AC · PLATFORM-FIRST 排期
- web-admin 20 项 DevKit checks（frontend-react profile 引用）

---

## 十三、Aegis 目标态架构

```text
                    ┌─────────────────────────┐
                    │   aegisctl (CLI)        │
                    │ init · doctor · gate    │
                    └───────────┬─────────────┘
                                │
         ┌──────────────────────┼──────────────────────┐
         ▼                      ▼                      ▼
   GateStamps            StepChain + PlanSpec      HarnessRunner
   (垂直链)               (联动 + 结构)            (profile checks)
         │                      │                      │
         └──────────────────────┼──────────────────────┘
                                ▼
                    WritePolicy (hook + MCP 预检)
                                │
                    _aegis_pipeline/ 证据链
```

---

## 十四、Conformance 黄金题（治理不回退）

HE-01..10 覆盖：plan 结构 · materials · UI · step-stop · verify 结论 · stamp 链 · taxonomy 完整。

**改任何门禁/rules/hook 后必跑**：`aegisctl gate conformance`

---

## 十五、关联文档

- [CHARTER.md](./CHARTER.md) · [GAP-ROADMAP.md](./GAP-ROADMAP.md) · [MIGRATION-MAP.md](./MIGRATION-MAP.md)
- [MCP-SKILL-SPEC.md](./MCP-SKILL-SPEC.md) · [DEVELOPER-JOURNEY.md](./DEVELOPER-JOURNEY.md)
- FactoryOS 真源：`.cursor/factoryos/INDEX.md` · `SH-步步流.md` · `PRE-DEV-CHAIN.md`
