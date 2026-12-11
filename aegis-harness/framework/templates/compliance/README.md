# Aegis Compliance Evidence Templates

本目录为 **证据映射模板**（非第三方证书）。

| 文件 | 用途 |
|------|------|
| `EU-AI-Act-Art12-14.md` | 可重建 / 人审对照清单 |
| `SOC2-CC6-CC7.md` | 访问控制与监控对照 |
| `ISO42001.md` | AI 管理体系对照 |

生成完整包：

```bash
aegisctl audit compliance
# → .aegis/exports/compliance-<ts>/
```
