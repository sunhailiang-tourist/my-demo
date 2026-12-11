"""Evidence chain · MCP policy · Skill validate tests."""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.mcp.policy import McpPolicy
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.project import ProjectContext
from aegis_govern.core.skill.validate import validate_skill


def test_evidence_chain_append_and_verify(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path)
    chain = EvidenceChain(ctx)
    chain.append(kind="test", relpath="foo.md", content="hello")
    errors = chain.verify()
    assert errors == []


def test_evidence_chain_detects_tamper(tmp_path: Path) -> None:
    import json

    ctx = ProjectContext(root=tmp_path)
    chain = EvidenceChain(ctx)
    chain.append(kind="test", relpath="a.md", content="a")
    chain_file = ctx.aegis_dir / "evidence" / "chain.jsonl"
    line = json.loads(chain_file.read_text(encoding="utf-8").strip())
    line["hash"] = "0" * 64
    chain_file.write_text(json.dumps(line) + "\n", encoding="utf-8")
    assert chain.verify() != []


def test_mcp_policy_aegis_always(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path, profile="minimal")
    # minimal profile has aegis always true after we added mcp section
    decision = McpPolicy(ctx).check_tool(server="aegis", tool="aegis_stamp_status")
    assert decision.allowed


def test_skill_validate_ok(tmp_path: Path) -> None:
    skill = tmp_path / "x.skill.yaml"
    skill.write_text(
        """
apiVersion: aegis.dev/v1
kind: Skill
metadata:
  id: demo
  version: "1.0.0"
  summary: demo skill
spec:
  agents: [dev]
  stamps_required: [plan.ok]
  permissions:
    read_paths: [".aegis/**"]
    write_paths: []
    forbidden_paths: ["src/**"]
""".strip(),
        encoding="utf-8",
    )
    assert validate_skill(skill) == []
