# Ceremony 升级指南 — hotfix · standard · regulated

> 选对档位，避免「太重」或「太松」。真源：`aegis_govern.core.ceremony` · [CAPABILITY.md](./CAPABILITY.md)

## 三档对比

| 档位 | 适合谁 | 材料关 | HITL 删除 | skill 签名 | 典型命令 |
|------|--------|--------|-----------|------------|----------|
| **hotfix** | 个人 solo · 原型 | N/A 可过 | hotfix 允许 | 否 | `init --mode solo`（默认） |
| **standard** | 小团队 · PR 合规 | 需材料或 --na 理由 | 删除需人审 | 否 | `ceremony set standard` |
| **regulated** | 金融/制造 | 严格 | 不可逆强制人审 | 是 | pack finance/insurance |

## 默认路径（推荐）

```text
新用户 → solo + hotfix（QUICKSTART）
稳定交付 → standard（PR 要 architecture_lock + pr_diff）
合规场景 → regulated + 对应 pack
```

## 升级命令

```bash
# 查看当前
aegisctl ceremony show

# solo 个人 → 团队标准
aegisctl ceremony set standard
aegisctl doctor

# 合规（示例）
aegisctl pack apply finance             # id=finance（非 finance-regulated）
aegisctl ceremony set regulated
```

## 升级代价（诚实说明）

| 从 → 到 | 你会多做什么 |
|---------|--------------|
| hotfix → standard | 材料关变严；DELETE/不可逆默认 HITL；PR 要 arch lock + diff |
| standard → regulated | skill 须签名；identity 强制；evidence strict |

## 降级

一般不推荐。若仅本地实验：

```bash
aegisctl ceremony set hotfix
aegisctl pack apply solo
```

降级 **不** 删除已有 evidence；stamp 链规则不变。

## 与 Reach / hard-solo

- `init --mode hard-solo`：在 solo 上叠加 radius enforce + sandbox require（高级）
- 见 [REACH-RADIUS.md](./REACH-RADIUS.md)

## 关联文档

- [QUICKSTART.md](./QUICKSTART.md) — 默认 hotfix 入门
- [SOLO-CLOSURE.md](./SOLO-CLOSURE.md) — solo 机制细节
- [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) — 内核不再扩 ceremony 种类
