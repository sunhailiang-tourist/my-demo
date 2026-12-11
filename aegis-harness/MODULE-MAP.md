# MODULE-MAP — 仓库骨架（v0.5.2）

> **原则**：`framework/` = 框架全部 · `src/` = 业务占位。扩展只往 `framework/` 加。  
> 开源发布步骤：[framework/docs/GITHUB-PUBLISH.md](./framework/docs/GITHUB-PUBLISH.md)

```text
aegis-harness/                 # 开源仓根
├── framework/                 # 【框架】
│   ├── aegis_govern/          # Python 包（import aegis_govern · CLI aegisctl）
│   │   ├── core/ config/ cli/
│   │   └── tests/
│   ├── docs/                  # QUICKSTART · STRANGER-BLIND-TEST · CAPABILITY · …
│   ├── examples/              # minimal · todo-fullstack
│   ├── packs/ profiles/ stacks/
│   ├── console/ templates/
│   ├── skills/ spec/ conformance/
│   └── README.md
├── src/                       # 【业务占位】server · apps · tests
├── .github/                   # Issue / PR 模板
├── pyproject.toml             # 包名 aegis-govern 0.5.2
├── README.md · LICENSE · NOTICE · SECURITY · CONTRIBUTING · CODE_OF_CONDUCT
├── MODULE-MAP.md · uv.lock
└── （本地勿提交）.venv/ · .aegis/ · _aegis_pipeline/ · dogfood-*
```

## 一眼原则

| 目录 | 含义 | 谁改 |
|------|------|------|
| **`framework/`** | 框架是什么、怎么扩展、怎么证明 | 框架维护者 |
| **`src/`** | 用框架写业务时的默认落点 | 业务 / `setup` 脚手架 |

禁止再把引擎、文档、示例摊回仓库根。

## 路径常量

| 符号 | editable 含义 |
|------|----------------|
| `REPO_ROOT` | 仓库根（含 `pyproject.toml` · `src/`） |
| `FRAMEWORK_ROOT` | `REPO_ROOT/framework` |
| `PACKAGE_ROOT` | 同 `FRAMEWORK_ROOT`（wheel 时为包内扁平资产） |

```python
from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT, REPO_ROOT
```

## 注册表

| 层 | 真源 |
|----|------|
| 内核模块 | `framework/aegis_govern/core/registry.py` |
| 可配置扩展 | `framework/aegis_govern/config/registry.py` |

## 维护命令

```bash
cd aegis-harness
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
aegisctl gate conformance
aegisctl freeze status
```

## 变更纪律

- `framework/aegis_govern/core/`：Feature Freeze，默认只修漏洞/回归  
- `framework/{packs,profiles,stacks,templates,console,docs,examples}`：扩展面  
- `src/`：业务代码；须过 materials→plan→test→code  
