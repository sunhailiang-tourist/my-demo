# Dogfood（S3 / Solo O6）— 运营证明清单

> **禁止**在本 harness 仓伪造试点通过。必须在真实宿主仓跑 ≥2 周。

## 最短路径

```bash
# 宿主仓
aegisctl init --mode solo --profile <profile> .
pre-commit install
aegisctl doctor
aegisctl solo
# 按 next 走完至少 1 个完整功能：材料→plan→test→start→step→delivery→commit-check
aegisctl audit pilot
```

## 勾选（全部后才算 O6 绿）

- [ ] 宿主仓连续 ≥10 个工作日使用 `aegisctl next` / `solo`
- [ ] 至少 1 次完整 `materials → delivery → commit-check` 绿提交
- [ ] 故意卸掉 protect-paths 后 `doctor` / `commit-check` 红
- [ ] 无 stamp 写业务被 hook 或 Codex gate 拒绝（留 PDR）
- [ ] `aegisctl audit pilot` 导出 `PILOT.md` 并归档到宿主 `_aegis_pipeline/`
- [ ] 无作者口述，第三人能按 ONE-PERSON-LOOP / SOLO-CLOSURE 跑通演示

## 声明

本清单是**运营证明**，不是 SOC2/ISO 证书。机制面停手条件见 [FEATURE-FREEZE.md](./FEATURE-FREEZE.md)。
