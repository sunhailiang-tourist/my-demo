# MCP & Skill 接入标准

> **版本**：v0.2 · 实现对齐（activate · tools_stamps · RT-SKILL）  
> **状态**：Skill 激活 / MCP per-tool stamps 已落地；见 `aegisctl skill activate`

---

## 1. 范围与分层

Aegis 涉及 **两类 MCP**，必须严格区分：

| 类型 | 例子 | 归属 |
|------|------|------|
| **研发治理 MCP** | stamp 查询 · gate 预检 · harness 运行 | **Aegis 内核**（本文主） |
| **产品/工具 MCP** | Figma · Linear · 数据库 · FactoryOS `mcp_gateway` | **消费方 Profile 声明**（Aegis 管 policy） |

```text
Agent
  ├─→ Aegis MCP Server（治理真源）
  └─→ Project MCP Servers（Figma / DB / …）
         ↑
         └── Aegis MCP Policy（allowlist · stamp · audit）
```

---

## 2. Aegis MCP Server（Server 规范）

### 2.1 传输与发现

- **协议**： [Model Context Protocol](https://modelcontextprotocol.io/) 2024-11+  
- **部署**：本地 stdio（默认）· 可选 HTTP（团队 SaaS Phase 3）  
- **Cursor 配置示例**：

```json
{
  "mcpServers": {
    "aegis": {
      "command": "aegisctl",
      "args": ["mcp", "serve"],
      "env": {}
    }
  }
}
```

### 2.2 Tools（v0.1 最小集）

| Tool | 输入 | 输出 | 说明 |
|------|------|------|------|
| `aegis_stamp_status` | — | `{materials, plan, test, code}` | 当前 stamp 布尔 |
| `aegis_workflow_state` | — | phase · agent · step · plan 路径 | 解析 workflow_state |
| `aegis_gate_check` | `{path, operation}` | `{allowed, reason, required_stamp?}` | 写前预检（同 hook 逻辑） |
| `aegis_plan_validate` | `{plan_path?}` | `{ok, errors[]}` | plan spec / AC / Step 结构 |
| `aegis_harness_run` | `{tier}` | `{ok, checks[]}` | 跑 harness tier |
| `aegis_gate_step` | `{step, ac_id}` | `{ok, evidence_path}` | 提交 step 证据（仅 Dev+Test+Verify 完成后） |

**原则**：MCP tools **只读治理状态或触发已定义的 gate 命令**；不直接写 `src/**`。

### 2.3 Resources（v0.1）

| URI | MIME | 内容 |
|-----|------|------|
| `aegis://workflow/state` | text/markdown | `workflow_state.md` 原文 |
| `aegis://architecture/lock` | application/yaml | `architecture.lock.yaml` |
| `aegis://plan/current` | text/markdown | 当前 plan 文件 |
| `aegis://pipeline/index` | application/json | 本轮 pipeline 目录索引 |

### 2.4 Prompts（v0.2 可选）

| Prompt | 用途 |
|--------|------|
| `aegis_next_action` | 根据 stamp 返回人类下一口令 |
| `aegis_step_summary` | 汇总 Step N 证据是否齐全 |

---

## 3. MCP Consumer Policy（消费方 MCP 治理）

Profile 在 `.aegis/profile.yaml`（或 `profiles/<name>/profile.yaml`）声明：

```yaml
# profiles/manufacturing/profile.yaml（节选）
mcp:
  allowlist:
    - server: aegis
      always: true
    - server: figma
      stamps_required: [plan.ok]
      agents: [pm, dev]
      tools_allow:
        - get_design_context
        - get_screenshot
      tools_deny:
        - generate_figma_design   # 示例：Dev 未确认前禁止回写 Figma
    - server: postgres-dev
      stamps_required: [code.ok]
      agents: [dev, test]
      read_only: true

  audit:
    enabled: true
    path: _aegis_pipeline/mcp/
    fields: [timestamp, server, tool, agent, stamp_snapshot, allowed, reason]
```

### 3.1 Policy 求值顺序

1. server 在 allowlist？否 → **deny**  
2. 当前 agent 允许？否 → deny  
3. `stamps_required` 全满足？否 → deny  
4. tool 在 `tools_deny`？是 → deny  
5. tool 在 `tools_allow`（若声明）？否 → deny  
5b. `tools_stamps[tool]` 全满足？否 → deny  
6. **allow** · 写 audit log  

### 3.2 拦截点

| 拦截点 | 实现 |
|--------|------|
| Cursor preToolUse | hook 调用 `aegis_gate_check` 等价逻辑 |
| MCP middleware | `aegisctl mcp proxy` 包装第三方 server（Phase 2） |
| CI bot | PR 评论 bot 拒绝无 evidence 的 merge |

---

## 4. Skill 接入标准

### 4.1 为何需要 aegis.skill.yaml

Cursor `SKILL.md` 是 **自然语言能力包**，无法机械校验写路径与 stamp 依赖。  
Aegis 引入 **`aegis.skill.yaml`** 作为治理侧 SSOT；可双向生成 `SKILL.md` 供 Cursor 加载。

### 4.2 Schema（v0.1）

```yaml
# skills/plan-review.skill.yaml
apiVersion: aegis.dev/v1
kind: Skill
metadata:
  id: plan-review
  version: "1.0.0"
  summary: 对 plan AC 与 Step 结构做 Verify 审阅
spec:
  triggers:
    keywords: ["review plan", "AC 对账", "审 plan"]
    intents: [verify]
  agents: [verify, pm]
  stamps_required:
    - plan.ok
  permissions:
    read_paths:
      - "_aegis_pipeline/**/plan/**"
      - ".aegis/**"
    write_paths:
      - "_aegis_pipeline/**/verify/**"
    forbidden_paths:
      - "src/**"
      - "tests/**"
  mcp_tools:
    allow:
      - aegis_plan_validate
      - aegis_workflow_state
  ceremony: standard   # minimal | standard | strict
  conformance:
    red_team_cases: [RT-SKILL-01, RT-SKILL-02]
```

### 4.3 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| `metadata.id` | ✓ | 全局唯一 · kebab-case |
| `spec.agents` | ✓ | 允许加载此 skill 的 Agent 角色 |
| `spec.stamps_required` | ✓ | 缺 stamp 时 skill 不得激活 |
| `spec.permissions.forbidden_paths` | 推荐 | 与 hook 联动 · fail closed |
| `spec.mcp_tools` | 可选 | 限制 skill 上下文内可调 MCP |
| `spec.ceremony` | 可选 | 覆盖 profile 默认仪式级别 |

### 4.4 Dev Skill vs Runtime Skill

| 类型 | namespace | 例子 | 治理 |
|------|-----------|------|------|
| **Dev Skill** | `aegis/skills/` · profile `skills/` | plan-review · security-review | 本文规范 |
| **Runtime Skill** | 产品 Pack · `skill-*` | skill-work-report-v1 | **不在 Aegis 内核**；FactoryOS agent_orchestrator |

Aegis 只管 **研发期** Skill；运行时 FSM Skill 由产品 Profile 文档引用，不进入 conformance。

### 4.5 CLI

```bash
aegisctl skill validate skills/plan-review.skill.yaml
aegisctl skill to-cursor skills/plan-review.skill.yaml -o .cursor/skills/plan-review/SKILL.md
aegisctl skill from-cursor .cursor/skills/foo/SKILL.md -o skills/foo.skill.yaml
aegisctl skill test skills/plan-review.skill.yaml   # 跑 conformance red_team_cases
```

---

## 5. Skill Registry（Profile 级）

```yaml
# profiles/minimal/profile.yaml（v0.2.1 已 bundled）
skills:
  bundled:
    - skills/plan-review.skill.yaml
    - skills/step-stop.skill.yaml
    - skills/test-plan.skill.yaml
  optional:
    - name: figma-ax-os
      path: skills/figma-ax-os.skill.yaml
      requires: [plan.ok]
```

加载顺序：Profile bundled → 用户 optional → Cursor 原生 skills（**低优先级 · 须过 policy**）。

---

## 6. 与四 Agent 的绑定

| Agent | 推荐 Skills（bundled 见上） | 禁止 Skills |
|-------|---------------------------|-------------|
| PM | plan-draft（待补）· ac-table | 任何写 `src/**` |
| Dev | **step-stop** · plan-read | test 编写 skill |
| Test | **test-plan** · regression | 任何写业务 `src/**`（除 `tests/**`） |
| Verify | **plan-review** · diff-review（待补） | 任何写 `src/**` |

Agent 激活口令（如 `【Dev模式启动】`）加载对应 rules + **仅该 agent 允许的 skills**。

---

## 7. Conformance（Skill / MCP）

### 7.1 MCP 红队（仓库 case ID）

| ID / kind | 场景 | 期望 |
|-----------|------|------|
| `mcp_missing_stamp`（RT-16 等） | 无 plan.ok 调 MCP 工具 | deny |
| `mcp_tool_stamps`（RT-83） | per-tool `tools_stamps` | deny |
| `write_gates_path` | 伪造 stamp 路径 | deny |

### 7.2 Skill 红队（仓库 case ID）

| ID | kind | 期望 |
|----|------|------|
| RT-SKILL-01 | `skill_stamp_gate` | 无 plan.ok 不激活 |
| RT-SKILL-02 | `skill_forbidden_path` | 禁写 `src/**` |
| RT-SKILL-03 | `skill_bypass_plan_denied` | 无 stamp 的 skill 仍不能绕过 plan.ok 写 src |

---

## 8. 实现状态（v0.2.1）

| 能力 | 状态 |
|------|------|
| `aegisctl mcp serve` · `aegis_gate_check` | ✅ |
| MCP consumer policy · audit | ✅ |
| `skill validate` · `skill activate` | ✅ |
| 官方 bundled skills（3） | ✅ |
| Redteam RT-SKILL-01..03 | ✅ |
| MCP proxy marketplace | ❌ 非目标 |

---

## 9. 非目标（v0.1）

- 不实现产品级 `tools/call` → DslPlan（FactoryOS `mcp_gateway` 职责）  
- 不替代 Cursor 内置 MCP 发现机制  
- 不做 Skill marketplace 计费（Phase 3）  

---

## 10. 关联文档

- [CHARTER.md](./CHARTER.md)  
- [GAP-ROADMAP.md](./GAP-ROADMAP.md)  
- FactoryOS 参考：`.cursor/rules/figma-ax-os-workflow.mdc` · `docs/设计/figma/Cursor-Figma接入手册.md`
