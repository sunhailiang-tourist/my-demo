# Aegis Harness — 缺口矩阵与路线图

> **HISTORICAL（历史文档）** · 2026-08-03 起 **不再作为现役缺口清单**。  
> **现役真源**：[ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md) · [SOLO-CLOSURE.md](./SOLO-CLOSURE.md) · [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) · [TOP-TIER-ROADMAP.md](./TOP-TIER-ROADMAP.md)  
> 文中 Phase 0「未勾」项多数已被 M1–M7 / Usable / Solo Closure 消化；**禁止**按本文再开一轮 G/H 补丁。
>
> **迁移历史文档**：路线图含 FactoryOS 接入语境；落地能力以 published CLI/docs 为准。
>
> **版本**：v0.1 · Phase 0（归档）  
> **读者**：内核贡献者 · Profile 作者 · FactoryOS 接入方

---

## 1. 总览

FactoryOS 已具备 **L1–L4 治理雏形**（SH-步步流 · gate · harness · harness_eval · protect-paths）。  
抽离为 Aegis Harness 后，**内核够用**；成为全球顶级开源框架需补 **产品化 · 标准化 · 跨运行时 · 生态接口** 四块。

```text
已有（抽离）                    待建（顶级）
─────────────────────────────────────────────────
gate_cli · step_chain          Universal Interceptor
plan_gate_lib · hooks          Gate MCP Server
harness tiers · eval 10题      Conformance 50+ · red-team
四 Agent 文档                  Workflow Open Spec
_factoryos_pipeline            Evidence hash chain · audit export
devkit profile 模式            aegis.skill.yaml · MCP policy
```

---

## 2. 七维缺口矩阵

### 2.1 严谨性（Rigor）

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| stamp 垂直链 | Tamper-evident 证据链 | P1 | `evidence.schema.json` · hash chain |
| failure_taxonomy | 开放 Failure Taxonomy 标准 | P2 | `spec/failure-taxonomy.yaml` |
| harness_eval 10 题 | Aegis Conformance Suite 50+ | P1 | `conformance/v1/` |
| 本地 hook | Deterministic replay | P2 | `aegisctl replay` |

**验收**：改 rules/hook 后 conformance 全绿；audit bundle 改一字节 hash 变。

---

### 2.2 可控性（Control）

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| Cursor protect-paths | Universal Tool Interceptor | **P0** | 抽象 `interceptor/` 接口 |
| workflow_state phase | Live Policy Engine（流式） | P1 | policy engine lib |
| 四 Agent 文档隔离 | Capability Token（每轮限权） | P2 | agent token in workflow |
| `./scripts/gate` | Gate MCP Server | **P0** | `packages/aegis-mcp/` |

**验收**：无 Cursor 环境下，MCP `gate_check` 仍能 deny 无 stamp 写 `src/**`。

---

### 2.3 步步流（Step Flow）

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| SH-步步流 v2.1 文档 | Workflow Spec（机器可读） | P1 | `spec/workflow.schema.yaml` |
| step_chain_lib | Parallel lanes（前后端双轨） | P2 | lane 字段 · web-admin 通用化 |
| plan 模板 | Plan Compiler（AC→Step→tests） | P2 | `aegisctl plan compile` |
| 人工读 workflow_state | Pipeline Dashboard（只读） | P3 | `aegisctl ui` 或静态页 |

**验收**：plan 文件可被 schema 校验；双 lane Step N 可独立 gate step。

---

### 2.4 易用性（Usability）

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| 37 篇 factoryos 文档 | DEVELOPER-JOURNEY 一页纸 | **P0** | `docs/DEVELOPER-JOURNEY.md` |
| `./scripts/gate` | `aegisctl` 统一 CLI | **P0** | `aegisctl` entrypoint |
| materials --na | Ceremony Tiers（hotfix/feature/epic） | P1 | profile 声明 |
| — | `aegisctl init` 交互向导 | **P0** | init + doctor |
| — | IDE 状态条（phase · 缺 stamp） | P3 | Cursor statusline skill |

**验收**：陌生人 30 分钟跑通 `examples/minimal` 全链。

