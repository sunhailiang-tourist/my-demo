# Aegis 关键词闸门（L1 人机轨 · 不可越级）

| 关键词 | 阶段 | 允许行为 |
|--------|------|----------|
| `材料已齐` | 材料准入 | **`aegisctl gate materials`**（写 `materials.ok`）→ 允许 Step 0 / 写 plan |
| `可以继续` | Step0 / Step 验收 | 进入规划或下一 Step |
| `确认规划` | 规划关 | plan 落盘 + **`aegisctl gate plan` 绿（plan.ok）** · **须先 materials.ok** |
| `可以开始` | 编码关 | **`aegisctl gate start --step N`（code.ok）** + 仅当前 Step 写实现 |
| `风险接受并继续` | 存量风险 / Test·Verify 需改进 | 评估为需改进且你书面接受后 |
| `测试不通过` | Step 失败 | Dev 回当前 Step 修复，禁止下一步 |
| `可以提交` | 终轮回归后 | **仅** `gate delivery` 绿 + 终轮 Test 落盘后允许 commit |

## 绝对门禁（机械 · 不可跳过 · 不认 Agent 自改 phase）

四重 stamp（**仅 `aegisctl gate` 可写** · Hook 拦截 Agent 伪造）· **垂直不可跳**：

```text
材料已齐 → gate materials → materials.ok
  → 确认规划 → gate plan → plan.ok
  → gate test → test.ok
  → 可以开始 → gate start → code.ok
```

| stamp | 写入命令 | 解锁 |
|-------|----------|------|
| `materials.ok` | `aegisctl gate materials` | 用户 **`材料已齐`** · 写 `plan-*.md` · phase≥PLANNING |
| `plan.ok` | `aegisctl gate plan` | 用户 **`确认规划`** · 写 `src/tests/**` · pipeline 落盘 |
| `test.ok` | `aegisctl gate test` | Test test-plan 就绪后 |
| `code.ok` | `aegisctl gate start --step N` | 用户 **`可以开始`** · 写业务码/迁移 |

`gate materials`：新功能 `--materials <path>`；Bug/联调 `--na --reason '…'`。  
新功能 plan 禁止 `materials.ok mode=na`。

写测/写码/`gate step` 须：**plan 文件存在** + **stamp 与 workflow_state 一致**。  
`workflow_state` 升到 `CAN_TEST`/`CAN_CODE` 时 Hook **同样校验 stamp**，禁止 Agent 自报 phase 绕门。

真源：`aegis_govern/gate/stamps.py` · `aegis_govern/hook/protect_paths.py`

## 联动门禁（Dev → Test → Verify · plan 目录隔离）

Step N 全链闭合后才允许 `gate step` 绿 / `可以继续` / 开 Step N+1 Dev：

```text
Dev step-stop-*-stepN.md
  → Test test-*-stepN-regression.md（结论：通过）
  → Verify verify-*-stepN.md（结论：通过）
  → aegisctl gate step --step N
```

真源：`aegis_govern/gate/step_chain.py` · Hook · `pipeline/regression.py` · `pipeline/verify.py` · `pipeline/check.py`

## Harness 分层（L0–L4）

| 层 | 命令 | 说明 |
|----|------|------|
| L0 contracts | `aegisctl harness --tier contracts` | 契约/OpenAPI/CMV |
| L1 boundaries | `--tier boundaries` | import/registry 边界 |
| L2 step/full | `--tier step` / `full` | 静态四门 + pytest |
| L3 pytest | `gate step -k '<AC-ID>'` | 单步验收 |
| L4 外环 | `gate harness-eval` · `gate harness-gc` · post-edit-sensor | 微评测 · 熵清理 · 编辑传感器 |

## 禁止

- 未收到关键词 → 禁止 ApplyPatch、改业务代码/迁移
- **Agent 禁止写 `.gates/*`** · 无 stamp 禁止写 `src/**` 代码
- **无「确认规划」+ plan.ok → 禁止一切 src 代码与 pipeline 落盘（plan 草稿除外）**
- 无 plan 落盘 → 禁止 Step 1 编码
- 无 test-plan → 禁止宣称「已测过」
- 无 **Step N Test 单步验收落盘** → 禁止 Verify / `gate step` / `可以继续`
- 无 **终轮 Test 回归落盘** → 禁止 `gate delivery` / 提示 commit
- pytest + CI 未绿 → 禁止输出「可继续」/「可以提交」
- 跳 Step / 超 plan → 立即停机
- Test 改业务实现 → 违规（仅写 `tests/**`）
- **乱序**：未 step-stop → Test → Verify → `gate step` 绿，禁止 `可以继续`

## PR / CI

```bash
aegisctl gate pr          # harness full + pipeline state + pytest + static + deptry
aegisctl gate delivery    # 终轮回归 + commit 前
aegisctl gate conformance # HE-01..10 黄金题
```

Profile 扩展见 `profiles/<name>/profile.yaml`。

角色细则：[DEV-GATES.md](./DEV-GATES.md) · [TEST-GATES.md](./TEST-GATES.md) · [VERIFY-GATES.md](./VERIFY-GATES.md) · [PM-GATES.md](./PM-GATES.md) · [STEP0.md](./STEP0.md) · [HARNESS-EVAL.md](./HARNESS-EVAL.md) · [ACTIVATION.md](./ACTIVATION.md)
