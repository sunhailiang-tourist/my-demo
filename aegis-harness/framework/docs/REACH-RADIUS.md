# Reach & Radius — 可控到达增强（有限包）

> **不改步步流**：`materials.ok → plan.ok → test.ok → code.ok` 垂直链与 Step 联动语义 **锁死**。  
> **只增强**：Shell 改盘拦截 · Step 爆炸半径 · `advance` 调用既有 gate · hard-solo。  
> Freeze：本包为允许的 `reach_radius_r1_r4`；禁止借机新开 G/H 表。

## 命令

```bash
# Shell 改盘与 Write 同 PolicyEngine（hooks 已扩 Bash|Shell）
# Step 半径
aegisctl radius set --step 1 --allow src/foo/ --enforce
aegisctl radius show
aegisctl radius off

# 按 next 执行既有 gate（不改 stamp 规则）
aegisctl advance              # 预览
aegisctl advance --apply --na # materials 须显式 --na

# 更硬的一人档
aegisctl init --mode hard-solo .
```

## 步步流保证

| 项 | 状态 |
|----|------|
| stamp 仅 `aegisctl gate` 可写 | 不变 |
| 垂直链不可跳 | 不变 |
| `advance` | **只调用** 现有 `gate_materials/plan/test/start/step/delivery` |
| radius | 仅在 **已有 code.ok** 下限制业务路径前缀，不替代 stamp |

## hard-solo 额外

- `radius.enforce=true`
- `runtime.require_sandbox` + `require_ring`
- step/delivery 要求非空 `*.expected.json` fixtures

## 关联

[ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md) · [SOLO-CLOSURE.md](./SOLO-CLOSURE.md) · [FEATURE-FREEZE.md](./FEATURE-FREEZE.md)