---

### 2.5 MCP 接入

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| FactoryOS 产品 mcp_gateway | **研发治理** MCP Server | **P0** | 见 MCP-SKILL-SPEC.md |
| — | MCP Allowlist Registry | P1 | profile `mcp:` 段 |
| — | Tool-level stamp binding | P1 | Figma 仅 plan.ok 后 |
| — | MCP audit log | P1 | `_aegis_pipeline/mcp/` |

**验收**：Agent 经 MCP 查询 stamp；越权 tools/call 被 policy deny 并落盘。

---

### 2.6 Skill 接入

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| Cursor SKILL.md（无治理） | `aegis.skill.yaml` schema | P1 | 见 MCP-SKILL-SPEC.md |
| — | Skill Registry + validate | P1 | `aegisctl skill validate` |
| — | Skill Conformance（红队 5 题） | P2 | 加载 skill 后仍不可 bypass |
| FactoryOS runtime skill-* Pack | Dev Skill vs Runtime Skill 分层 | P2 | 文档 + namespace |

**验收**：带 `forbidden_paths: src/**` 的 skill 加载后，Test Agent 写 src 仍被 hook deny。

---

### 2.7 AI 可靠性（Reliability）

| 已有 | 缺口 | 优先级 | 交付物 |
|------|------|--------|--------|
| harness_eval 10 题 | Red Team Harness 50+ | P1 | `aegisctl red-team` |
| post-edit-sensor | Agent Behavior Metrics | P2 | OTel exporter |
| Verify 人工回合 | Auto-Verify L1 | P2 | plan↔diff↔test 自动对账 |
| — | Model-agnostic policy | P2 | 同 policy 多模型回放 |
| — | Budget governance | P3 | token/文件数/step 上限 |

**验收**：CI 必跑 red-team；metrics 可观测 bypass 尝试次数。

---

## 3. 分阶段路线图

### Phase 0 — 能被人 fork（当前 · 3–4 周）

| # | 任务 | 交付 | 验收 |
|---|------|------|------|
| 0.1 | 文档真源 | CHARTER · GAP-ROADMAP · MCP-SKILL-SPEC | 本目录 |
| 0.2 | 迁移映射 | 下文 §4 FactoryOS 映射表 | 每项有 discard/migrate |
| 0.3 | 仓库骨架 | README · pyproject.toml · 空包结构 | `pip install -e .` |
| 0.4 | 开发者旅程 | DEVELOPER-JOURNEY.md | 不读 factoryos 可开工 |
| 0.5 | 最小示例 | `examples/minimal/` 占位 + 验收脚本草案 | 30 min 路径清晰 |

---

### Phase 1 — 内核抽离 + MCP（**已完成 α**）

| # | 任务 | 交付 | 状态 |
|---|------|------|------|
| 1.1 | 抽离 gate/harness/hook | 无 Factory 硬编码路径 | ✅ |
| 1.2 | `aegisctl init` · `doctor` · `gate *` | 替代 `./scripts/gate` 核心链 | ✅ |
| 1.3 | Gate MCP Server α | `aegisctl mcp serve` | ✅ |
| 1.4 | Workflow Spec v0.1 | `spec/workflow.schema.yaml` | ✅ |
| 1.5 | Conformance HE-01..10 移植 | 改内核必绿 | ✅ |
| 1.6 | Evidence export α | `aegisctl audit export` + hash chain | ✅ |

---

### Phase 2 — Skill + Red Team + 认证（3–4 月）

| # | 任务 | 交付 |
|---|------|------|
| 2.1 | aegis.skill.yaml + Cursor 互转 | skill validate |
| 2.2 | MCP Consumer Policy | allowlist + audit |
| 2.3 | red-team 50+ | CI 必跑 |
| 2.4 | `aegisctl certify --profile X` | Conformance 等级 |
| 2.5 | Parallel lanes | backend + frontend |
| 2.6 | examples/todo-fullstack | 1 日完整演练 |

---

### Phase 3 — 全球差异化（6–12 月）

