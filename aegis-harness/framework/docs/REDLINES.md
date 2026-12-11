# REDLINES 模板（宿主 Profile 填写）

> **本文件是通用槽位**，不是某产品的 ADR。  
> 复制到宿主 `docs/REDLINES.md` 或 `.aegis/redlines.yaml`，由 Profile 声明路径。  
> Aegis 内核只强制：stamp 链 · harness · 边界锁 · 禁止口头绿。

## 通用红线（所有 lane）

| ID | 红线 |
|----|------|
| G-01 | 无 stamp 禁止写业务码 |
| G-02 | Agent 禁止写 `.gates/*` / 伪造 phase |
| G-03 | 每 Step 须 Test→Verify→`gate step` 绿才可继续 |
| G-04 | 终轮未绿禁止宣称可提交（FT-CLAIM-GREEN） |
| G-05 | 结构变更须用户确认关键词后才 mkdir/重组 |

## 后端 lane（示例槽 · 宿主填写）

| ID | 红线（示例） |
|----|----------------|
| B-01 | 路由层禁止承载领域规则 |
| B-02 | 写路径须经统一执行/审计入口（若有） |
| B-03 | … |

## 前端 lane（建议默认）

| ID | 红线 |
|----|------|
| F-01 | 禁止 import 后端内核包；越权须「确认越权」 |
| F-02 | `src/` 一级 sector 以 architecture.lock 为准；变更须「确认结构变更」 |
| F-03 | 终轮仅 profile delivery（activate/check）；禁止用口头「绿了」代替 |
| F-04 | pages 禁止直连底层 HTTP/fetch（若 profile 声明层界） |
| F-05 | 未过 comments_ts / architecture_lock 禁止合入 |

## 校验

- 机械：`aegisctl gate delivery` · `architecture_lock` · harness  
- 人工：step-stop / Verify 勾选「本 Step 未破红线」
