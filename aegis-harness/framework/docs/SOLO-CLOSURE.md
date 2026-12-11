# Solo Closure — 单人成军封顶包（O1–O7）

> **状态**：落地包 · **唯一允许的单人成军补强** · 禁止再开缺口轮次  
> **北极星**：[ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md)  
> **Freeze**：不新开 G/H；本包属于 Pack / CLI 磨合 / 文档真源（见 [FEATURE-FREEZE.md](./FEATURE-FREEZE.md)）

## 公式

```text
init --mode solo
  + hooks enforce（Cursor + Claude）
  + pre-commit → commit-check
  + aegisctl solo 态势舱
  + step/delivery behaviour 左移
  + Codex write gate（三宿主）
  + deny/instinct → next 提示
  + dogfood ≥2 周
  = 单人成军闭环（然后停机）
```

## 命令

```bash
aegisctl init --mode solo --profile minimal .
pre-commit install   # 一次
aegisctl doctor --skip-conformance   # 或全量
aegisctl solo        # 迷路时
aegisctl next
aegisctl commit-check
aegisctl pack apply solo   # 已有仓补打满
```

## O1–O7 验收勾选

| ID | 项 | 验收 |
|----|-----|------|
| O1 | 默认打满 | `init --mode solo` 后有 `.pre-commit-config.yaml`；缺 hook → doctor 红 |
| O2 | 态势舱 | `aegisctl solo` 含 next + dirty 分组 + denies |
| O3 | 语义左移 | solo 下 behaviour 失败 → step/delivery 红 |
| O4 | 宿主三件套 | Cursor/Claude hooks + `.aegis/codex/aegis_write_gate.py` |
| O5 | 失败变规矩 | `next`/`solo` 展示 recent denies / instincts |
| O6 | dogfood | 见 [DOGFOOD.md](./DOGFOOD.md) · `audit pilot` |
| O7 | 文档锁死 | 本文 + ONE-PERSON-LOOP 为真源；GAP-ROADMAP = HISTORICAL |

## 永久停机

O1–O7 勾满且 dogfood 绿后：**禁止**再开「单人成军缺口第 N 轮」。仅允许安全热修与 Pack/红队。

## 关联

[USABLE.md](./USABLE.md) · [ADAPTERS.md](./ADAPTERS.md) · [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) · `packs/solo/`
