# 一步到位正确性保障策略（绝对门禁 · 写死）

> 依据 FormalAnalyticGeo（形式化 IR → 渲染 → 多级质检闭环）与 DiagramIR（在中间表示上做确定性校验，而非纯 LLM 主观打分）。

## 原则

**题干 · 配图 · 答案 · 思路 · PDF 成稿 必须同一真源（`qa_ir`），任一层证伪即整题失败。禁止挤牙膏式补洞。**

## 流水线（不可拆、不可跳）

```text
锁考点 → 火花检索
  → 写 qa_ir（givens/asks/answer_keys/visual）
  → 由 visual 规格渲染附图（禁手贴脏图）
  → precise_check 对齐
  → verify-compute 程序验算（R5）
  → 附图水印/脏图硬检（R6）
  → E2E：IR↔题↔答↔图↔PDF（R7）
  → 全绿才允许导出/交付
```

## 十一轮绝对门禁

| 轮 | 名称 | 一票否决 |
|----|------|----------|
| **R0** | **原卷识别·PDF/图片双通道** | 无错题资产；OCR 过短；题干锚点/数字与原卷对不齐 |
| R1 | 结构 | 缺字段/变式数不对 |
| R2 | 内容+有图 | 「如图」无图 |
| R3 | **考点全量拆解·三形态互异·真题优先** | 无 `kp_audit`；`question_form` 缺失/重复/近重复；`exam_method` 重复；未按点检索；假引用；有命中无 `huohua_real` |
| R4 | 难度 | 非 50/50 或降级 |
| R5 | 程序验算 | 答案算不通 |
| R6 | 精准识别+附图 | 设问未覆盖/脏图/水印 |
| R7 | 一步到位 E2E | 无 qa_ir / IR 与题答图不一致 / 成稿缺失 |
| **R8** | **论文级测量反证** | **交付图≠IR重渲染；灰环/阴影/框图像素测量失败** |
| **R9** | **论文级 PDF 审页** | **空白页、水印、异常插图堆叠** |
| **R10** | **思路结构化证伪** | **无 solution_trace；答案对解析飘；关键结论未进思路；多问号缺分点** |

## 原卷识别（R0）最低字段

```json
"source": {
  "stem": "...",
  "recognition": {
    "schema": "juyifan-source-recog/v1",
    "passed": true,
    "assets": [{ "path": "错题/xxx.pdf", "kind": "pdf", "page": 0 }],
    "alignment": { "anchor_hit_rate": 0.7, "num_hit_rate": 0.8 }
  }
}
```

- 资产必须来自批次 `错题/`（图片或 PDF）
- 双通道：PDF 文本层 + tesseract（`chi_sim+eng`）光栅 OCR
- 允许空题干：OCR 先产出 `stem_draft`，`--write` 引导定稿后再做锚点对齐
- 题干汉字锚点 / 关键数字与 OCR 语料交叉证伪；未过禁止拆点出题

## 考点绝对门禁（先于出题）

每道错题必须先写：

```json
"kp_audit": {
  "schema": "juyifan-kp-audit/v1",
  "complete": true,
  "points": [
    { "id": "kp1", "name": "圆环面积", "kind": "knowledge", "evidence_in_stem": "…题干依据…" }
  ]
}
```

- `core_points` 与 `kp_audit.points.name` **全量一一对应**；evidence 必须在题干/IR 可核对
- `huohua_search.by_point`：每个考点都有检索落盘，且 `queries` 含该考点名
- 变式必须填 `question_form`（受控词表），**与题干形态硬绑定**，且三道形态互异、不得近重复
- 同时 `exam_method` 三值互异（同考点不同考法）；禁止变式与原题/彼此骨架同型换数
- 池中有可匹配真题 → 至少 1 道 `huohua_real`，且题干与命中足够相似
- `synthesized` 必须带 `search_miss`（证明已按点检索仍不可用）
- **禁止** `e2e_pdf_pending`；`finalize` = 内容门禁 → 导出 → PDF 硬检

受控形态：`计算填空｜选择判断｜几何图形｜实际情境｜规律探究｜新定义｜程序框图｜证明说理｜分类讨论｜代数变形｜综合应用`

每道原题/变式必须有：

```json
"solution_trace": {
  "schema": "juyifan-solution-trace/v1",
  "steps": [
    { "id": "s1", "claim": "…关键推导句…", "binds": ["中间量或结论"], "ask": "q1" }
  ]
}
```

- 每个 `answer_keys.*`：**答案与思路双覆盖**
- 每个 step 的 `binds` 必须出现在 `solution` 正文
- 多问号题干的 `(1)(2)…` 必须在思路中分点出现
- 思路须有推导信号（`=`/故/所以/得…），禁止只复读答案

## 论文级实现要点

- **R8（Measurer）**：`scripts/measure-figure.py` — 按 `qa_ir.visual` 重渲染 canonical，与交付 PNG 做 MSE；圆环测灰占比与白洞；拼图测中心阴影；框图测墨迹。
- **R9（Deliverable audit）**：`scripts/verify-pdf-pages.py` — PyMuPDF 逐页光栅，拒空白/水印/异常页。

## `qa_ir` 最低字段

- `schema`: `juyifan-qa-ir/v1`
- `givens` / `asks` / `answer_keys`
- `visual.kind` + 配图题 `must_labels`；图由 `render-from-ir.py` 生成

## 题 / 答 / 思 / 验算最高档硬约束

- **题意**：`givens` 须落题干；`optional` 不得超过半数；禁止大半条件标 optional 逃对齐
- **答案**：禁止正文或 `answer_keys` 写「见解析」；各问须有可核验结论
- **思路**：禁止 `solution_trace.generated/auto`；步骤 claim+binds 须覆盖对应 `answer_keys`（禁止整篇解析代偿）
- **验算**：三轮互异独立路径；禁止纯字面量与恒等凑数（`n+0`/`n*1`/`(n+n)//2`/`abs(n)`）；须记录真实 `got`；IR↔computed↔答案交叉；Collatz 类可用 `hailstone_steps`

## 命令

```bash
# 出题收尾唯一入口（自动识别批次 + 九轮 + 结论；可选导出）
npm run gate
npm run finalize
```

## 目录约定

- **批次交付目录** `workspace/.../举一反三/`：只留 JSON、PDF、`figures/`（配图）、以及审计证据 `_huohua/` / `_recog/`
- **Agent 公共缓存** `.cache/`：R8 测量、R9 PDF 审页等临时光栅（按批次键分子目录，如 `.cache/r9/数学_七上_第二单元_260910/`），不进入交付目录
- 旧路径 `_tmp_r8_measure` / `_tmp_r9_pdf_pages` 已废弃，勿再写入批次文件夹

## Agent 禁令

- 禁止无 `qa_ir` 出题；禁止原卷截图当附图
- 禁止 R8/R9 未通过导出 PDF
- 禁止要求用户手动跑 `batch:verify`；必须自动 `gate`/`finalize`
