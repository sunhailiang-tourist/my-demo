# ONE-PERSON LOOP — 可控极速生产（框架终极奥义）

> **追求**：一个人 + Aegis，让 AI **完全可控**地为项目**尽快**生产。  
> **不刻意追求**：「唯一信得过」营销；可靠是这条闭环跑出来的结果。  
> **Freeze**：不新开 G/H；只磨这条人机控制流。

## 公式

```text
人机口令（材料已齐 → 确认规划 → 可以开始 → … → 可以提交）
  + 四 Agent 写隔离（PM / Dev / Test / Verify）
  + stamp 垂直链（仅 aegisctl gate 可写）
  + 每步证据落盘（谁做了什么、写在哪）
  + 注释门禁（怎么写的是否说得清）
  + commit-check / gate pr（提交前脚本验死）
  = 可控前提下极速可靠落地
```

## 5 分钟上手

```bash
pip install -e path/to/aegis-harness[dev]
# 推荐：前后端自动托管一步打满
aegisctl setup --yes --mode solo --profile fullstack .
# 或仅治理内核：aegisctl init --mode solo --profile minimal --tier standard .
pre-commit install    # Solo：仓库根已有 .pre-commit-config.yaml
aegisctl doctor
aegisctl solo          # 态势舱；或 aegisctl next
# 可选上手台：aegisctl console
```

> 非 solo 初始化仍可用 `aegisctl init`（pre-commit 可选）；**单人成军请用 `--mode solo`**。前后端路径托管见 [HOSTED-CODING.md](./HOSTED-CODING.md) · [SOLO-CLOSURE.md](./SOLO-CLOSURE.md)。

## 日常节拍（一人闭环）

| 你说 / 做 | Agent | 机械 |
|-----------|-------|------|
| `材料已齐` | PM/Dev 收材料 | `aegisctl gate materials` |
| `可以继续` → 写 plan | Dev | `aegisctl gate plan`（你：`确认规划`） |
| Test 写失败用例 | Test | `aegisctl gate test` |
| `可以开始` | Dev 只写本 Step | `aegisctl gate start --step N` |
| step-stop 落盘 | Dev | — |
| Step 验收 | Test → Verify | `aegisctl gate step --step N` |
| 终轮 | Test 终轮回归 | `aegisctl gate delivery` |
| `可以提交` | — | `aegisctl commit-check` → commit |

迷路时：

```bash
aegisctl solo
aegisctl next
aegisctl status
```

## 全程可追踪什么

| 问题 | 落点 |
|------|------|
| AI 做了什么判决 | `.aegis/evidence/pdr.jsonl` · `aegisctl explain <id>` |
| 写了哪些文件 | evidence chain · pipeline 落盘 |
| 计划/AC 是什么 | `_aegis_pipeline/.../plan/` |
| 注释是否说清业务 | `aegisctl comments --staged\|--changed` · commit-check |
| 提交是否过 harness | `commit-check` · `gate pr` · pre-commit |

## 提交硬门（不可跳）

```bash
aegisctl commit-check
# = usability hooks + comments(changed) + harness --tier auto --skip-pytest
```

绿了再 `可以提交` / `git commit`。

## 验收（达到奥义的打勾）

- [ ] 新人只靠 `solo` / `next` 能走完全链，无需作者口述
- [ ] 无 stamp 写业务码被 hook 拦
- [ ] 注释不过 → commit-check 红
- [ ] solo 下缺 pre-commit/hooks → doctor 红
- [ ] 一人一天内可完成「材料→delivery→commit-check」演示功能
- [ ] `freeze status` ACTIVE；Solo Closure 见 [SOLO-CLOSURE.md](./SOLO-CLOSURE.md)
- [ ] dogfood：见 [DOGFOOD.md](./DOGFOOD.md)

关联：[SOLO-CLOSURE.md](./SOLO-CLOSURE.md) · [USABLE.md](./USABLE.md) · [DEVELOPER-JOURNEY.md](./DEVELOPER-JOURNEY.md) · [GATES.md](./GATES.md)
