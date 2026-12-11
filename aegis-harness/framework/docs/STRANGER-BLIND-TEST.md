# 陌生人盲测剧本（复制即用 · v0.5.2）

> **给验证者**：请**不要**先读 GATES / 内核文档。只跟本页命令走，计时，卡点原样抄输出。  
> **给邀请人**：结果填回 [DOGFOOD-v0.5.md](./DOGFOOD-v0.5.md) 表 B。门槛 ≥4/5 · ≤45 分钟。

---

## 你在测什么（30 秒）

Aegis 是 **研发治理控制面**（能不能写、写到哪、何时验），**不是** Cursor/Codex 那种写代码 Agent。  
日常只记四动词：`solo` · `next` · `go` · `check`。

---

## 环境（约 2 分钟）

在 **aegis-harness 仓库根**执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'     # 含 pytest · pre-commit
aegisctl --help             # 能出版本帮助即可
```

---

## 主路径（约 10–20 分钟）

把 `YOURNAME` 换成你的名字缩写：

```bash
aegisctl new ./dogfood-app-YOURNAME    # 勿加 --no-git
cd dogfood-app-YOURNAME

aegisctl ready     # 期望：Doctor OK · 无 BLOCKER · 打印四动词
aegisctl solo      # 期望：SOLO cockpit · 有 next 提示
aegisctl next      # solo hotfix：可能自动 materials --na，再提示下一步
aegisctl drive     # 期望：打印 solo/next/go/check
aegisctl check     # 期望：Commit-check OK，或 FAIL 但带可执行修复提示
```

可选（多看 2 分钟）：

```bash
aegisctl scenario list
aegisctl scenario show hotfix-solo
```

---

## 记录表（填完发回邀请人）

| 项 | 你的填写 |
|----|----------|
| 姓名/代号 | |
| 日期 | |
| 总耗时（分钟） | |
| `ready` | OK / FAIL（附末几行） |
| `solo` | OK / FAIL |
| `next` | OK / FAIL |
| `drive` | OK / FAIL |
| `check` | OK / FAIL |
| 最大卡点（原文） | |
| 是否靠提示自愈 | 是 / 否 |
| 一句话感受 | |

**通过口径**：上述主路径命令都能跑完；`check` 绿，或 FAIL 后你能按提示自愈再绿。

---

## 常见坑（可看，勿深挖）

| 现象 | 处理 |
|------|------|
| `solo: missing .git` | 不要用 `--no-git`；或 `git init` 后 `pre-commit install` |
| `pre-commit` BLOCKER | `pip install pre-commit && pre-commit install`，再 `aegisctl ready` |
| DENY / check FAIL | 读屏上的「修复」命令 → `aegisctl next` |
| 想跳过 daemon | `AEGIS_NO_DAEMON=1` 或 `new --no-daemon`（可选） |

---

## 不要做

- 不要先读 `GATES.md` / 改 `.gates/*`
- 不要把本仓当成「又一个 coding agent」来比 OpenCode
- 不要为了过关关掉 hooks / 删 `.aegis`

更深路径（非本轮必做）：[QUICKSTART](./QUICKSTART.md) · 前后端：[HOSTED-CODING](./HOSTED-CODING.md) · 示例：[../examples/todo-fullstack/WALKTHROUGH.md](../examples/todo-fullstack/WALKTHROUGH.md)
