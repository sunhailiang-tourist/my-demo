# Aegis Govern 0.1.0 Release Notes

## 定位

**Agentic SDLC Control Plane**（非 coding agent）。步步流内核保留。

## 安装

```bash
cd aegis-harness
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
aegisctl --help
```

可选发布到 PyPI（维护者）：

```bash
pip install build twine
python -m build
# twine upload dist/*
```

## 30 分钟旅程

```bash
aegisctl init --profile minimal --tier standard
aegisctl doctor
aegisctl freeze status
aegisctl ceremony show
aegisctl runtime check
aegisctl inventory
aegisctl certify --level bronze
# 强合规交货见 docs/USABLE.md
# 审计
aegisctl audit session show
aegisctl audit reconstruct
aegisctl audit compliance
# 红队 CI 快路径
aegisctl gate red-team --ci-subset
```

## 本版能力水位

| 里程碑 | 内容 |
|--------|------|
| M1–M4 | Interceptor · Evidence · Packs · Adapters |
| M5 | Audit reconstruct · retention · platinum |
| M6 | Runtime Port · HITL · Guardian |
| M7 | AIBOM · OTel v1 · 红队 2.0 · compliance pack · **0.1.0** |

## 独立仓切分（可选）

`aegis-harness/` 已自洽（`pyproject.toml` + `src/aegis_govern`）。可整体抽出为独立 git 仓；FactoryOS 以 path / submodule 消费。

## 非目标（本版不做）

- 自研 Agent OS / 沙箱内核
- 宣称「唯一信得过」而无试点证据（见 dogfood / 试点流程）
