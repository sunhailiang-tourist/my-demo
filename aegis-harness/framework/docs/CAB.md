# CAB Pre-Review — 停机后的证明路径（S4）

> **本仓不自颁证书**。`aegisctl cab` 只组装证据包，供外部 CAB / 审计师预审。

## 何时用

机制面已 Feature Freeze（见 [FEATURE-FREEZE.md](./FEATURE-FREEZE.md)）后，用本命令打包可核验材料，交给第三方。

## 命令

```bash
aegisctl audit verify
aegisctl audit transparency          # 写入 sealed + seal-latest.json
aegisctl audit transparency --verify
aegisctl independence verify
aegisctl certify --level platinum
aegisctl cab --out /tmp/aegis-cab
```

## Bundle 内通常含

- evidence chain / PDR / merkle
- transparency-latest · seal-latest
- independence / operating-model
- compliance 模板（EU / ISO42001 / SOC2 映射骨架）
- FEATURE-FREEZE · 本说明（若仓库 docs 存在）

## 明确不做

- 不声称 ISO 42001 / SOC2 / EU 已认证
- 不替代 S3 dogfood（宿主 ≥2 周真实运行）
- 不新增内核机制；缺口走 Pack / red-team / 安全修复

## 停机条件（机制工程）

外人可用 `audit verify` · `independence verify` · `audit transparency --verify` · `cab` 核验 → **机制停手**，转为运营与外部认证。
