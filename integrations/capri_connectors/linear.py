"""Linear adapter: track Capri work items and decisions as issues.

Maps a :class:`CapriRecord` to a Linear issue whose description carries the
attribution (actor, source, timestamp) and the record detail, so a tracked
issue is self-describing evidence — not just a title.
"""

from __future__ import annotations

from .base import CapriConnectorError, CapriRecord, ConnectorResult, HttpClient

LINEAR_API = "https://api.linear.app/graphql"


def _issue_body(record: CapriRecord) -> str:
    """Render a record as a Linear issue body with attribution."""
    lines = [
        f"**Kind:** {record.kind}",
        f"**Actor:** {record.actor}",
        f"**Source:** {record.source}",
        f"**Record id:** `{record.id}`",
        f"**Recorded at:** {record.timestamp}",
    ]
    if record.detail:
        lines.append("")
        lines.append(record.detail)
    if record.refs:
        lines.append("")
        lines.append("**Links:**")
        for key, value in record.refs.items():
            lines.append(f"- {key}: {value}")
    return "\n".join(lines)


class LinearTracker:
    """Create/update/read Linear issues from Capri records."""

    def __init__(self, token: str, team_id: str = "") -> None:
        if not token:
            raise CapriConnectorError("LINEAR_API_KEY not set")
        self.client = HttpClient(token=token, api_base=LINEAR_API)
        self.team_id = team_id

    def _graphql(self, query: str, variables: dict) -> dict:
        return self.client.request("POST", "/", body={
            "query": query, "variables": variables})

    def create_issue(self, record: CapriRecord, *, priority: int = 2) -> ConnectorResult:
        if not self.team_id:
            raise CapriConnectorError("LINEAR_TEAM_ID not set")
        query = (
            "mutation CreateIssue($input: IssueCreateInput!) { "
            "issueCreate(input: $input) { success issue { id identifier url "
            "title } } }"
        )
        data = self._graphql(query, {"input": {
            "teamId": self.team_id,
            "title": record.title[:255],
            "description": _issue_body(record),
            "priority": priority,
        }})
        if not data.get("issueCreate", {}).get("success"):
            raise CapriConnectorError("Linear issueCreate failed")
        issue = data["issueCreate"]["issue"]
        return ConnectorResult(
            ok=True, action="linear.create_issue", target=record.title,
            record_id=record.id, external_id=issue.get("identifier", ""),
            external_url=issue.get("url", ""),
            payload={"linear_issue_id": issue.get("id", "")},
        )

    def add_comment(self, issue_id: str, record: CapriRecord) -> ConnectorResult:
        query = (
            "mutation AddComment($input: CommentCreateInput!) { "
            "commentCreate(input: $input) { success comment { id } } }"
        )
        data = self._graphql(query, {"input": {
            "issueId": issue_id,
            "body": _issue_body(record),
        }})
        if not data.get("commentCreate", {}).get("success"):
            raise CapriConnectorError("Linear commentCreate failed")
        return ConnectorResult(
            ok=True, action="linear.add_comment", target=issue_id,
            record_id=record.id, external_id=issue_id,
            payload={"comment_id": data["commentCreate"]["comment"]["id"]},
        )

    def list_issues(self, *, limit: int = 20, team_id: str | None = None) -> list[dict]:
        tid = team_id or self.team_id
        query = (
            "query Issues($teamId: String!, $limit: Int) { "
            "issues(filter: { team: { id: { eq: $teamId } } }, "
            "first: $limit) { nodes { id identifier title state { name } "
            "createdAt } } }"
        )
        data = self._graphql(query, {"teamId": tid, "limit": limit})
        nodes = data.get("issues", {}).get("nodes", [])
        return nodes or []

    def get_issue(self, issue_ref: str) -> dict:
        query = (
            "query Issue($id: String!) { issue(id: $id) { id identifier "
            "title state { name } description } }"
        )
        data = self._graphql(query, {"id": issue_ref})
        return data.get("issue") or {}
