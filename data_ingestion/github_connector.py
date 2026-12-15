"""GitHub activity extractor for CogniStream."""

from __future__ import annotations

from typing import Any

from data_ingestion.base import BaseConnector
from data_ingestion.models import EventSource, UnifiedActivityEvent

GITHUB_EVENT_TYPE_MAP: dict[str, str] = {
    "PushEvent": "commit_pushed",
    "PullRequestEvent": "pr_activity",
    "PullRequestReviewEvent": "pr_review",
    "IssueCommentEvent": "pr_comment",
}


class GitHubConnector(BaseConnector):
    """Collects commits, pull requests, and review events from the GitHub REST API."""

    source = EventSource.GITHUB

    def has_live_credentials(self) -> bool:
        return bool(self.config.github_token and (self.config.github_repos or self.config.github_org))

    def fetch_mock_raw(self) -> list[dict[str, Any]]:
        return self._load_mock_json("github_raw.json")

    def fetch_live_raw(self) -> list[dict[str, Any]]:
        headers = {
            "Authorization": f"Bearer {self.config.github_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        all_events: list[dict[str, Any]] = []
        repos = list(self.config.github_repos)
        if not repos and self.config.github_org:
            with self._build_client(headers=headers) as client:
                resp = self.request_with_retry(
                    client,
                    "GET",
                    f"https://api.github.com/orgs/{self.config.github_org}/repos",
                    params={"per_page": 30, "sort": "updated"},
                )
                repos = [r["full_name"] for r in resp.json() if "full_name" in r]

        with self._build_client(headers=headers) as client:
            for repo in repos:
                def fetch_page(page: int, target_repo: str = repo) -> tuple[list[dict[str, Any]], bool]:
                    resp = self.request_with_retry(
                        client,
                        "GET",
                        f"https://api.github.com/repos/{target_repo}/events",
                        params={"per_page": self.config.page_size, "page": page},
                    )
                    items = resp.json()
                    has_next = 'rel="next"' in resp.headers.get("Link", "")
                    return items, has_next

                all_events.extend(self.paginate(fetch_page, max_pages=10))
        return all_events

    def normalize_record(self, raw: dict[str, Any], is_mock: bool) -> UnifiedActivityEvent | None:
        raw_type = raw.get("type")
        timestamp = raw.get("created_at")
        actor_login = (raw.get("actor") or {}).get("login")
        if not raw_type or not timestamp or not actor_login:
            return None

        dev = self.roster.by_github.get(actor_login.lower())
        developer_id = dev.developer_id if dev else f"gh-{actor_login.lower()}"
        team_id = dev.team_id if dev else "external"
        event_type = GITHUB_EVENT_TYPE_MAP.get(raw_type, raw_type.lower())
        raw_id = str(raw.get("id", ""))
        payload = raw.get("payload") or {}

        metadata = {
            "github_event_type": raw_type,
            "repo": (raw.get("repo") or {}).get("name") or "unknown/repo",
            "action": payload.get("action"),
            "commit_count": payload.get("size") or 0,
            "ref": payload.get("ref"),
        }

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
            application="github",
            duration_seconds=0.0,
            is_mock=is_mock,
            metadata=metadata,
        )
