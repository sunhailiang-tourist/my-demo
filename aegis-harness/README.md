# Aegis Harness

[![Package](https://img.shields.io/badge/package-aegis--govern-blue.svg)](./pyproject.toml)
[![CLI](https://img.shields.io/badge/CLI-aegisctl-blue.svg)](./pyproject.toml)
[![Version](https://img.shields.io/badge/version-0.5.2_Alpha-orange.svg)](./framework/docs/CHANGELOG.md)
[![License](https://img.shields.io/badge/License-Apache_2.0-green.svg)](./LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-aegis--harness-black.svg)](https://github.com/sunhailiang-tourist/aegis-harness)

<br/>

<p align="center"><b>可靠、强大的单人指挥Agents的强控制AI研发流</b></p>

<div align="center">

| AI 极速 Coding | 全流程可控 | 不黑盒 | 步步可管 | 全流程可回溯 |
|:--------------:|:----------:|:------:|:--------:|:------------:|

</div>

<br/>
<br/>

<strong>可控型AI研发框架：有 AI 写码的速度，过程不黑盒：步步可管、行为可回溯，一个人也能跑完可靠研发闭环。</strong>

<br/>

## 内置多个资深职能Agent

| 序 | 职能 | 做什么 |
|:--:|------|--------|
| 1 | **PM** | 需求规划 |
| 2 | **Dev** | 计划罗盘，拆成可执行 Step |
| 3 | **Test** | 单步测试 |
| 4 | **Verify** | 规则校验 |

## 强力反黑盒保障
| 保障 | 含义 |
|------|------|
| ✅ 产物落盘 | 每步结果进仓库，不靠聊天记录 |
| ✅ 注释过门 | 说不清的改动合不进去 |
| ✅ 轨迹可复盘 | 相位 / 拒绝 / 修复路径可回溯 |
| ✅ 迭代不靠猜 | 缺环写不进，无证合不了 |

---

## 1. 为什么选 Aegis

### 技术管理真正怕什么

Coding Agent / 执行型 Harness 已经很快，但大型项目迭代里，致命的往往不是「写得慢」，而是：

| 常见现状 | 为什么致命 |
|----------|------------|
| Agent 跟 Agent 在会话里「商量着把活干了」 | ⬛ **过程黑盒** — 事后说不清谁定的范围、哪步改了什么、依据是什么 |
| 计划、实现、测试、自审挤在同一个对话 | 🌀 **幻觉与串台** — 模型自信地宣称测过/审过，仓库里没有对应证据 |
| 只靠 Rules / 多 Agent 编排 | 🛑 **管不住手** — 提示词挡不住乱写；大仓一乱，回滚与追责极贵 |

公司与研发负责人要的是：**AI 加速 + 资深分工纪律 + 每一步可解释、可验收、可回溯。**

### Aegis 的答案

不是再做一个会聊天的 Agent，而是把项目**托管**进治理后，强制走出这条职能流水线：

| 职能 | 做什么（核心） | 机械约束 |
|------|----------------|----------|
| **PM** | 需求规划：范围、材料、AC 草案 | 不写业务码；材料落盘后才能往下 |
| **Dev** | **开发计划罗盘**：plan 拆 Step → 按 Step 实现 → step-stop 自检 | 无 `code.ok` 写不进业务目录；只做当前 Step |
| **Test** | **单步测试**：先计划、再按 Step 验收回归 | 只写测试侧；不能改业务实现「自绿」 |
| **Verify** | **规则校验**：对照 plan/AC/红线独立审阅 | 只写 verify 落盘；不写 `src` |

再叠加三件「反黑盒」硬能力：

1. **步步产物落盘** — plan / step-stop / 回归 / verify / summary 进 pipeline，不是聊天记录  
2. **注释与说明过门** — `aegisctl comments` / `check`：说不清业务的改动合不进去  
3. **轨迹可回溯** — stamp 链 + PDR / `trajectory`：相位、拒绝、修复路径可复盘  

**一句话定位：**  
执行型 Harness 用 Agent 把活干完；**Aegis 让托管后的项目在 AI 速度下，仍按资深团队的方式：分职、拆步、留证、可审。**

### 与主流 Coding Agent / Harness 的区别

| | 多数 Coding Agent / 执行 Harness | **Aegis** |
|--|----------------------------------|-----------|
| 侧重 | agent loop · 工具 · 记忆 · 沙箱（让模型能干） | **职能分权 · 步步流 · 证据 · 写路径硬门（让模型不能瞎干）** |
| 协作形态 | Agent↔Agent 会话推进，过程易黑盒 | **人授权 + 四角色分职**，每步仓库内可见 |
| 大仓迭代 | 快，但出事难追 | **步步可控、轨迹清晰、可回溯** |
| 成熟度 | 生态大 | **0.5.x Alpha**（机制 Freeze；适合团队试点，不吹「行业第一」） |

### 在 Harness 领域站哪、什么水平

业界说的 Harness 多半指 **执行侧**：agent loop、工具集、记忆、沙箱——让模型**能干活**。  
Aegis 站在另一侧：**研发治理控制面**——决定 Agent 写码时能不能写、谁能写、写完有没有证。

成熟度：**0.5.x Alpha**，机制 Feature Freeze，适合团队试点与狗粮；不宣称「行业第一」。

### 最大竞争力（与众不同的技术机制）

1. **Stamp 垂直链 fail-closed** — `.gates/*` 只允许 `aegisctl gate` 写；无环则业务路径不可写  
2. **四 Agent 写隔离是路径策略，不是聊天分身** — Test 物理上写不进业务目录  
3. **跨宿主同判决** — Cursor / Claude Code / Codex / MCP 共用 PolicyEngine  
4. **仓库托管模型** — 治理装进你的项目；执行工具可换，规矩不换  

### 引入后你要达到的目标

核心不是「多一个 Agent」，而是把研发变成**可治理、可接手、可放大**的状态：

| 目标 | 你得到什么 |
|------|------------|
| 🏗️ **项目治理明确** | 材料 → 规划 → 测试 → 按 Step 开工 → 校验 → 合入，相位与职责写在仓库里，不靠口头约定 |
| 📐 **AI 遵循架构规范** | 路径策略 + stamp + 注释/ harness 硬门；越权写码 DENY，而不是靠 Prompt 提醒 |
| 📂 **代码不黑盒，随时人可接手** | plan / step-stop / 回归 / verify / 轨迹落盘；新人按产物续作，不靠翻聊天记录 |
| 📦 **超大项目 / 超大需求可管可控** | 需求拆成 Step 迭代；前后端分 lane；每步授权、每步留证，过程可管、结果可控 |

落地到不同角色：

| 角色 | 引入后的日常目标 |
|------|------------------|
| 👤 **个人** | 一人按 PM → Dev → Test → Verify 跑完可控闭环 |
| 👥 **团队** | AI 交付有强制次序与合入硬门，而不是靠自觉 |
| 🏛️ **合规试点** | 可升 `standard` / `regulated` + Pack，证据可复盘 |

边界真源：[CAPABILITY](./framework/docs/CAPABILITY.md)（明确不做 agent loop / 自研沙箱 / 模型路由）

---

## 2. 核心机制

| 机制 | 说明 | 关键能力 |
|------|------|----------|
| **四职能分权** | PM / Dev / Test / Verify 口令切换，写路径隔离 | 角色串台直接 DENY |
| **开发计划罗盘** | Dev 将需求落成 plan，并拆成可执行 Step | 无锁定 plan 不能开工 |
| **Stamp 垂直链** | `materials → plan → test → code → delivery`，仅 `aegisctl gate` 可写 | 缺环不能写业务目录；禁止伪造 stamp |
| **单 Step 留证** | Dev step-stop → Test 单步验收 → Verify 规则校验 → `gate step` | 每步仓库内可见，可回溯 |
| **注释门禁** | `aegisctl comments`；合入走 `check` | 说不清业务的改动合不进 |
| **写文件硬闸** | Cursor/Claude hook · Codex `write_gate` · PolicyEngine | 无 stamp / 角色不对 → DENY |
| **提交硬门** | `aegisctl check` / pre-commit / `gate pr` | hooks · comments · harness 本地验死 |
| **日常驾驶** | `solo` · `next` · `go` · `check`（`aegisctl drive`） | 迷路可定位下一句口令 |

---

## 3. Agent 协作流（职能怎么协同）

> ⚠️ 口令召唤角色；rules/skills 按角色加载。**写错目录直接 DENY**（不是靠自觉）。

| 角色 | 口令 | 核心产出 | 可写 / 禁写 |
|------|------|----------|-------------|
| **PM** | `【PM模式启动】` | 需求规划、材料、AC 草案 | ✅ pipeline/pm · 🚫 业务码 |
| **Dev** | `【Dev模式启动】` / `【WebDev模式启动】` | **计划罗盘（plan + Step 拆分）**、本 Step 代码、step-stop | ✅ 须 `code.ok` · 🚫 冒充测试/校验 |
| **Test** | `【Test模式启动】` / `【Test·Step N 验收】` | 测试计划 + **单步回归结论** | ✅ `tests/**` · 🚫 改业务实现 |
| **Verify** | `【Verify回合】Step N` | **规则 / AC / 红线校验结论** | ✅ `verify/` · 🚫 一切业务码 |

人授权词：`材料已齐` · `可以继续` · `确认规划` · `可以开始` · `可以提交`。

### 协同顺序

| 序 | 谁在做 | 你说 / 动作 | 机械命令 | 说明 |
|----|--------|-------------|----------|------|
| 1 | PM | 「材料已齐」 | `gate materials` | 需求规划落盘后放行 |
| 2 | Dev | 「确认规划」 | `gate plan` | 计划罗盘锁定，Step 清单可见 |
| 3 | Test | （测试计划就绪） | `gate test` | 单测策略先于开工 |
| 4 | 你 | 「可以开始」 | `gate start --step N` | 仅授权当前 Step 开写 |
| 5 | Dev | 实现 Step N（注释说清） | step-stop 落盘 | 本步做了什么，仓库内可见 |
| 6 | Test → Verify | Step N 验收 + 规则校验 | `gate step` | 互不信任；结论落盘 |
| 7 | （循环） | 下一 Step | 重新 `gate start` | ⚠️ 上一轮 `code.ok` 已作废 |
| 8 | 终轮 | 「可以提交」 | `gate delivery` → `aegisctl check` → `commit` | 含注释门；无证合不进 |

📘 细则：`framework/docs/*-GATES.md` · 一人闭环：[ONE-PERSON-LOOP](./framework/docs/ONE-PERSON-LOOP.md)

---

## 4. 步步流（拆分清晰、步步可回溯）

> ⚠️ 每条 lane（backend / frontend）**独立一套 stamp**，**不可跳步**。

| 阶段 | 触发 / 动作 | Stamp / 产物 | 含义 |
|------|-------------|--------------|------|
| 1 | 「材料已齐」 | `materials.ok` | 📌 需求侧有据 |
| 2 | 「确认规划」 | `plan.ok` | 🧭 罗盘与 Step 清单锁定 |
| 3 | Test 计划就绪 | `test.ok` | 🧪 单测策略先于开工 |
| 4 | 「可以开始」 | `code.ok` | ✍️ 仅当前 Step 授权开写 |
| 5 | Dev 实现 + 注释 | step-stop | 📂 本步内容仓库内可见 |
| 6 | Test 单步验收 → Verify | 回归 / verify 落盘 | 🔍 互不信任，结论可审 |
| 7 | `gate step` | **作废** `code.ok` | ♻️ 收证；下一步须重新授权 |
| 8 | 终轮 delivery → check | 可提交 | 🚪 无证 / 注释不过 → 合不进 |

🔎 回溯入口：`_aegis_pipeline/`（前端 `_web_pipeline/`）· `aegisctl trajectory` · PDR  
📘 真源：[SH-STEP-FLOW](./framework/docs/SH-STEP-FLOW.md)

---

## 5. 在 Cursor / Claude Code / Codex 里怎么用

> 先完成 §6 托管，再打开**业务仓**。三端口令与步步流相同，差异只在钩子挂载。

### 5.1 公共

```bash
cd /path/to/your-project
aegisctl ready && aegisctl solo && aegisctl drive
# 推进：next → go；或 gate … / phase set …
```

### 5.2 Cursor

```bash
aegisctl cursor sync
aegisctl daemon start
```

1. 打开业务仓 → **Settings → MCP → Reload**  
2. 贴角色口令（先 PM 规划，再 Dev 罗盘，再 Test / Verify）  
3. 你说授权词 → `aegisctl go`（或 `gate …`）  
4. Agent 写文件走 `protect-paths`；DENY 则按修复命令处理  
5. `gate delivery` → `aegisctl check` → commit  

### 5.3 Claude Code

`setup`/`sync` 写入 `.claude/hooks/protect-paths.py`（及 hooks 配置）。  
同一套四职能口令与授权词；写路径与 Cursor **同一 PolicyEngine**；终端同样 `solo/next/go/check`。  
见 [ADAPTERS](./framework/docs/ADAPTERS.md) · [ACTIVATION](./framework/docs/ACTIVATION.md)

### 5.4 Codex

`solo` 同步 `.aegis/codex/aegis_write_gate.py`（闸 `write_file` / `apply_patch`）。  
会话内按 PM→Dev 罗盘→Test 单步→Verify 推进；合入前统一 `aegisctl check`。

---

## 6. 新项目 / 老项目怎么托管

托管 = 把治理装进**你的仓库**：hooks + 四职能规则 + stamp/证据目录。托管后写业务码即受步步流约束——**这就是「不黑盒」的前提。**

### 安装 CLI

```bash
git clone https://github.com/sunhailiang-tourist/aegis-harness.git
cd aegis-harness
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
```

### 老项目（主路径）

```bash
cd /path/to/your-existing-project
aegisctl setup --yes --mode solo --profile fullstack \
  --stack fastapi --stack react-ts .
# 或仅治理：aegisctl init --mode solo --profile minimal .
aegisctl ready && aegisctl solo
```

| 路径 | lane | Dev 口令 |
|------|------|----------|
| `src/server/**` | backend | `【Dev模式启动】` |
| `src/apps/**` | frontend | `【WebDev模式启动】` |

```bash
aegisctl --lane backend next
aegisctl --lane frontend next
```

### 新项目

```bash
aegisctl new my-app && cd my-app && aegisctl ready && aegisctl solo
```

### 接入完成标准

- [ ] `ready`/`doctor` 无 BLOCKER  
- [ ] 无 `code.ok` 写业务文件被 **DENY**  
- [ ] 走通「PM 规划 → Dev 罗盘/Step → Test 单步 → Verify」至少一步并有落盘  
- [ ] `aegisctl check` 可执行（注释不过应红）  

详述：[HOSTED-CODING](./framework/docs/HOSTED-CODING.md)

```bash
aegisctl scenario list    # hotfix-solo / pr-team / regulated-delivery
aegisctl ceremony set standard
```

---

## 7. 文档与核验

| 文档 | 用途 |
|------|------|
| [ONE-PERSON-LOOP](./framework/docs/ONE-PERSON-LOOP.md) | 反黑盒一人闭环 |
| [QUICKSTART](./framework/docs/QUICKSTART.md) | 命令速查 |
| [HOSTED-CODING](./framework/docs/HOSTED-CODING.md) | 托管 |
| [CAPABILITY](./framework/docs/CAPABILITY.md) | 边界 |

```bash
pytest -q && aegisctl gate conformance && aegisctl freeze status
```

[CONTRIBUTING](./CONTRIBUTING.md) · [SECURITY](./SECURITY.md) · [Apache-2.0](./LICENSE)
