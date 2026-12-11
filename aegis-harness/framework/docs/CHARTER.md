# Aegis Harness Charter

> **历史对照文档**：保留 FactoryOS 母本用语。  
> **现役真源**：[CAPABILITY.md](./CAPABILITY.md) · [CHANGELOG.md](./CHANGELOG.md) · [QUICKSTART.md](./QUICKSTART.md)
>
> **版本**：v0.1 母本 · 能力以 **0.2.1** 为准  
> **状态**：历史对照 · 非缺口清单

---

## 1. 一句话

**Aegis Harness** 是面向 Agent 时代的 **软件研发治理控制面（Agentic SDLC Control Plane）**：用 stamp 垂直链、四 Agent 写隔离、机械 harness 与证据落盘，让 AI **只能在人类授权与架构锁内**写码，且步步可查、可审计、可认证。

---

## 2. 我们是什么

| 层 | 职责 |
|----|------|
| **Gate Orchestrator** | stamp 链（materials → plan → test → code）· `aegisctl gate` |
| **Harness Engine** | 分层静态/契约/架构 checks · tier · CI 集成 |
| **Agent Protocol** | PM / Dev / Test / Verify 四角色 · 口令 · 写路径隔离 |
| **Profiles** | minimal · backend-hex · frontend-react · fullstack · manufacturing… |
| **Compliance Packs** | SOC2 / 金融 / 医疗等增量 checks（Phase 3+） |

---

## 3. 我们不是什么

| 不是 | 说明 |
|------|------|
| **Agent 编排器** | 不替代 LangGraph、Claude Code Task、apiad/aegis multi-agent harness |
| **业务运行时** | 不含 ERP/MES/Graph 执行引擎（FactoryOS `os_core` 范畴） |
| **IDE 替代品** | 不绑定单一编辑器；Cursor 是首个一等公民适配 |
| **「更多 Rules 文档」** | 治理必须 **机械可证**（hook + CLI + CI），不能只靠 prompt |
| **无摩擦裸写码** | 严谨与可追溯是产品承诺，不是可选项 |

---

## 4. 设计原则（不可妥协）

1. **Fail closed** — 无 stamp 则 deny；Agent 自改 phase / 自写 `.gates/*` 无效  
2. **垂直链不可跳** — `materials.ok → plan.ok → test.ok → code.ok`  
3. **四 Agent 写隔离** — Test 只写 tests；Verify 只写 verify；PM 不写业务码  
4. **证据落盘** — 每轮 plan / step-stop / test-regression / verify / summary 可回放  
5. **Profile 扩展，内核稳定** — 行业差异进 Profile，不进 gate 核心  
6. **Offline-first** — 本地 hook + CLI 可完整工作；MCP Server 是增强而非依赖  

---

## 5. 与竞品 / 邻域差异

|  | 裸 Cursor Rules | apiad/aegis | Augment / 企业 SDLC AI | **Aegis Harness** |
|--|-----------------|-------------|------------------------|-------------------|
| 定位 | Prompt 约定 | Multi-agent 编排 | 代码库 AI 助手 | **研发治理 CP** |
| Stamp 硬门禁 | ✗ | ✗ | 部分 | **✓** |
| 四 Agent 写隔离 | ✗ | ✗ | ✗ | **✓** |
| Hook + CI 双门 | 弱 | 弱 | 中 | **✓** |
| MCP 治理层 | ✗ | ✗ | ✗ | **✓（v0.2 硬化）** |
| Skill 权限模型 | ✗ | ✗ | ✗ | **✓（v0.2 activate）** |
| Conformance 认证 | ✗ | ✗ | ✗ | **✓（86 redteam + certify）** |
| 证据链审计 | ✗ | ✗ | 弱 | **✓（PDR · Merkle · BOM）** |

**共存策略**：项目可同时使用 Cursor Agent + Figma MCP + Aegis；Aegis 管 **「能不能写、写到哪、何时验」**，不管 **「用什么模型编排子任务」**。

---

## 6. 治理成熟度模型（L0–L4）

| 级别 | 名称 | Aegis 能力 |
|------|------|------------|
| L0 | Prompt 约定 | Profile 内 Agent rules（软） |
| L1 | 人机关键词闸 | 材料已齐 / 确认规划 / 可以开始 / 可以提交 |
| L2 | Spec 轨 | plan AC · architecture.lock · contracts 对账 |
| L3 | Harness 轨 | gate step/delivery · tier checks · protect-paths |
| L4 | Eval 外环 | harness_eval · red-team · failure taxonomy · metrics |

**目标**：消费方 Profile 可声明目标级别；`aegisctl certify` 输出 Conformance 等级（Phase 2+）。

---

## 7. 开源边界

### 7.1 开源（Aegis Harness 内核）

- `aegisctl` / gate / stamp / step chain / plan spec 校验  
- harness engine + conformance suite  
- Agent protocol 模板（PM/Dev/Test/Verify）  
- IDE hook 模板（Cursor 首发）  
- MCP Gate Server（Phase 1）  
- Skill / MCP policy schema（Phase 1–2）  
- `examples/minimal` · `examples/todo-fullstack`（骨架 + setup 路径；完整 1 日狗粮见各 README） 

### 7.2 不开源（留在 FactoryOS 或商业 Profile）

- `os_core` · Graph/Rule/Execution 运行时  
- STU/Studio/MVP 制造 AC 与 UX 真源  
- `integration/` 租户与 ERP 连接器实现  
- web-admin 页面业务与 h5-worker 域逻辑  
- PLATFORM-FIRST 业务排期策略（可选映射为 manufacturing profile 插件）  

### 7.3 可选商业层（未来）

- Compliance Packs（金融/医疗）  
- 团队 Gate Server SaaS（policy 同步 · audit 聚合）  
- 认证与支持 SLA  

---

## 8. 成功判据（Phase 0–3）

| 阶段 | 陌生人测试 | 机械门禁 | 生态 |
|------|------------|----------|------|
| P0 文档+骨架 | 读懂 CHARTER + JOURNEY | — | — |
| P1 内核抽离 | 30 min `init` → 一轮 delivery | HE-01..10 绿 | MCP server α |
| P2 认证 | 1 day fullstack example | red-team 50+ 绿 | Skill schema |
| P3 全球 | Benchmark 公开发布 | certify profile | Compliance pack |

---

## 9. 命名与包

| 用途 | 名称 |
|------|------|
| 品牌 / GitHub org/repo | `aegis-harness` |
| PyPI install | `pip install aegis-govern` |
| CLI | `aegisctl` |
| 证据目录（消费方） | `_aegis_pipeline/` |
| 配置目录 | `.aegis/` |

---

## 10. 治理与贡献（预留）

- **Kernel RFC**：改 stamp 链 / 四 Agent 协议须 RFC + conformance 全绿  
- **Profile 贡献**：社区 Profile 独立仓库或 `profiles/` PR，须 `aegisctl certify`  
- **Security**：`SECURITY.md` · 红队案例优先于功能 PR  

---

## 11. 关联文档

- [GAP-ROADMAP.md](./GAP-ROADMAP.md) — 缺口与路线图  
- [MCP-SKILL-SPEC.md](./MCP-SKILL-SPEC.md) — MCP/Skill 标准 v0.1  
- FactoryOS 母本：`.cursor/factoryos/SH-步步流.md` · `GATES.md` · `HARNESS-EVAL.md`
