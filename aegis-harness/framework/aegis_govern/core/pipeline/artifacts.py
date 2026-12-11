"""工作流证据落盘。

作用：artifacts 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class ArtifactRef:
    bucket: str
    path: Path
    relpath: str


class PipelineArtifacts:
    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    @staticmethod
    def utc_date_str() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    @staticmethod
    def utc_time_hm() -> str:
        return datetime.now(timezone.utc).strftime("%H-%M")

    def ensure_bucket_dir(self, bucket: str) -> Path:
        if bucket not in {"dev", "test", "verify", "pm", "step-stop", "summary"}:
            raise ValueError(f"invalid bucket={bucket!r}")
        d = self.ctx.pipeline_dir / self.utc_date_str() / bucket
        d.mkdir(parents=True, exist_ok=True)
        return d

    def write_artifact(
        self,
        *,
        bucket: str,
        stem: str,
        content: str,
        suffix: str = ".md",
    ) -> ArtifactRef:
        d = self.ensure_bucket_dir(bucket)
        path = d / f"{self.utc_time_hm()}_{stem.strip().replace(' ', '_')}{suffix}"
        path.write_text(content, encoding="utf-8")
        relpath = self.ctx.rel(path)
        EvidenceChain(self.ctx).append(
            kind="artifact",
            relpath=relpath,
            content=content,
            meta={"bucket": bucket, "stem": stem},
        )
        return ArtifactRef(bucket=bucket, path=path, relpath=relpath)
