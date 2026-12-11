# Aegis 顶级可控 AI 研发框架 · 可执行落地计划

> **状态**：**M1–M7 + G1–G7 + H1–H15 已落地 · Feature Freeze（S0）**（2026-08-03）  
> **原则**：可靠 · 易用 · 易上手 · 条理清晰 · 灵活 · 可扩展  
> **品类**：Agentic SDLC Control Plane（非 coding agent）  
> **步步流**：保留为内核（materials→plan→test→code + Step 联动）  
> **机制停手**：见 [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) · `aegisctl freeze status`

---

## 0. 约束

| 原则 | 验收口径 |
|------|----------|
| 可靠 | fail-closed；PDR 可复现；`audit verify` / `certify` 可独立核验 |
| 易用 | 主路径 ≤ 5 条命令；deny 文案含下一步 |
| 易上手 | `init → doctor → certify` 30 分钟 |
| 条理 | Kernel → Adapter · Pack；禁止行业逻辑进内核 |
| 灵活 | `ceremony_tier`: hotfix / standard / regulated |
| 可扩展 | Adapter / Pack / red-team case 插件化 |

---

## 1. M1–M7 摘要

| 阶段 | 状态 |
|------|------|
| M1–M4 控制面 + Packs + Open Spec | ✅ |
| M5 监管级可重建 + platinum | ✅ |
| M6 Runtime Port + HITL + Guardian | ✅ |
| M7 可信商品化 | ✅ |

---

## 2. G1–G7 — 终局缺口闭环 ✅

| ID | 交付 | 入口 |
|----|------|------|
| G1 | Decision BOM + completeness_score | `aegisctl audit bom <pdr-id>` |
| G2 | Managed hooks + CI 旁证 | `aegisctl hooks` · doctor · RT-76 |
| G3 | Runtime attestation（可证明） | `aegisctl runtime attest` |
| G4 | Merkle root + 外锚（HMAC 默认保留） | `aegisctl audit merkle|anchor` |
| G5 | 可逆性分级 → 不可逆 HITL | PolicyEngine · RT-79 |
| G6 | Trust score + delegation | `AEGIS_TRUST_SCORE` · RT-77 |
| G7 | Benchmark CLI + pilot 模板 | `aegisctl benchmark` · `audit pilot` |

---

## 2b. H1–H15 — 信任内核 / 监管产品面 ✅

| ID | 交付 | 入口 |
|----|------|------|
| H1 | Cross-harness + DSSE | `aegisctl independence check|attest|verify` |
| H2 | OPA/Cedar 导出 | `aegisctl policy export` |
| H3 | Runtime rings | `runtime attest` + `runtime.require_ring` |
| H4 | Transparency 外锚 | `aegisctl audit transparency` |
| H5 | Circuit / blast | `aegisctl circuit status|reset` |
| H6 | Agent TTL cred | `aegisctl identity issue` |
| H7 | Decision Gateway | `aegisctl gateway <path>` |
| H8 | Instinct 进化 | `aegisctl instinct` |
| H9 | Operating model | `aegisctl operating-model show|check` |
| H10 | Approved fixtures | `aegisctl behaviour check|manifest` |
| H11 | Post-market monitor | `aegisctl monitor` |
| H12 | CAB 预审包 | `aegisctl cab` |
| H13 | Peer benchmark | `aegisctl peer-benchmark` |
| H14 | Codex/OpenHands adapters | `adapters.codex` / `openhands` |
| H15 | Coherence score | `aegisctl coherence` |

---

## 2c. S0–S4 — 机制收尾（不再开 G/H 表）

| ID | 交付 | 入口 |
|----|------|------|
| S0 | Feature Freeze | `aegisctl freeze status` · [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) |
| S1 | Pack `final_defaults` enforce | `aegisctl pack apply …` |
| S2 | Sealed transparency + seal | `aegisctl audit transparency` |
| S3 | Dogfood | 运营（宿主仓）；不伪造 |
| S4 | CAB 证据包 | `aegisctl cab` · [CAB.md](./CAB.md) |

---

## 3. 命令地图

```bash
aegisctl freeze status
aegisctl init --tier standard
aegisctl doctor
aegisctl hooks
aegisctl inventory
aegisctl runtime check|attest
aegisctl audit verify|export|reconstruct|session|retain|compliance|bom|merkle|anchor|pilot|transparency
aegisctl benchmark
aegisctl cab
aegisctl certify --level bronze|silver|gold|platinum
aegisctl gate red-team [--ci-subset] [--repo-only]
aegisctl gate materials|plan|test|start|step|delivery|pr
```

---

## 4. 关联

- [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) · [CAB.md](./CAB.md) · [RELEASE.md](./RELEASE.md) · [RUNTIME.md](./RUNTIME.md)
- [OTEL.md](./OTEL.md) · [BENCHMARK.md](./BENCHMARK.md) · [OPEN-SPEC.md](./OPEN-SPEC.md) · [ADAPTERS.md](./ADAPTERS.md)
