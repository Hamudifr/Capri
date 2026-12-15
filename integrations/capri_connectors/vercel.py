"""Vercel adapter: delivery evidence via deployment status.

Surfaces the latest deployment state per project so Capri can record *that
work shipped* — not just that it was reasoned about. Read-only by design: it
never deploys or mutates, only reports status.
"""

from __future__ import annotations

from .base import CapriConnectorError, ConnectorResult, HttpClient

VERCEL_API = "https://api.vercel.com"


class VercelReporter:
    """Read deployment status from Vercel projects."""

    def __init__(self, token: str) -> None:
        if not token:
            raise CapriConnectorError("VERCEL_TOKEN not set")
        self.client = HttpClient(
            token=token,
            extra_headers={"Authorization": f"Bearer {token}"},
            api_base=VERCEL_API,
        )

    def list_projects(self, *, limit: int = 50) -> list[dict]:
        data = self.client.request(
            "GET", f"/v2/projects?limit={limit}", body=None)
        return data.get("projects", []) or []

    def list_deployments(self, project_id: str = "", *, limit: int = 20,
                         target: str = "") -> list[dict]:
        path = f"/v6/deployments?limit={limit}"
        if project_id:
            path += f"&id={project_id}"
        if target:
            path += f"&target={target}"
        data = self.client.request("GET", path, body=None)
        return data.get("deployments", []) or []

    def latest_deployment(self, project_id: str) -> dict:
        deployments = self.list_deployments(project_id, limit=1)
        return deployments[0] if deployments else {}

    def status_summary(self, project_id: str = "") -> ConnectorResult:
        """Summarize delivery health.

        With no ``project_id`` this lists every accessible project and fetches
        each one's latest deployment (an N+1 read path). Pass a known
        ``project_id`` to skip the project listing and read that single project
        directly — one request instead of N+1, which is the common case.
        """
        if project_id:
            latest = self.latest_deployment(project_id)
            summary = [{
                "project": project_id,
                "latest_state": latest.get("state", "none"),
                "url": latest.get("url", ""),
                "created_at": latest.get("createdAt", ""),
            }]
        else:
            projects = self.list_projects()
            summary = []
            for proj in projects:
                pid = proj.get("id", "")
                latest = self.latest_deployment(pid)
                summary.append({
                    "project": proj.get("name", pid),
                    "latest_state": latest.get("state", "none"),
                    "url": latest.get("url", ""),
                    "created_at": latest.get("createdAt", ""),
                })
        return ConnectorResult(
            ok=True, action="vercel.status_summary", target="vercel",
            payload={"projects": summary, "count": len(summary)},
        )
