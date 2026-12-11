# Minimal Example — Aegis Harness 演练宿主

**完整第一功能**：见 [WALKTHROUGH.md](./WALKTHROUGH.md)（预填 fixtures，步步流不变）。

日常四动词：`aegisctl solo` · `next` · `go` · `check`（见 [QUICKSTART](../../docs/QUICKSTART.md)）。

```bash
cd framework/examples/minimal
python3 -m venv .venv && source .venv/bin/activate
pip install -e ../../..
aegisctl init --profile minimal .
aegisctl doctor
aegisctl status
aegisctl gate conformance
```

## 目录

```text
minimal/
├── WALKTHROUGH.md          # 60 min 复制路径
├── walkthrough/fixtures/   # plan / step-stop / test / verify 样板
├── src/minapp/core.py      # 业务码（须 stamp）
├── tests/test_core.py      # Test Agent 专属
└── _aegis_pipeline/        # init 后生成
```

## 标准节拍（摘要）

1. `aegisctl gate materials --na --reason "demo"`
2. 写 plan → 更新 workflow_state → `aegisctl gate plan`
3. 写 test-plan → `aegisctl gate test`
4. `aegisctl gate start --step 1` → 实现 → step-stop / test / verify
5. `aegisctl gate step --step 1` → `aegisctl gate delivery`

见 [DEVELOPER-JOURNEY.md](../../docs/DEVELOPER-JOURNEY.md)
