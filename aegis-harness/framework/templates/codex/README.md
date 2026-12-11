# Codex × Aegis（Solo O4）

把写文件请求交给 Aegis PolicyEngine（与 Cursor/Claude 同策略）：

```bash
echo '{"type":"write_file","path":"src/foo.py","agent":"dev"}' \
  | python .aegis/codex/aegis_write_gate.py
```

`allowed=false` 时不要落盘。init `--mode solo` 会复制脚本到 `.aegis/codex/`。

详见 `docs/ADAPTERS.md` · `docs/SOLO-CLOSURE.md`。
