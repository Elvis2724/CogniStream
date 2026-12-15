"""Unit and integration tests for CogniStream Week 1 Data Ingestion."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from data_ingestion.base import DeveloperRoster
from data_ingestion.config import IngestionConfig
from data_ingestion.github_connector import GitHubConnector
from data_ingestion.models import DeveloperProfile, EventSource, UnifiedActivityEvent
from data_ingestion.runner import run_ingestion
from data_ingestion.slack_connector import SlackConnector
from mock_data.generator import generate_mock_datasets


def _test_config(tmp_path: Path, **overrides: object) -> IngestionConfig:
    defaults: dict[str, object] = {
        "data_mode": "mock",
        "mock_data_dir": tmp_path / "mock",
        "output_dir": tmp_path / "out",
        "backoff_base_seconds": 0.01,
    }
    defaults.update(overrides)
    return IngestionConfig(**defaults)  # type: ignore[arg-type]


def test_full_mock_ingestion_pipeline(tmp_path: Path) -> None:
    cfg = _test_config(tmp_path)
    events, stats_list = run_ingestion(config=cfg, mode="mock", generate_mock=True, days=5)

    assert len(events) > 50
    sources_seen = {e.source for e in events}
    assert sources_seen == {EventSource.GITHUB, EventSource.JIRA, EventSource.SLACK, EventSource.VSCODE}
    assert all(e.is_mock is True for e in events)
    assert all(e.timestamp.tzinfo is not None for e in events)

    # Mock generator injects duplicates; verify connectors drop them
    total_dupes = sum(s.duplicates_dropped for s in stats_list)
    assert total_dupes >= 4

    unified_file = cfg.output_dir / "unified_events.jsonl"
    assert unified_file.exists()
    lines = unified_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == len(events)


def test_slack_redacts_message_content_by_default(tmp_path: Path) -> None:
    cfg = _test_config(tmp_path, slack_collect_message_content=False)
    generate_mock_datasets(cfg.mock_data_dir, days=3)

    connector = SlackConnector(cfg)
    events, _ = connector.collect(mode="mock")

    assert len(events) > 0
    for evt in events:
        assert evt.metadata.get("content_redacted") is True
        assert "text_preview" not in evt.metadata
        assert "text" not in evt.metadata


def test_consent_opt_out_excludes_developer(tmp_path: Path) -> None:
    cfg = _test_config(tmp_path, require_consent_opt_in=True)
    generate_mock_datasets(cfg.mock_data_dir, days=3)

    roster_path = cfg.mock_data_dir / "roster.json"
    roster_json = json.loads(roster_path.read_text(encoding="utf-8"))
    for dev in roster_json["developers"]:
        if dev["developer_id"] == "dev-01":
            dev["consent_granted"] = False
    roster_path.write_text(json.dumps(roster_json), encoding="utf-8")

    events, stats_list = run_ingestion(config=cfg, mode="mock", generate_mock=False)
    assert all(e.developer_id != "dev-01" for e in events)
    assert sum(s.skipped_unconsented for s in stats_list) > 0


def test_malformed_records_are_safely_skipped(tmp_path: Path) -> None:
    cfg = _test_config(tmp_path)
    roster = DeveloperRoster(
        by_github={
            "alice": DeveloperProfile(
                developer_id="dev-a",
                display_name="Alice",
                team_id="team-x",
                role="SWE",
                github_username="alice",
                jira_account_id="j-a",
                slack_user_id="U-A",
            )
        }
    )
    connector = GitHubConnector(cfg, roster=roster)
    assert connector.normalize_record({"type": "PushEvent"}, is_mock=True) is None
    evt = connector.normalize_record(
        {
            "id": "101",
            "type": "PushEvent",
            "actor": {"login": "alice"},
            "created_at": "2026-12-10T10:15:00Z",
            "repo": {},
            "payload": {},
        },
        is_mock=False,
    )
    assert isinstance(evt, UnifiedActivityEvent)
    assert evt.developer_id == "dev-a"
    assert evt.metadata["repo"] == "unknown/repo"
    assert evt.is_mock is False


def test_github_live_pagination_and_rate_limit_retry(tmp_path: Path) -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        # Simulate HTTP 429 rate-limit on first call
        if calls["count"] == 1:
            return httpx.Response(429, headers={"Retry-After": "0.01"})
        page = request.url.params.get("page", "1")
        if page == "1":
            return httpx.Response(
                200,
                headers={"Link": '<https://api.github.com/repos/org/r/events?page=2>; rel="next"'},
                json=[
                    {
                        "id": "1",
                        "type": "PushEvent",
                        "actor": {"login": "mayalin-dev"},
                        "repo": {"name": "org/r"},
                        "created_at": "2026-12-10T10:00:00Z",
                        "payload": {"size": 2},
                    }
                ],
            )
        return httpx.Response(
            200,
            json=[
                {
                    "id": "2",
                    "type": "PullRequestReviewEvent",
                    "actor": {"login": "mayalin-dev"},
                    "repo": {"name": "org/r"},
                    "created_at": "2026-12-10T11:00:00Z",
                    "payload": {"action": "submitted"},
                }
            ],
        )

    cfg = _test_config(
        tmp_path,
        data_mode="live",
        github_token="ghp_test_token",
        github_repos=["org/r"],
    )
    generate_mock_datasets(cfg.mock_data_dir, days=1)
    connector = GitHubConnector(cfg, transport=httpx.MockTransport(handler))
    events, stats = connector.collect(mode="live")

    assert calls["count"] == 3  # 1 rate-limited + page 1 + page 2
    assert stats.mode == "live"
    assert len(events) == 2
    assert all(e.is_mock is False for e in events)
