# Aegis Harness 独立仓库 Cutover 指南

> **迁移历史文档**：Cutover 步骤含 FactoryOS 宿主操作；日常开发无需读本页。
>
> Phase 3 · 从 FactoryOS 内嵌目录拆出为独立开源仓库

---

## 1. 前置条件

- [x] `aegisctl gate conformance` 10/10 绿
- [x] `pytest` 全绿
- [x] FactoryOS `./scripts/gate` 薄包装可用
- [x] `docs/GOVERNANCE-ESSENCE.md` · `MIGRATION-MAP.md` 完整

---

## 2. Cutover 步骤

```bash
# 1. 在 GitHub 创建 github.com/<org>/aegis-harness
# 2. 从 FactoryOS 导出目录（保留 git history 可选：git subtree split）
git subtree split --prefix=aegis-harness -b aegis-export
git push aegis-origin aegis-export:main

# 3. FactoryOS 消费 published wheel
pip install aegis-govern>=0.1.0
# 或开发期：
pip install -e ./aegis-harness

# 4. FactoryOS 保留
#    - .aegis/config.yaml (profile: manufacturing)
#    - profiles/manufacturing 可 submodule 或内联
#    - scripts/gate 薄包装（已落地）
```

---

## 3. FactoryOS 集成验证

```bash
cd /path/to/FactoryOS
pip install -e aegis-harness/
./scripts/gate status
./scripts/gate conformance
aegisctl audit verify --root .
```

---

## 4. Cursor MCP 配置

```json
{
  "mcpServers": {
    "aegis": {
      "command": "aegisctl",
      "args": ["mcp", "serve", "--root", "/path/to/project"]
    }
  }
}
```

---

## 5. 发布后 FactoryOS 删除项（成熟后）

| 路径 | 动作 |
|------|------|
| `scripts/plan_gate_lib.py` | 删除 · 仅保留薄包装 |
| `scripts/step_chain_lib.py` | 删除 |
| `scripts/check_pipeline.py` | 删除 |
| `aegis-harness/` 内嵌目录 | submodule 或 pip 依赖 |

**保留**：manufacturing 专属 `scripts/check_*.py`（16 harness checks）

---

## 6. 版本策略

| 包 | 版本 |
|----|------|
| `aegis-govern` PyPI | semver · 0.1.0 α |
| FactoryOS pin | `aegis-govern>=0.1,<0.2` in pyproject optional-deps |
