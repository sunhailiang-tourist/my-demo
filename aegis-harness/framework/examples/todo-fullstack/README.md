# Todo Fullstack Example — 双车道狗粮

> 步步流不变：后端 `_aegis_pipeline` + 前端 `_web_pipeline`。  
> 跨 lane：`frontend.depends_on → backend materials.ok`。

完整可复制步骤：[WALKTHROUGH.md](./WALKTHROUGH.md)

## 快速开始

```bash
cd framework/examples/todo-fullstack
pip install -e ../../..
aegisctl setup --profile fullstack --stack fastapi --stack react-ts .
aegisctl --lane backend next
aegisctl --lane frontend next
```

## 本目录已带

| 路径 | 用途 |
|------|------|
| `src/server/todos.py` | backend Step1 stub |
| `src/apps/web/Todos.tsx` | frontend Step1 stub |
| `src/tests/test_todos.py` | backend 验收 |
| `walkthrough/fixtures/{backend,frontend}/` | plan / step-stop / verify 填空 |

日常：`solo` · `next` · `go` · `check`（加 `--lane`）。见 [START-HERE.md](../../docs/START-HERE.md)。
