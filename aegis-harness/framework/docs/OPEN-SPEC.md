# Aegis Open Spec — Agentic SDLC Control Plane

> 版本：v1.0 · 2026-08-03  
> 品类：研发治理控制面（非 Agent 运行时）

## 1. 核心不变式

1. **步步流保留**：`materials → plan → test → code` stamp 垂直链不可跳。  
2. **Fail-closed**：策略引擎错误 / 缺配置 → deny。  
3. **判断权在平台**：模型不可自写 `.gates/*`。  
4. **证明优于宣称**：`FT-CLAIM-GREEN`；证书可核验。

## 2. 机器契约

| Schema | 路径 |
|--------|------|
| Workflow | `spec/workflow.schema.yaml` |
| PDR | `spec/pdr.schema.json` |
| Evidence | `spec/evidence.schema.json` |
| Certificate | `spec/certificate.schema.json` |
| OWASP 映射 | `spec/owasp-asi-matrix.yaml` |
| OWASP 覆盖 | `spec/owasp-coverage.yaml` |

## 3. 扩展点

| 扩展 | 方式 |
|------|------|
| IDE/CI | 实现 `adapters.Adapter` |
| 行业 | `packs/<id>/pack.yaml` |
| 红队 | `conformance/redteam/cases/RT-*.yaml` |
| 检查 | Profile `harness.checks` |

## 4. 仪式档位

`hotfix` | `standard` | `regulated` — 见 `ceremony.py`。

## 5. 证书等级

| Level | 要求 |
|-------|------|
| bronze | HE + taxonomy + config |
| silver | + evidence verify + halt drill |
| gold | + red-team ≥50 + OWASP matrix |
| platinum | + coverage 表 + reconstruct + retention + runtime-port |

## 6. 参考适配器 / Runtime

见 [ADAPTERS.md](./ADAPTERS.md) · [RUNTIME.md](./RUNTIME.md)。

## 7. OWASP 诚实覆盖

`spec/owasp-coverage.yaml`：Full / Partial / **Delegated(runtime)** — 禁止虚假 Full。
