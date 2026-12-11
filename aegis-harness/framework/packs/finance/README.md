# Finance Pack — 交货清单

金融 / 证券宿主。`aegisctl pack apply finance` → `ceremony_tier: regulated` + S1 `final_defaults`。

## 必跑

```bash
aegisctl pack apply finance
aegisctl doctor                    # hooks enforce 必须绿
aegisctl runtime attest            # require_ring
export AEGIS_RUNTIME_RING=2        # 或宿主 AGT 状态
aegisctl independence attest --reviewer codex --reviewer human
aegisctl certify --level gold
aegisctl gate pr                   # 缺 hook → 红
aegisctl gate delivery             # + independence DSSE + ring
```

## 强制控制

| 项 | 值 |
|----|-----|
| managed-hooks.enforce | true（缺 protect-paths → 业务写/pr 红） |
| independence.enforce + require_dsse | true |
| circuit.enforce | true |
| operating_model.enforce | true |
| runtime.require_ring / min_ring | true / 2 |
| retention_days | 2555（~7y） |
| 双人 resume / 证据签名 / 红队 | ceremony regulated |

## Hook

- Cursor：`.cursor/hooks/protect-paths.py`（必装）
- Claude：`.claude/hooks/protect-paths.py` + 合并 `templates/claude/settings.hooks.json`

## 非目标

不自颁证书；外部 CAB 用 `aegisctl cab`。见 [USABLE.md](../docs/USABLE.md)。
