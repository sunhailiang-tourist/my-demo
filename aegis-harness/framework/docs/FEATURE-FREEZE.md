# Feature Freeze — 控制面机制冻结（S0）

> **生效**：2026-08-03 · Aegis 0.1.0 收尾  
> **门禁**：禁止再开 G*/H* 机制编号表；禁止为「更安全一点」无限加内核模块。

## 冻结范围（Kernel）

以下视为**已闭环**，默认只修漏洞 / 修回归，不扩表面积：

- 步步流 stamp 垂直链 · PolicyEngine · PDR / Evidence / Merkle / BOM
- G1–G7 · H1–H15（独立性、OPA 导出、rings、transparency、circuit、凭证、Gateway、instinct、operating-model、fixtures、monitor、CAB、peer-benchmark、adapters、coherence）

## 仍允许的变更

| 允许 | 示例 |
|------|------|
| Pack / Profile | 行业默认 enforce、路径策略、检查脚本、**solo Pack** |
| 红队用例 | `conformance/redteam/cases/RT-*.yaml` |
| 适配器按合同 | 客户指定 IDE/CI 薄适配（宿主三件套已打满） |
| 文档 / 模板 | FREEZE、PILOT、CAB、**SOLO-CLOSURE** |
| 安全漏洞修复 | CVE、签名绕过、fail-open 回归 |
| Solo Closure 热修 | 仅修 O1–O7 回归；禁止新开缺口表 |
| **Reach & Radius** | Shell 同策 · radius · advance · hard-solo（**不改步步流 stamp**）见 [REACH-RADIUS.md](./REACH-RADIUS.md) |
| **Hosted Coding** | `setup`/`scaffold`/`console` · fullstack 双轨 · 官方 stacks（**不改 stamp 垂直链**）见 [HOSTED-CODING.md](./HOSTED-CODING.md) |

## 禁止

- 新的「缺口审计 → 再落地一批机制」循环（除非安全事件）
- 自研沙箱 / Agent 编排器
- 将 ASI05 标为 Full
- 无 CAB/行业 dogfood 前宣称「唯一信得过」
- Solo Closure 后再开「单人成军缺口第 N 轮」（Reach & Radius 为已批准的唯一有限增强包）
- **拆改步步流 stamp 垂直链**

## 收尾动作（S1–S4）

| ID | 状态 | 入口 |
|----|------|------|
| S0 Feature Freeze | ✅ 机制 | `aegisctl freeze status` · 本文 |
| S1 Enforce Defaults | ✅ 机制 | `aegisctl pack apply finance\|insurance\|manufacturing-regulated`（`final_defaults`） |
| S2 Sealed Anchor | ✅ 机制 | `aegisctl audit transparency` → `seal-latest.json`；可选 `AEGIS_ANCHOR_WEBHOOK` |
| S3 Dogfood | ⏳ 运营 | [DOGFOOD.md](./DOGFOOD.md) · 宿主仓 ≥2 周 + `audit pilot`（不在本仓伪造） |
| S4 CAB | ✅ 证据面 | `aegisctl cab` → 外部认证；见 [CAB.md](./CAB.md) |
| **Usable** | ✅ 拦截收尾 | [USABLE.md](./USABLE.md) · gate pr/delivery 绑 hooks · Claude hook · Pack 交货页 |
| **Solo Closure** | ✅ O1–O7 机制 | [SOLO-CLOSURE.md](./SOLO-CLOSURE.md) · `init --mode solo` · `aegisctl solo` · pack `solo` |

## 停机条件

外人无需作者口述，即可用 `audit verify` · `independence verify` · `audit transparency` · `cab` 核验关键判决与证据链；**且** Solo Closure O1–O5/O7 机制验收通过 → **机制工程停手**，O6 转运营 dogfood。

**禁止**在 Solo Closure 完成后再开「单人成军缺口第 N 轮」。

```bash
aegisctl freeze status
```
