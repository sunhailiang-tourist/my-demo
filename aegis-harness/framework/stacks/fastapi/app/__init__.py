"""FastAPI 应用包。

作用：后端 HTTP 入口包。
业务关联：宿主 API · 受 Aegis backend lane 托管。
上游：uvicorn / 网关。
下游：路由与领域服务（按宿主扩展）。
"""
