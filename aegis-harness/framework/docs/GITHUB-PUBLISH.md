# GitHub 首次发布清单（维护者）

> 版本 **0.5.2** Alpha。机制 Freeze；公开后仍用 [STRANGER-BLIND-TEST](./STRANGER-BLIND-TEST.md) 收盲测。

## 发布前本地检查

```bash
cd aegis-harness
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
aegisctl gate conformance
aegisctl freeze status
```

确认 **不会** 提交：`.venv/` · `.aegis/` · `_aegis_pipeline/` · `blind-strangers/` · `newcomer-fullstack/` · 密钥。

## 建议首次推送步骤

```bash
git init
git add .
git status   # 目视：无 .venv / .aegis / 密钥
git commit -m "$(cat <<'EOF'
Initial public release of Aegis Harness (aegis-govern 0.5.2).

Agentic SDLC control plane: stamp gates, PolicyEngine, evidence, host hooks.
EOF
)"

# 在 GitHub 新建空仓库后：
git branch -M main
git remote add origin git@github.com:<ORG_OR_USER>/aegis-harness.git
git push -u origin main
```

## 建库建议设置

| 项 | 建议 |
|----|------|
| Visibility | Public（或先 Private soft launch） |
| Description | Agentic SDLC control plane — gates, policy, evidence (not a coding agent) |
| Topics | `ai` `agents` `sdlc` `governance` `harness` `cursor` `mcp` `python` |
| License | Apache-2.0（已有 LICENSE） |
| About → Website / Docs | `framework/docs/QUICKSTART.md` |

推送后把 `pyproject.toml` → `[project.urls]` 里的 URL 改成真实仓库地址。

## 仓库首页应看到

- README（陌生人入口 + 四动词）  
- LICENSE · NOTICE · SECURITY · CONTRIBUTING · CODE_OF_CONDUCT  
- `framework/` · `src/` 占位 · `pyproject.toml`  

## 首期不要宣传

- 「唯一 / 最强 / 监管级已验证」（无真人 dogfood 前禁止）  
- 与 OpenCode/Codex 比 star 或执行能力  

对外一句话：**控制面，不是 coding agent。**
