# Changelog

## 0.5.2 — 2026-08-10（Fullstack newcomer friction fixes · OSS prep）

### Added
- **`aegisctl phase show|set`** — 「可以继续」等 phase 推进
- `next` / `go` 优先提示 `phase set …`
- setup：默认 **git init** · pre-commit 尝试 · `scripts/activate.sh` stub
- 开源首发：`NOTICE` · `CODE_OF_CONDUCT` · `GITHUB-PUBLISH` · `STRANGER-BLIND-TEST` · 强化 `.gitignore`

### Fixed
- harness.launch：注入/读取 **AEGIS_LANE**；fullstack 缺 scripts 时回退 frontend-react
- static_quality：只 lint **存在的**目录（修复 ruff `tests` E902）
- fullstack `lint_targets`：`src/server` · `src/tests` · `tests`
- todo-fullstack fixtures 对齐 PlanSpec / materials「需求资料」/ step-stop 自检表

## 0.5.1 — 2026-08-10（Pre-OSS verification）

### Added
- **开源物料**：根 `LICENSE` · `SECURITY.md` · `CONTRIBUTING.md` · `.github` Issue/PR 模板
- **PRE-OSS 清单** · `DOGFOOD-v0.5` / `DOGFOOD-S3-WEEK1` 运营表
- `.[dev]` 依赖含 **pre-commit**；`new` scaffold 注释过 `check`

### Fixed
- solo：`--no-git` / 无 `.git` 不再静默 `ready`/`check` 绿（BLOCKER：提交硬门需要 git）
- 入口叙事统一四动词；`finance` pack id 文档修正

## 0.5.0 — 2026-08-07（Usability Invisible · 冲 9+）

### Added
- **日常四动词**：`solo` · `next` · `go` · `check` · `aegisctl drive`
- **`aegisctl scenario list|show`** — hotfix-solo / pr-team / regulated-delivery
- **finance 金牌 Pack PoC**：`packs/finance/POC-1DAY.md`
- **GateStamps mtime 缓存** · `Decision.format_deny_screen`
- **init/new 默认拉起 hookd**（`--no-daemon` / `AEGIS_NO_DAEMON=1`）
- **solo hotfix：`next` 默认自动 materials --na**（`--no-apply-safe` 关闭）
- 测试 `test_v05_top_tier.py` · hot-path 预算门禁

### Changed
- Package / MCP / capability **0.5.0**
- QUICKSTART / CAPABILITY 对齐四动词与 Control Plane 定位
- solo 态势舱指向 `go`/`check` + trajectory/instinct 失败环

### Non-goals（不变）
- 不新增 G/H 机制表 · 不做 agent loop / 自研沙箱 / 模型路由

## 0.4.0 — 2026-08-06（Performance Top Tier · P0–P3）

### Added
- **`core/perf/`** — mtime YAML 缓存 · 非业务路径快判（`fast_eval`）
- **`core/daemon/hookd`** — Unix socket 守护进程 · `aegisctl daemon start|stop|status`
- **PDR 字节偏移索引** `pdr.idx.json` — O(1) `get(id)`
- **Evidence tail cache** — append 不再全链重读
- **增量 Merkle** `merkle_incr.json` — append 时 O(log n) 更新
- **红队并行** — `AEGIS_REDTEAM_PARALLEL=1` 可选
- **遥测异步** — `AEGIS_TELEMETRY_ASYNC=1` 可选
- **`perf_suite`** — 全量 25 项性能基准 · `python -m aegis_govern.tools.perf_suite`
- **测试** `test_perf_p0_p3.py`

### Changed
- Package / MCP / capability **0.4.0**
- `load_policy` / `load_trust` / `load_circuit_policy` / `load_runtime_policy` 走 mtime 缓存
- Circuit 内存态 + 批量刷盘（`AEGIS_CIRCUIT_FLUSH_EVERY`）
- `protect-paths.py` 优先走 hookd · fallback 子进程内判决
- `solo` / `next` / `ready` / `doctor` 可选 daemon 快路径（`AEGIS_DAEMON=auto`）

## 0.3.0 — 2026-08-06（Usability Top Tier）

### Added
- **`aegisctl new`** — 空项目 + solo init + cursor sync
- **`aegisctl cursor sync`** — hooks · rules · mcp.json → `.cursor/`
- **`aegisctl next --apply-safe`** — solo hotfix 自动 `materials --na`
- **`core/hook/host_sync.py`** — 宿主同步 · pre-commit 自动 install
- **冷机 E2E 测试** `test_v03_usability.py` · **DOGFOOD-v0.3.md** 走查模板

### Changed
- Package / MCP / capability **0.3.0** · `pyproject.toml` 对齐
- **init/new/solo** 结束自动 `sync_all_hosts`；solo 自动 `pre-commit install`（可 `--no-pre-commit`）
- **solo doctor** 要求 `.cursor/hooks` + `.cursor/mcp.json`
- **hook DENY** 附带 Cursor 口令 + 终端命令
- **solo 态势舱** 增加「Cursor / 终端」块
- **QUICKSTART** 改为 `pip install` + `aegisctl new` 优先
- **docs/README** 三层入口；**USABLE** 指向 QUICKSTART

## 0.2.1 — 2026-08-06（Open Source Readiness · 封板）

