# FactoryOS → Aegis Harness 全量迁移对照表

> **迁移历史文档**：本页刻意保留 FactoryOS 路径对照；非日常 API 真源。
>
> **核实范围**：2026-07-31 全量 · 非抽检  
> **图例**：✅ 已迁移 · 🟡 部分 · ⬜ 待办 · 🚫 留产品 · 🔀 通用化

---

## 1. 门禁 CLI

| FactoryOS | Aegis | 状态 | 说明 |
|-----------|-------|------|------|
| `scripts/gate_cli.py` | `aegis_govern/cli/gate.py` | 🟡 | materials/plan/test/start/step/delivery/conformance/status |
| `scripts/gate_cli.py gate pr` | `aegisctl harness --tier full` | ⬜ | PR 级 harness 待 wire |
| `scripts/web_gate_cli.py` | `profiles/frontend-react` + lane | 🟡 | profile 已定义 · web_gate 薄包装待办 |
| `scripts/plan_gate_lib.py` | `gate/stamps.py` | ✅ | stamp 读写 · workflow_state |
| `scripts/step_chain_lib.py` | `gate/step_chain.py` | ✅ | Dev/Test/Verify 联动 |
| `scripts/check_pipeline.py` | `pipeline/check.py` | ✅ | plan/test/step/delivery/state |
| `scripts/check_test_regression.py` | `step_chain.py` + gate step | ✅ | 逻辑内嵌 StepChain |
| `scripts/check_verify.py` | `step_chain.py` + gate step | ✅ | 逻辑内嵌 StepChain |
| `scripts/check_plan_spec.py` | `plan/spec.py` | ✅ | contracts 可选 |
| `scripts/pipeline_artifacts.py` | `pipeline/artifacts.py` | ✅ | 落盘日志 |
| `scripts/check_harness.py` | `harness/runner.py` | 🟡 | profile 驱动 · manufacturing 引用外部 scripts |
| `scripts/check_harness_eval.py` | `conformance/eval.py` | ✅ | HE-01..10 |
| `scripts/failure_taxonomy_lib.py` | `taxonomy.py` | ✅ | FT-* |
| `.cursor/hooks/protect-paths.py` | `templates/cursor/hooks/` | ✅ | init 复制到 `.aegis/cursor/` |

---

## 2. Harness 静态检查（16 项 · manufacturing profile 引用）

| Check ID | FactoryOS 脚本 | Aegis 归属 |
|----------|----------------|------------|
| openapi | check_openapi_schema_refs.py | manufacturing profile |
| cmv | check_cmv_sync.py | manufacturing profile |
| error_registry | check_error_registry_sync.py | manufacturing profile |
| import | check_import_boundaries.py | manufacturing profile |
| kernel_registry | check_kernel_registry.py | manufacturing profile |
| router_registry | check_router_registry.py | manufacturing profile |
| integration_registry | check_integration_registry.py | manufacturing profile |
| registry_annotations | check_registry_annotations.py | manufacturing profile |
| legacy_paths | check_legacy_paths.py | manufacturing profile |
| repo_structure | check_repo_structure.py | manufacturing profile |
| structure_change | check_structure_change.py | manufacturing profile |
| directory_readmes | check_directory_readmes.py | manufacturing profile |
| path_consistency | audit_path_consistency.py | manufacturing profile |
| redundancy | check_code_redundancy.py | manufacturing profile |
| python_comments | check_python_comments.py | manufacturing profile |
| devkit_profiles | check_devkit_profiles.py | frontend-react profile |

---

## 3. Pipeline 落盘

| FactoryOS 路径 | Aegis 路径 | 状态 |
|----------------|------------|------|
| `_factoryos_pipeline/` | `_aegis_pipeline/`（可配置） | ✅ |
| `.gates/*.ok` | 同结构 | ✅ |
| `workflow_state.md` | `templates/pipeline/workflow_state.md` | ✅ |
| `templates/plan-template.md` | `templates/pipeline/plan-template.md` | ✅ |
| `templates/test-plan-template.md` | `templates/pipeline/test-plan-template.md` | ✅ |
| `templates/step-stop-template.md` | `templates/pipeline/step-stop-template.md` | ✅ |
| `templates/verify-template.md` | `templates/pipeline/verify-template.md` | ✅ |
| `templates/materials-template.md` | `templates/pipeline/materials-template.md` | ✅ |

---

## 4. Cursor Rules / Agent 协议

| FactoryOS | Aegis | 状态 |
|-----------|-------|------|
| SH-步步流.mdc | Aegis-Core.mdc（alwaysApply） | ⬜ |
| factoryos-dev-workflow.mdc | Aegis-Dev.mdc | ✅ |
| factoryos-test-workflow.mdc | Aegis-Test.mdc | ✅ |
| factoryos-pm-workflow.mdc | Aegis-PM.mdc | ✅ |
| VERIFY-GATES → rule | Aegis-Verify.mdc | ✅ |
| WEB-00/01 web-admin | frontend-react profile + WEB 模板 | 🟡 |
| figma-ax-os-workflow.mdc | 留 FactoryOS / 可选 skill | 🚫 |

---

## 5. 文档真源

| FactoryOS `.cursor/factoryos/` | Aegis `docs/` |
|-------------------------------|---------------|
| INDEX.md · GATES.md · SH-步步流.md | GOVERNANCE-ESSENCE.md（抽离） |
| PRE-DEV-CHAIN.md · HARNESS-SCRIPTS.md | GOVERNANCE-ESSENCE §5–§7 |
| ACTIVATION.md | DEVELOPER-JOURNEY.md |
| REDLINES.md | profile architecture.lock.yaml |
| PLATFORM-FIRST-EXECUTION-STRATEGY.md | 留 FactoryOS 排期 |
| DEV/TEST/VERIFY/PM-GATES.md | templates/cursor/rules/* |

---

## 6. 产品代码（不迁移）

| 路径 | 处置 |
|------|------|
| `src/server/os_core/**` | 🚫 FactoryOS 内核实现 |
| `src/server/api/**` | 🚫 HTTP 路由 |
| `src/integration/**` | 🚫 GIP |
| `src/apps/web-admin/**` | 🚫 前端产品 · 仅 profile 消费 harness |
| `contracts/openapi/*.yaml` | 🚫 制造域契约 · manufacturing profile 路径 |

---

## 7. FactoryOS 薄包装（Phase 2c）

```bash
# 目标态：FactoryOS scripts/gate → aegisctl
./scripts/gate plan   →  aegisctl gate plan --root . 
                         + pipeline_dir=_factoryos_pipeline
```

配置示例（FactoryOS 根 `.aegis/config.yaml`）：

```yaml
pipeline_dir: _factoryos_pipeline
profile: manufacturing
contracts_dir: contracts
```

---

## 8. 验收清单

- [x] `aegisctl gate conformance` 10/10
- [x] `pipeline/check.py` 接入 gate plan/test/step/delivery
- [x] 四 Agent Cursor 模板 + Aegis-Core
- [x] manufacturing + frontend-react profiles
- [x] `aegisctl harness --tier auto`
- [x] `aegisctl mcp serve`（MCP-SKILL-SPEC v0.2）
- [x] FactoryOS `./scripts/gate` 委托 aegisctl
- [x] Evidence hash chain + `aegisctl audit export`
- [x] `aegisctl skill validate`
- [x] `aegisctl gate pr`
- [ ] 独立 GitHub 仓库 cutover（见 REPO-CUTOVER.md）
