# Finance Pack — 1 天 PoC（regulated-delivery）

> 金牌 Pack 剧本：开箱 enforce + 可测差异。不宣称第三方证书。

## 目标

半天内在已有仓看到：**regulated 仪式 + finance final_defaults + 红队 CI 子集 + certify gold 路径**。

## 步骤

```bash
# 0. 准备（已有 git 仓）
export AEGIS_HUMAN=you@company.com
export AEGIS_RUNTIME_SANDBOX=1
export AEGIS_RUNTIME_RING=2

# 1. 初始化 + Pack
aegisctl init --tier regulated --strict .
aegisctl pack apply finance
aegisctl ready

# 2. 对抗与证据
aegisctl gate red-team --ci-subset
aegisctl audit verify --strict
aegisctl certify --level gold

# 3. 试点清单
aegisctl audit pilot
# → .aegis/exports/pilot/PILOT.md
```

## 验收勾选

- [ ] `pack apply finance` 后 config 含 `final_defaults` 侧车效果（hooks/circuit/independence）
- [ ] `ready` 无 BLOCKER（或 blocker 列表可解释）
- [ ] `red-team --ci-subset` 绿
- [ ] `certify --level gold` 产出证书文件
- [ ] 至少 1 次真实 DENY → `trajectory export --denies-only` 有记录

## 回退

```bash
aegisctl ceremony set hotfix
# 或恢复 .aegis/config.yaml 备份
```
