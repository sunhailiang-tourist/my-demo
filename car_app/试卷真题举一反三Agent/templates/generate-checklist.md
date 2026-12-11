# 举一反三出题清单（硬锁 · Agent 生成变式前必填）

## 禁止幻觉

- 未跑火花检索 → **不得编变式**
- 不得伪造中考年份、地区卷名、`k12q_` id、`source_cite`
- 出处必须能在 `huohua_search.result_paths` 指向的 JSON/MD 中对照到

## 每道错题固定顺序（不可调换）

### -1. 原卷识别（R0 · 绝对门禁 · 未通过禁止拆点/出题）

- [ ] 错题 PDF/图片已放入 `错题/`，并绑定 `source.recognition.assets`
- [ ] 双通道 OCR 完成，`recognition.passed=true`
- [ ] 题干锚点/数字与原卷 OCR 对齐（见 `_recog/*.recog.json`）

### 0. 全量锁考点（绝对门禁 · 未完成禁止检索/出题）

- [ ] 已写 `kp_audit`（schema=`juyifan-kp-audit/v1`，`complete=true`）
- [ ] `points` 覆盖本题**全部**知识点/考点；每点有 `evidence_in_stem` 可在题干核对
- [ ] `core_points` 与 `kp_audit.points.name` 一一对应
- [ ] `knowledge_path` 已写

### 1. 按点火花检索（锁 2）

- [ ] 每个考点都进入 `huohua_search.queries` / `by_point`
- [ ] 结果已落盘；`searched_at` 已填
- [ ] 变式 `matched_points` 已填；`huohua_ref.id` 在落盘中可核对且与考点有交集
- [ ] 有可匹配真题 → 至少 1 道 `huohua_real`；否则写 `real_unavailable_reason` / `search_miss`

### 2. 选题与考法（锁 1 · 同考点三形态）

- [ ] 三道变式 `question_form` 已填且 **互不相同**（受控词表，禁止形态重复）
- [ ] 三道 `exam_method` 互异
- [ ] 从检索结果中为 3 道变式选定 **互不相同** 的考法/形态
- [ ] 优先 `huohua_real`，其次 `huohua_adapted`；`synthesized` ≤ 1/3 且写 `search_miss`
- [ ] 每道变式 `matched_points` ⊆ `core_points`（禁止换考点）
- [ ] `exam_tags.source_cite` 真实可核对
- [ ] `similarity_to_source` **不含「同型」**

### 3. 自检（拿掉数字后是否仍像原题克隆？）

- [ ] 否 → 通过；是 → 重做考法
- [ ] 三道是否从不同角度考同一 `core_points`？

### 3.5 精准识别 + 视觉 + **一步到位 qa_ir（锁 3）**

对 **原题 + 每一道变式**：

- [ ] 已写 `qa_ir`（schema=`juyifan-qa-ir/v1`）：givens / asks / answer_keys / visual
- [ ] 配图题：`visual.kind` 受控；`must_labels` 齐全；图由 `render-from-ir` 生成（禁脏截图）
- [ ] 已写 `precise_check`；配图题 `stem_figure_aligned=true` + `figure_spec`
- [ ] 已写 `solution_trace`（schema=`juyifan-solution-trace/v1`）：每问至少一步，binds 落入思路
- [ ] `npm run gate` **R7 E2E + R10 思路证伪** 通过

### 4. 收尾自动门禁（禁止让用户手跑）

- [ ] Agent 自动执行 `npm run finalize`（识别批次 → R1–R10 → 结论 → 导出）
- [ ] 结论为 `PASS_DELIVERABLE`；失败则修题后复跑，不得交付

未勾选完 → 禁止导出。详见 `templates/ONE_SHOT_E2E.md`。
