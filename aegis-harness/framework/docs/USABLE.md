# Aegis 可用性收尾清单（USABLE）

> **HISTORICAL**：现役入口请读 [QUICKSTART.md](./QUICKSTART.md)（v0.5 · 四动词）。  
> 本文保留早期 30 分钟路径与 Usable 勾选板供对照，**勿当开源主路径**。

> **目标**：机制 Freeze 之后，把框架打成「默认能拦住、能核验、能交付」。  
> **北极星**：[ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md) — 可控极速生产（不刻意追「唯一信得过」）。  
> **不做**：新 G/H 机制表 · 自研沙箱。

## 30 分钟主路径（历史对照）

```bash
cd aegis-harness && source .venv/bin/activate   # 或 pip install -e ".[dev]"
aegisctl init --profile minimal --tier standard /path/to/host
cd /path/to/host
aegisctl doctor
aegisctl next
aegisctl freeze status
aegisctl certify --level bronze
```

### 强合规（金融/保险/制造）

```bash
aegisctl pack apply finance   # 或 insurance / manufacturing-regulated
aegisctl doctor               # hooks enforce 必须绿
aegisctl runtime attest
export AEGIS_RUNTIME_RING=2   # 或对接 AGT 状态文件
aegisctl independence attest --reviewer codex --reviewer human
aegisctl audit verify
aegisctl audit transparency
aegisctl independence verify
aegisctl cab
aegisctl gate pr              # 缺 hook → FAIL
aegisctl gate delivery        # + DSSE + ring
```

## 拦截到达率（已落地）

| 层 | 行为 |
|----|------|
| Cursor | `.cursor/hooks/protect-paths.py` |
| Claude | `.claude/hooks/protect-paths.py` + `settings.hooks.json` |
| PolicyEngine | `managed_hooks.enforce` 缺文件 → 业务写 DENY |
| gate pr | enforce 时缺 hook → 红 |
| gate delivery | + independence DSSE + require_ring |

## 执行层（委托，不自研）

```bash
aegisctl runtime check
aegisctl runtime attest
# Pack 默认 require_ring — 无证明则 delivery 红
```

沙箱 / 杀进程属 Cursor · Claude · AGT；Aegis 只验证明存在（ASI05 Delegated）。

## Dogfood（运营 · S3）

宿主仓连续 ≥2 周步步流，勾选 `aegisctl audit pilot`。本仓不伪造。

## 验收打勾

- [ ] `init → doctor → next → certify bronze` 无口述
- [ ] 按 `next` 走完材料→plan→test→start→step→delivery
- [ ] `commit-check` 注释/harness/hooks 不过则红
- [ ] Pack apply 后卸掉 protect-paths → `gate pr` 红
- [ ] `freeze status` = ACTIVE

关联：[ONE-PERSON-LOOP.md](./ONE-PERSON-LOOP.md) · [FEATURE-FREEZE.md](./FEATURE-FREEZE.md) · [CAB.md](./CAB.md) · [ACTIVATION.md](./ACTIVATION.md)
