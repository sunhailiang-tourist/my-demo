# Todo Fullstack — 双车道狗粮

> 步步流不变：backend `_aegis_pipeline` + frontend `_web_pipeline` 各自垂直链。  
> 跨 lane：`frontend.depends_on: [backend]` → 前端业务写前须后端 `materials.ok`。

日常四动词：`aegisctl solo` · `next` · `go` · `check`（加 `--lane`；`check` = commit-check）。  
phase 推进：`aegisctl phase set PLANNING|CAN_TEST|CAN_CODE|DELIVERY`（或 `go` 在 next=phase 时自动执行）。

## 0. 准备

```bash
# 推荐：空目录一步托管（默认 git init + pre-commit 尝试 + activate stub）
mkdir my-app && cd my-app
pip install -e /path/to/aegis-harness[dev]
aegisctl setup --yes --mode solo --profile fullstack --stack fastapi --stack react-ts .
aegisctl ready
aegisctl --lane backend next
aegisctl --lane frontend next
```

确认 `.aegis/config.yaml` 中 frontend 含 `depends_on: [backend]`。

## 1. 后端 lane

```bash
DAY=$(date +%F)
mkdir -p _aegis_pipeline/$DAY/plan _aegis_pipeline/$DAY/test
cp framework/examples/todo-fullstack/walkthrough/fixtures/backend/materials-todos.md \
   _aegis_pipeline/$DAY/plan/
cp framework/examples/todo-fullstack/walkthrough/fixtures/backend/plan-todos.md \
   _aegis_pipeline/$DAY/plan/
# 写 test-plan 最小文件
echo '# test plan' > _aegis_pipeline/$DAY/test/test-plan-todos.md

aegisctl --lane backend gate materials --materials _aegis_pipeline/$DAY/plan/materials-todos.md
aegisctl --lane backend phase set PLANNING
# 把 workflow_state 的 plan/test_plan/materials 指到上面路径后：
aegisctl --lane backend gate plan --plan _aegis_pipeline/$DAY/plan/plan-todos.md
aegisctl --lane backend phase set CAN_TEST
aegisctl --lane backend gate test
aegisctl --lane backend phase set CAN_CODE
aegisctl --lane backend gate start --step 1
```

实现：`src/server/todos.py`；测试：`tests/test_todos.py`。

## 2. 前端 lane

无后端 `materials.ok` 时写 `src/apps/**` 应得 `lane.depends_on` DENY。

```bash
# 同理复制 frontend fixtures → _web_pipeline/$DAY/...
aegisctl --lane frontend gate materials --materials ...
aegisctl --lane frontend phase set PLANNING
aegisctl --lane frontend gate plan --plan ...
aegisctl --lane frontend phase set CAN_TEST && aegisctl --lane frontend gate test
aegisctl --lane frontend phase set CAN_CODE && aegisctl --lane frontend gate start --step 1
```

实现：`src/apps/web/Todos.tsx`。

## 3. 关 Step → 提交

复制 fixtures 下 step-stop / regression / verify（须含层界/追踪链表与「结论：通过」）后：

```bash
aegisctl --lane backend gate step --step 1
aegisctl --lane frontend gate step --step 1
aegisctl --lane backend phase set DELIVERY
aegisctl --lane frontend phase set DELIVERY
aegisctl --lane backend gate delivery
aegisctl --lane frontend gate delivery
aegisctl --lane backend check
aegisctl --lane frontend check
```

## 4. 证据

```bash
aegisctl audit verify          # hotfix 默认可非 strict
aegisctl audit verify --strict # 要签名
```

## 失败时

- DENY 含 `[FT-*]` 与修复提示；跨 lane 看 `policy_id=lane.depends_on`
- `aegisctl solo` · `aegisctl doctor` · `aegisctl next`

详见 [HOSTED-CODING.md](../../docs/HOSTED-CODING.md) · [START-HERE.md](../../docs/START-HERE.md)
