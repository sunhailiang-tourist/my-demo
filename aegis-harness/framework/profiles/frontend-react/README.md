# Frontend-React Profile

前端 L4 双轨 Profile：独立 `_web_pipeline` stamp 链 + activate 终轮。

## 启用

```yaml
# App 或前端仓库 .aegis/config.yaml
profile: frontend-react
pipeline_dir: _web_pipeline
cli_name: aegisctl
```

```bash
aegisctl init --profile frontend-react .
# 复制 rules：profiles/frontend-react/rules/*.mdc → .cursor/rules/
```

## 与后端双轨

同一 monorepo 可并存：

- 后端 lane：`profile: manufacturing` · `_aegis_pipeline`
- 前端：本 Profile · `_web_pipeline`

Hook `protect_paths` 按路径前缀分流；前端业务写须本轨 `code.ok`。

## 关键词扩展

`确认结构变更` · `确认越权`（见 WEB-00 / WEB-01）。
