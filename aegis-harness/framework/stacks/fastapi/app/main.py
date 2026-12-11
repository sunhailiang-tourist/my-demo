"""最小 FastAPI 入口。

作用：提供健康检查与脚手架探针。
业务关联：后端业务起点；后续路由挂载于此。
上游：uvicorn · 集成测试。
下游：领域服务（待扩展）。
"""

from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(title="Aegis Hosted API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """健康检查。

    功能：确认进程存活。
    业务含义：脚手架验收探针，非业务规则。
    上游：运维 / e2e。
    下游：无。
    返回：status=ok。
    """
    return {"status": "ok", "hosted_by": "aegis"}
