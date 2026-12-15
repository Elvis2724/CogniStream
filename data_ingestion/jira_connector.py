"""Jira issue & workflow transition extractor for CogniStream."""

from __future__ import annotations

from typing import Any

from data_ingestion.base import BaseConnector
from data_ingestion.models import EventSource, UnifiedActivityEvent


class JiraConnector(BaseConnector):
    """Collects issue updates and workflow status transitions via Jira REST API v3."""

    source = EventSource.JIRA

    def has_live_credentials(self) -> bool:
        return bool(self.config.jira_base_url and self.config.jira_email and self.config.jira_api_token)

    def fetch_mock_raw(self) -> list[dict[str, Any]]:
        return self._load_mock_json("jira_raw.json")

    def fetch_live_raw(self) -> list[dict[str, Any]]:
        jql_filter = (
            f"project in ({','.join(self.config.jira_project_keys)}) ORDER BY updated DESC"
            if self.config.jira_project_keys
            else "ORDER BY updated DESC"
        )
        headers = {"Accept": "application/json"}
        auth = (self.config.jira_email, self.config.jira_api_token)
        issues: list[dict[str, Any]] = []

        with self._build_client(headers=headers, auth=auth) as client:
            start_at = 0
            while True:
                resp = self.request_with_retry(
                    client,
                    "GET",
                    f"{self.config.jira_base_url}/rest/api/3/search/jql",
                    params={
                        "jql": jql_filter,
                        "startAt": start_at,
                        "maxResults": self.config.page_size,
                        "expand": "changelog",
                    },
                )
                body = resp.json()
                batch = body.get("issues", [])
                issues.extend(batch)
                start_at += len(batch)
                if not batch or start_at >= body.get("total", 0):
                    break
        return issues

    def normalize_record(self, raw: dict[str, Any], is_mock: bool) -> UnifiedActivityEvent | None:
        issue_key = raw.get("key")
        timestamp = raw.get("created") or (raw.get("fields") or {}).get("updated")
        author_id = (raw.get("author") or {}).get("accountId") or (
            ((raw.get("fields") or {}).get("assignee") or {}).get("accountId")
        )
        if not issue_key or not timestamp or not author_id:
            return None

        dev = self.roster.by_jira.get(author_id)
        developer_id = dev.developer_id if dev else f"jira-{author_id}"
        team_id = dev.team_id if dev else "external"

        changelog_items = (raw.get("changelog") or {}).get("items") or []
        status_item = next((item for item in changelog_items if item.get("field") == "status"), None)
        event_type = "issue_transitioned" if status_item else "issue_updated"

        fields = raw.get("fields") or {}
        metadata = {
            "issue_key": issue_key,
            "project_key": (fields.get("project") or {}).get("key") or issue_key.split("-")[0],
            "issue_type": (fields.get("issuetype") or {}).get("name") or "Task",
            "priority": (fields.get("priority") or {}).get("name") or "Medium",
            "from_status": status_item.get("fromString") if status_item else None,
            "to_status": status_item.get("toString") if status_item else None,
        }

        raw_id = str(raw.get("id", issue_key))
        event_id = UnifiedActivityEvent.build_event_id(
            source=self.source,
            developer_id=developer_id,
            event_type=event_type,
            timestamp=timestamp,
            raw_ref=raw_id,
        )

        return UnifiedActivityEvent(
            event_id=event_id,
            developer_id=developer_id,
            team_id=team_id,
            source=self.source,
            event_type=event_type,
            timestamp=timestamp,
            application="jira",
            duration_seconds=0.0,
            is_mock=is_mock,
            metadata=metadata,
        )
