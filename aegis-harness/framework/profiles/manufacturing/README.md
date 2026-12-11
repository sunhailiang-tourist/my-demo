# Manufacturing Profile

**用途**：modular monolith / manufacturing-style layout — contracts + 16 项静态 harness + kernel write paths。

## 前提

消费方仓库须具备 manufacturing-style 模块化单体布局：

- `contracts/`（acceptance · openapi · cmv · repo-structure.yaml）
- `src/server/os_core/` · `src/server/api/` · `src/integration/`
- `src/tests/`（contract · workflow · integration）

本 Profile **不修改消费方代码**；检查脚本位于 `profiles/manufacturing/scripts/`，由 `aegis_govern.core.harness.launch` 注入 `AEGIS_PROJECT_ROOT` 后执行。

## 启用

```yaml
# .aegis/config.yaml
profile: manufacturing
pipeline_dir: _aegis_pipeline   # host 迁移期亦可 _factoryos_pipeline
contracts_dir: contracts
```

```bash
aegisctl harness --tier auto
aegisctl gate pr
aegisctl gate docs-sync   # 若已配置 docs 基线
```

## 与 Aegis 内核关系

| 能力 | 位置 |
|------|------|
| stamp 垂直链 | `aegis_govern/gate/` |
| 16 项 manufacturing checks | 本目录 `scripts/` |
| static_quality · deptry · gc · harness-eval | `aegis_govern/checks/` · `harness/gc.py` · `conformance/` |

可选宿主示例：FactoryOS 可将 `aegis-harness/` 作为子目录 `pip install -e aegis-harness/`，与自有 thin gate 包装并存。