| # | 任务 | 交付 |
|---|------|------|
| 3.1 | Compliance Packs | SOC2 / 金融 / 医疗 |
| 3.2 | Aegis Benchmark 公开 | vs 裸 Cursor 分数 |
| 3.3 | Gate Server SaaS（可选） | 团队 policy 同步 |
| 3.4 | Agentic SDLC Open Spec 提案 | 行业标准化 |
| 3.5 | Profile Marketplace | manufacturing · fintech… |

---

## 4. FactoryOS → Aegis 迁移映射

| FactoryOS 路径 | Aegis 目标 | 动作 |
|----------------|------------|------|
| `scripts/gate_cli.py` | `aegis_govern/cli/gate.py` | **migrate** · 去 Factory 路径 |
| `scripts/plan_gate_lib.py` | `aegis_govern/gate/plan.py` | migrate |
| `scripts/step_chain_lib.py` | `aegis_govern/gate/step.py` | migrate |
| `scripts/check_harness.py` | `aegis_govern/harness/runner.py` | migrate |
| `scripts/harness_eval_lib.py` | `conformance/v1/` | migrate |
| `scripts/failure_taxonomy_lib.py` | `spec/failure-taxonomy.yaml` | migrate + 通用化 |
| `.cursor/hooks/protect-paths.py` | `templates/cursor/hooks/` | migrate · 配置化路径 |
| `.cursor/factoryos/GATES.md` 等 | `templates/agents/` | **generalize** · 去制造词汇 |
| `_factoryos_pipeline/` | `_aegis_pipeline/` | rename · 兼容层可选 |
| `.gates/*` | `.aegis_pipeline/.gates/` | rename |
| `devkit.manifest.yaml` 模式 | `profiles/*/manifest.yaml` | pattern migrate |
| `contracts/repo-structure.yaml` | `architecture.lock.yaml` 模式 | pattern · 非复制 |
| `src/server/os_core/**` | — | **discard**（产品） |
| `src/integration/**` | — | discard |
| PLATFORM-FIRST-EXECUTION-STRATEGY | `profiles/manufacturing/` 可选插件 | optional extension |
| web-admin `.cursor/rules` | `profiles/frontend-react/` + L4 lane | migrate pattern |

---

## 5. FactoryOS 消费接入（目标态）

```bash
# 在 FactoryOS 仓库（成熟后）
pip install aegis-govern
aegisctl init --profile manufacturing
aegisctl doctor
# 业务开发按 DEVELOPER-JOURNEY 四 Agent 节拍
```

| 层 | 位置 |
|----|------|
| 内核 | PyPI `aegis-govern` |
| manufacturing profile | FactoryOS 仓 `profiles/manufacturing/` 或 submodule |
| 产品代码 | `src/server/*` · `src/apps/*`（不变） |

---

## 6. 风险与缓解

| 风险 | 缓解 |
|------|------|
| 抽离后 FactoryOS 双轨维护 | FactoryOS 先依赖 published wheel；内核 PR 必须 conformance 绿 |
| Cursor 绑定过深 | Phase 1 同步 MCP server；Phase 2 文档化 hook 接口 |
| 仪式过重劝退 | Ceremony Tiers：hotfix 走 `--na` 快路径 |
| 与 apiad/aegis 命名混淆 | PyPI 用 `aegis-govern`；CHARTER 明确品类差异 |
| Profile 碎片化 | `aegisctl certify` 最低门槛 + 官方 3 个 profile |

---

## 7. 下一步（Phase 0 剩余）

- [ ] `docs/DEVELOPER-JOURNEY.md`
- [ ] `pyproject.toml` + 空包 `aegis_govern/`
- [ ] `examples/minimal/README.md`
- [ ] `profiles/minimal/manifest.yaml` 占位
- [ ] FactoryOS 分支：停止在本分支堆产品 feature

---

## 8. 关联文档

- [CHARTER.md](./CHARTER.md)  
- [MCP-SKILL-SPEC.md](./MCP-SKILL-SPEC.md)
- [TOP-TIER-ROADMAP.md](./TOP-TIER-ROADMAP.md) — **执行真源（M1–M4）**；本文件保留历史缺口对照