### Added
- **[QUICKSTART.md](./docs/QUICKSTART.md)** — Aegis + Cursor solo 黄金路径（30 分钟）
- **[CEREMONY-GUIDE.md](./docs/CEREMONY-GUIDE.md)** — hotfix / standard / regulated 升级指南
- **`aegisctl ready`** — 就绪检查 + QUICKSTART 引导
- **`init --strict`** — blocker 存在时非零退出
- 官方 skills：`step-stop` · `test-plan` · **RT-SKILL-03**

### Changed
- Package / MCP server / capability **0.2.1**
- **solo doctor**：至少一个执行宿主 hook（Cursor / Claude / Codex），不再强制双装
- **doctor** 输出分 `WARNINGS` / `BLOCKERS`
- **setup** 结束检查 readiness；引导 `aegisctl ready`
- CHARTER / MCP-SKILL-SPEC 与 CAPABILITY 对齐

## 0.2.0 — 2026-08-05

### Added
- **P2 表面**：`trajectory` / `host` / `heal` / `capabilities` · host-contract · sensor heal（不写 stamp）
- 能力面 `capability.HARDENED` / `EXPERIMENTAL` · [CAPABILITY.md](./CAPABILITY.md)
- Redteam handler 注册表 · certify 绑定硬化能力 · evidence/PDR 规模基线测试

### Changed
- Package version **0.2.0**
- MCP / PolicyEngine 对齐（B05）；instinct / monitoring / benchmark 标 experimental
- **拆除顶层 shim 镜像树**（约 97 文件）：唯一导入 `aegis_govern.core.*` / `config.*` / `cli.*`
- **跨 lane depends_on**（#9）· **`audit verify --strict`**（#10）· **todo-fullstack 完整狗粮**（#24）
- **#12** standard+ DELETE HITL · profile `approval_fatigue` 合并
- **#13** `skill activate` · MCP `tools_stamps` · RT-SKILL-01/02 · RT-83
- **#14** minimal/fullstack `gate.pr` 默认 architecture_lock + pr_diff；有 PR body 时 pr-trace
- **#19** stages/protect/mcp 单元负向 + pytest-cov 配置（scoped）
- **#29** plan-v2 / web-lite / step-stop / verify 填空骨架；post-edit PlanSpec 反馈
- **#39** 双 lane 并行判决 + 大批量 pr-diff 延迟基线

## 0.1.1 — 2026-08-04

### Added
- **Hosted Coding**：`aegisctl setup` / `scaffold` · profile `fullstack` 双轨 · `framework/stacks` · `aegisctl console`
- **布局清爽**：`aegis_govern` / `docs` / `examples` 收入 `framework/`；仓库根仅 `framework/` + `src/` + 包装入口

## 0.1.0 — 2026-08-03

### Added
- M5 Audit Session / reconstruct / retention / OWASP coverage / platinum certify
- M6 Runtime Port / HITL fatigue / Guardian
- M7 AIBOM (`aegisctl inventory`) · OTel semantic v1 · red-team repo cases (RT-56..75) · `audit compliance`
- **G1–G7**：Decision BOM · managed hooks · runtime attestation · Merkle/外锚 · 可逆性 HITL · trust score · `benchmark`/`audit pilot`（RT-76..79）
- **H1–H15**：cross-harness DSSE · OPA/Cedar · rings · transparency · circuit · TTL cred · Decision Gateway · instinct · operating-model · fixtures · monitor · CAB · peer-benchmark · Codex/OpenHands adapters · coherence
- **S0–S4 机制收尾**：Feature Freeze · regulated pack `final_defaults` · sealed transparency/`seal-latest.json` · CAB 文档（S3 dogfood 仍为运营）
- **Usable 收尾**：`usability.enforcement_errors` 绑 `gate pr/delivery` · Claude hook 模板 · Pack 交货 README · RT-80/81 · [USABLE.md](./USABLE.md)
- **ONE-PERSON LOOP**：`aegisctl next` · `commit-check` · status 附带下一步 · [ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md) · gate pr 含 comments(changed)
- **Solo Closure O1–O7**：`init --mode solo` · pack `solo` · `aegisctl solo` · behaviour 绑 step/delivery · Codex write gate · [SOLO-CLOSURE.md](./SOLO-CLOSURE.md) · [DOGFOOD.md](./DOGFOOD.md)
- **Reach & Radius**：Shell 改盘同策 · `radius` · `advance` · `init --mode hard-solo` · [REACH-RADIUS.md](./REACH-RADIUS.md)（**不改步步流 stamp**）
- Docs: RUNTIME.md · OTEL.md · RELEASE.md · BENCHMARK.md · FEATURE-FREEZE.md · CAB.md · USABLE.md · ONE-PERSON-LOOP.md · compliance templates
- **包布局**：`aegis_govern/` 引擎（core/config）· `framework/` 配送资产 · `src/` 业务占位 · [MODULE-MAP.md](../MODULE-MAP.md)

### Changed
- Package version **0.1.0** (Alpha)
- Evidence export includes `aibom.json`
- `gate red-team --ci-subset` / `--repo-only`
- platinum certify 增加 managed-hooks / merkle / trust / decision-bom 检查
- `audit transparency` 默认 method=`sealed`；可选 `AEGIS_ANCHOR_WEBHOOK`
- `pack apply` 写入 independence / managed-hooks / circuit / operating-model enforce 默认
- `ProjectContext.PACKAGE_ROOT` 解析支持 `core/` 下沉后的目录深度
- 内核/配置/cli/compat 源文件补齐注释文件头四要素（作用/业务关联/上游/下游）

## 0.0.0-dev — pre-release

M1–M4 control plane skeleton.
