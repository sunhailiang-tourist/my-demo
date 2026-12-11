# 举一反三验算清单（最高档 · Agent 必填）

## 原则

**题目、答案、思路任一错误，举一反三即无意义。** 未通过全部门禁，不得给用户任何 PDF/JSON。

## 出题硬锁（验算之前必须已满足）

见 `templates/generate-checklist.md` 与规则 `juyifansan.mdc`：

0. **原卷识别对齐**（R0：PDF/图片 OCR ↔ 题干；未过禁止往后）
1. **全量拆解考点/知识点**（`kp_audit` 完整；与题干可核对）
2. **按点检索火花**（`by_point`；query 覆盖全部 `core_points`）
3. **真题优先**（有命中必须 `huohua_real`；否则 `adapted`/`synthesized`+`search_miss`）
4. **同考点 · 三种不同题目形态**（`question_form` 互异；`exam_method` 互异；禁同型换数）

`npm run gate` 的 **R3** 会程序校验上述字段；未过则与验算失败同等处理。

## Agent 三轮（编写规格前完成）

### R1 独立重解
- 不看解析，完整求解，记录结果

### R2 换法复核
- 代入特殊值 / 换解法 / 逆向检验

### R3 考纲边界
- 对照 `_syllabus/jiangsu-math-zhongkao.md`，确认未超纲、表述严谨

## 附图完整性（几何等必做）

- 题干写「如图 / 见下图 / 图中」或本质依赖图形 → **必须配图**
- 附图写入 `image_refs` / `figure_paths`（真实文件）或 `figure_ascii`
- 配图题必须写 `figure_spec`（clean / source / must_show）与 `precise_check.stem_figure_aligned=true`
- PDF 导出必须嵌图；**禁止无图出卷**
- **禁止**原卷截图、水印、错题目录图；`npm run gate` R6 / `verify-figures.py` 硬检
- **禁止**为躲门禁而把几何题改成「无图文字版」

## 精准识别（每题必做 · R6）

每道原题+变式必须有 `precise_check`：

- `givens` / `asks` 非空
- `recomputed_brief` 与答案关键数值对齐
- `answer_covers_asks=true`

## 思路结构化（R10 · 每题必做）

每道原题+变式必须有 `solution_trace`：

- `steps[].claim` / `binds` 出现在 `solution`
- 覆盖全部 `qa_ir.answer_keys`
- 答案与思路双覆盖关键结论（禁「答案对、解析飘」）
- 多问号题思路分点与题干一致

## R4 程序验算规格（写 sidecar，与 Agent 结论独立）

为 **每道原题 + 每道变式** 编写 `{批次}.verify-compute.json`：

- **禁止 `answer_key`**
- 三轮验算须为 **可执行独立重算**（expr、符号分析、最值、排序、补贴等）
- **合成题 `synthesized`**：三轮须 **三种不同验算路径**
- 其他题：至少 **两种不同路径**
- Agent **自动**运行 `npm run gate` / `npm run finalize`；禁止要求用户手跑
- 运行后必须出现 `PASS_DELIVERABLE`（`*.gate-conclusion.json`）

## 失败处理

任一失败 → 修正题干/答案/解析/**附图**/验算规格 → **从 R1 重跑** → 再次自动 `gate` 通过后才可产出。
