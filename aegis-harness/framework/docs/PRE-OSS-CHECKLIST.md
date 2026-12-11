# 开源前清单（PRE-OSS）· v0.5.2

> 机制 Freeze；开源前不做新 G/H。  
> **陌生人只发**：[STRANGER-BLIND-TEST.md](./STRANGER-BLIND-TEST.md)

---

## 总览

| # | 事项 | 谁做 | 开源门槛 | 当前 |
|---|------|------|----------|------|
| 1 | 证明能用 | 真人 + 宿主仓 | ≥4/5 盲测 · S3≥W1 | 🟡 等真人 |
| 2 | 单叙事文档 | 维护者 | 入口一致 · 0.5.2 | 🟢 |
| 3 | 可核验最小集 | 维护者 | pytest · conformance · freeze | 🟢 |
| 4 | 发布红线 | 维护者 | LICENSE · SECURITY · CONTRIBUTING | 🟢 |

---

## 1. 证明能用

### 1A 真人盲测

剧本：**[STRANGER-BLIND-TEST.md](./STRANGER-BLIND-TEST.md)** → 结果记入 [DOGFOOD-v0.5.md](./DOGFOOD-v0.5.md) 表 B。

### 1B S3

[DOGFOOD.md](./DOGFOOD.md) · 真实业务仓 ≥1 周（1.0 要 ≥2 周）。

---

## 2. 文档入口（现役）

| 读者 | 文档 |
|------|------|
| 陌生人 | STRANGER-BLIND-TEST |
| 新开发者 | QUICKSTART · START-HERE |
| 能力边界 | CAPABILITY · FEATURE-FREEZE |
| 前后端 | HOSTED-CODING · examples/todo-fullstack/WALKTHROUGH |
| 历史 | USABLE · GAP-ROADMAP · DOGFOOD-v0.3（勿当主路径） |

版本：**0.5.2** · 四动词 + `phase set` · Pack id：`finance` / `insurance` / `manufacturing-regulated` / `solo`

---

## 3. 可核验最小集

```bash
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
aegisctl gate conformance
aegisctl freeze status
```

快照（2026-08-10）：pytest **202 passed** · conformance **10/10** · freeze **ACTIVE** · setup 默认 git。

---

## 4. 发布红线

- [LICENSE](../../LICENSE) · [NOTICE](../../NOTICE) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](../../CODE_OF_CONDUCT.md) · `.github/`  
- 禁止无 dogfood 宣称唯一/最强；保持 **0.5.x Alpha** 至盲测/S3 过线  
- 推送步骤：[GITHUB-PUBLISH.md](./GITHUB-PUBLISH.md)

---

## 勾选板

- [ ] 真人盲测 ≥4/5（STRANGER-BLIND-TEST → DOGFOOD 表 B）  
- [ ] 真实仓 S3≥W1  
- [x] 入口文档 0.5.2 / 四动词 / phase / 陌生人专页  
- [x] pytest · conformance · freeze  
- [x] LICENSE · SECURITY · CONTRIBUTING · Issue/PR 模板 · NOTICE · CODE_OF_CONDUCT  
- [x] 模拟盲测 5/5（不计门禁）  
- [x] GITHUB-PUBLISH 首发清单  

推送步骤：[GITHUB-PUBLISH.md](./GITHUB-PUBLISH.md)
