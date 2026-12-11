# Adapter SDK

实现 `aegis_govern.config.adapters.base.Adapter`：

```python
from aegis_govern.config.adapters.base import Adapter
from aegis_govern.core.interceptor.types import Action, ActionType

class MyAdapter(Adapter):
    name = "my-ide"

    def to_action(self, payload: dict) -> Action | None:
        path = payload.get("path")
        if not path:
            return None
        return Action(type=ActionType.WRITE, path=path, adapter=self.name)
```

## 内置

| Adapter | 模块 | 用途 |
|---------|------|------|
| Cursor | `adapters.cursor` | preToolUse · `templates/cursor/hooks/protect-paths.py` |
| Claude | `adapters.claude` + `templates/claude/hooks/protect-paths.py` | Claude Code PreToolUse |
| Codex | `adapters.codex` + `templates/codex/aegis_write_gate.py` | write_file / apply_patch · **solo 三件套** |
| OpenHands | `adapters.openhands` | Runtime action（薄） |
| CI | `adapters.ci` | 变更路径批量门禁 |

### Solo 三宿主（O4）

```bash
aegisctl init --mode solo
# Cursor: .cursor/hooks/protect-paths.py
# Claude: .claude/hooks/protect-paths.py + settings.hooks.json
# Codex:  echo '{"type":"write_file","path":"src/x.py"}' | python .aegis/codex/aegis_write_gate.py
```

禁止把适配器扩到 22 个 IDE——Solo Closure 上限就是这三件套 + CI。

## Runtime Port（M6）

写路径策略之上，另有 **Runtime Port**（`aegis_govern.core.runtime`）探测沙箱/网络：

| Port | 模块 | 说明 |
|------|------|------|
| Env | `runtime.port.EnvRuntimePort` | `AEGIS_RUNTIME_*` |
| Cursor / Claude / CI | 同模块 | 宿主启发式 |
| AGT | `AgtRuntimePort` | 状态文件/环境，**无 AGT pip 依赖** |

详见 [RUNTIME.md](./RUNTIME.md)。

## CI 示例

```python
from aegis_govern.config.adapters.ci import CiAdapter
from aegis_govern.core.project import ProjectContext

ctx = ProjectContext.discover()
decisions = CiAdapter(ctx).evaluate_paths(["src/a.py", "tests/t.py"])
assert all(d.allowed or d.next_hint for d in decisions)
```

Hook 侧：Cursor `protect_paths` 对业务/测试写已走 `PolicyEngine`（PDR+halt+stamp+runtime+HITL）。
