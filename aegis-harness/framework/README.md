# `framework/` — 框架本体（v0.5.2）

**一句话**：开源仓里所有「框架侧」内容都在这里；业务码在仓库根的 [`src/`](../src/)。

| 读者 | 入口 |
|------|------|
| 陌生人盲测 | [docs/STRANGER-BLIND-TEST.md](./docs/STRANGER-BLIND-TEST.md) |
| 新用户 | [docs/QUICKSTART.md](./docs/QUICKSTART.md) |
| 日常 | `solo` · `next` · `go` · `check` · `phase set …` |

## 目录

| 子路径 | 是什么 | 扩展？ |
|--------|--------|--------|
| [`aegis_govern/`](./aegis_govern/README.md) | 引擎（stamp · PolicyEngine · CLI） | 慎改 core（Freeze） |
| [`docs/`](./docs/README.md) | 人读真源 | 文档 |
| [`examples/`](./examples/README.md) | 演示宿主 | 可加示例 |
| [`packs/`](./packs/) | 场景开关 | **是** |
| [`profiles/`](./profiles/) | 路径/检查骨架 | **是** |
| [`stacks/`](./stacks/) | 前后端脚手架 | **是** |
| [`console/`](./console/) | 上手台 | **是** |
| [`templates/`](./templates/) | init 落盘 | **是** |
| [`skills/`](./skills/) · [`spec/`](./spec/) · [`conformance/`](./conformance/) | Skill / 契约 / 红队 | **是** |

```text
仓库根
├── framework/   ← 增强框架
└── src/         ← 宿主业务（setup 后自动托管）
```
