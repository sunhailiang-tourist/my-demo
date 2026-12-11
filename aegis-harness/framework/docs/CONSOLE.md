# CONSOLE — 本地驾驶舱

```bash
aegisctl console
# http://127.0.0.1:8765/       驾驶舱（status · next · setup）
# http://127.0.0.1:8765/guide.html  命令毕业页
```

## 原则

- 页面 = 遥控器；真源 = 仓库文件 + `aegisctl` / `aegis_govern.core.hosting`
- **禁止**写 `.gates/*`、跳过步步流口令
- 资产在 `framework/console/`（**不**进 `src/apps`）
- 日常驾驶以 CLI 四动词为准：`solo` · `next` · `go` · `check`

## API

| 方法 | 路径 | 作用 |
|------|------|------|
| GET | `/api/status` | stamps · next · flow · denies · coherence · hosting |
| GET | `/api/cockpit` | `aegisctl solo` 文本态势 |
| POST | `/api/setup` | 一步托管（同 `aegisctl setup`） |
| POST | `/api/init` | 仅 init |
| POST | `/api/scaffold` | 装单个栈 |
| GET/POST | `/api/mcp` | 读 / 确保 aegis MCP |
| GET | `/api/skills` | 列出 `.aegis/skills` |

真源机制见 [HOSTED-CODING.md](./HOSTED-CODING.md) · [START-HERE.md](./START-HERE.md)。
