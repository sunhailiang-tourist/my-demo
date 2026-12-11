# Test · Gate A–G 与交付纪律（Aegis）

> 正式跑测前须完成 Gate A–G 承诺；**每 Step 与终轮各有独立 Test 回合**，不可省略。

## 三档 Test 回合（强制）

| 回合 | 口令 | 时机 | 落盘 | gate |
|------|------|------|------|------|
| **编码前** | `【Test模式启动】` + plan | `确认规划` 后 · 首个 `可以开始` 前 | `test-<HHmm>-<slug>.md` + failing tests | `aegisctl gate test` |
| **每 Step** | `【Test·Step N 验收】` | Dev step-stop 后 · **Verify 之前** | `test-<HHmm>-stepN-regression.md` | `gate step` 校验 |
| **终轮** | `【Test·终轮回归】` | 全部 Step `可以继续` 后 · **commit 前** | `test-<HHmm>-final-regression.md` | `aegisctl gate delivery` |

**联动门禁**：无 Dev `step-stop-*-stepN.md` → Hook 拒绝 Test 落盘 · RegressionChecker 失败。

模板：`templates/pipeline/test-step-regression-template.md` · `test-final-regression-template.md`

---

## Gate A · 全量复盘（只读）

- 模块：Profile MODULE-MAP / 写路径
- 红线：Profile REDLINES
- 契约：`contracts/` + 本轮 AC ID（若有）
- 测试布局：Profile `pytest_paths` / contract · integration

## Gate B · 测试目的

必须问你并收到回复：新增 / 缺陷 / 回归 / 验收 / 联调 / 风险评估。

## Gate C · 协作对齐（新增业务强制）

已读 Dev plan 路径，输出：plan 改动文件/接口/AC · 必测/建议测/回归范围 · 公共链路风险等级。

## Gate D · 架构质量评估承诺

交付「架构与代码质量评估」：通过 / 需改进 / 阻断 + 3–5 条可执行建议。

## Gate E · 最终交付分区承诺

- `## 📦 本次新增接口`
- `## 🔁 本次需求涉及到的接口（字段调整）`
- 全量入参/出参 JSON（多行 `json` 块，禁止 `...`）

## Gate F · 字段调整识别承诺

改动触及 Schema/响应组装 → 自动进入字段调整排查；结论「无调整」须逐文件排除依据。

## Gate G · 命名时间一致性

`test-<HHmm>-<slug>.md`：`<HHmm>`=落盘当下本地时间；mtime 与文件名差 ≤2 分钟。

---

## 每 Step 验收（`【Test·Step N 验收】`）

**输入**：plan Step N · Dev step-stop · `git diff` 本步改动面

**必须输出**：

1. **硬性验收计划执行表**（AC ID · 业务项 · pytest 证据 · PASS/FAIL）
2. **代码落位合理性**（分层 · 写路径 · 红线 · 注释）
3. **已改动代码测试报告**（用例 ID · JSON 证据）
4. **结论**：通过 / 需改进 / 阻断

若 plan 声明 UI 对账命中：抽查本 Step 接口字段 ⊇ plan §8.2「已实现」行。

```bash
aegisctl gate step --step N -k '<AC-ID>'
```

阻断 → 禁止 Verify · `测试不通过`  
需改进 → 须 `风险接受并继续` 后方可 Verify

---

## 终轮回归（`【Test·终轮回归】` · commit 前强制）

| 维度 | 要求 |
|------|------|
| 新增功能 | 本轮全部 AC 仍绿 |
| 存量功能 | Profile 全量回归路径 |
| 代码落位 | 无超 plan 文件 · 无重复逻辑 · 注释可读 |
| 优雅性 | 3–5 条终轮评估 |

```bash
aegisctl gate delivery
```

**仅** `gate delivery` 绿 + 你 `可以提交` 后，Agent 才可提示 `git commit`。

---

## 禁止替 Dev 改业务

只报 Bug + 补 `tests/**`（或 Profile `test_prefixes`）。评估「阻断」且未 `风险接受并继续` → 不得给可合并结论。
