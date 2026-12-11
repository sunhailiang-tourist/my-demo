# 试卷真题举一反三（江苏 · 本地 Cursor Agent）

## 你怎么用

在 Cursor 对话里指定 workspace 路径，例如：

> 对 `workspace/数学/七上/第一单元/260901` 做举一反三

Agent 会从 **`错题/`** 全量读图，产出写入同批次的 **`举一反三/`**。

## workspace 目录结构

```text
workspace/
  {学科}/              数学、语文、英语 …
    {年级}/            七上、七下 …
      {单元}/          第一单元、第二单元 …
        {日期}/        260901（YYMMDD）
          错题/        ← 放入错题图片（输入）
          举一反三/    ← 自动生成 PDF 等（输出）
```

示例：

```text
workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三.json
workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三_卷1_题目.pdf
workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三_卷1_答案与思路.pdf
…（卷2、卷3 各 2 份，共 6 份 PDF）
```

**数据**：一个批次一个 JSON（`items` 里每题 = 原题 + 3 道变式）。**PDF**：三卷制，每卷「题目 + 答案与思路（表格）」。

## 项目目录

```text
试卷真题举一反三/
  workspace/           按上面结构放资料与产出
  _kb/wrongbook.jsonl  增量错题本索引
  _syllabus/           考纲
  scripts/             扫描 / 火花检索 / PDF / 入库
```

## 安装

```bash
cd 试卷真题举一反三
npm install
```

`.env` 配置火花 API（见 `.env.example`）：

```env
HUOHUA_KEY=sk-你的数据token
HUOHUA_BASE_URL=https://api.huohuaapi.com/v1
```

## 常用命令

| 命令 | 作用 |
|------|------|
| `npm run gate` | **自动识别批次** → R0–R10 十一轮校验 → 打印结论 |
| `npm run recog:backfill` | 绑定错题资产并跑原卷识别写回 |
| `npm run finalize` | gate + 自动导出 PDF |
| `npm run scan:input -- --dir workspace/数学/七上/第一单元/260901` | 解析批次，扫描 `错题/` |
| `npm run huohua:search -- --subject czsx --year 2024 --query "..."` | 火花 K12 检索 |
| `npm run batch:merge -- --dir .../举一反三 --out .../260901_举一反三.json` | 旧 wb_*.json 合并为单批次 JSON（迁移用） |
| `npm run pdf:export-batch` | 自动识别批次并导出三卷共 6 份 PDF（也可显式 `--batch`） |
| `npm run wrongbook:append -- --file rec.json` | 追加错题本 |
| `npm run wrongbook:query -- --grade 七上` | 查询错题本 |

## 门禁

- 只读 `错题/`，只写 `举一反三/`
- 不漏题、不抽样
- **硬锁 -1 / R0**：原卷 PDF/图片双通道识别 ↔ 题干交叉证伪；未过禁止拆点出题
- **硬锁 0**：全量拆解考点（`kp_audit`）→ 按点检索 → 真题优先；见 R3
- **硬锁 1**：同考点多种考法（禁同型换数）；见 `templates/generate-checklist.md`
- **硬锁 2**：先查火花真题再出题（`by_point` 落盘；禁伪造出处）；gate R3 校验
- **硬锁 3**：一步到位 E2E（`qa_ir` 真源 → IR 渲染附图 → 题/答/图/PDF 交叉证伪）；见 `templates/ONE_SHOT_E2E.md`
- **硬锁 4**：写完批次后 Agent **自动** `npm run finalize`；**禁止**要求用户手动 verify
- **硬锁 5**：`solution_trace` 思路证伪（R10）
- 验算与 E2E 全绿才出 PDF、才入库
- 正式产出：**1 个 JSON + 三卷 6 份 PDF + `*.gate-conclusion.json`**

`npm run gate` 十一轮： **R0 原卷识别** → … → E2E → **R8 测量** → **R9 PDF 审页** → **R10 思路证伪**。
