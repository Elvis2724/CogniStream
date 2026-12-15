"""Environment-driven configuration for CogniStream data ingestion."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class IngestionConfig:
    """Central configuration for all data source connectors."""

    data_mode: str = field(default_factory=lambda: os.getenv("COGNISTREAM_DATA_MODE", "mock").lower())
    mock_data_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("COGNISTREAM_DATA_DIR", "mock_data/output")
    )
    output_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data_ingestion" / "output")
    log_level: str = field(default_factory=lambda: os.getenv("COGNISTREAM_LOG_LEVEL", "INFO"))

    # GitHub
    github_token: str = field(default_factory=lambda: os.getenv("GITHUB_TOKEN", ""))
    github_org: str = field(default_factory=lambda: os.getenv("GITHUB_ORG", ""))
    github_repos: list[str] = field(default_factory=lambda: _parse_csv(os.getenv("GITHUB_REPOS")))

    # Jira
    jira_base_url: str = field(default_factory=lambda: os.getenv("JIRA_BASE_URL", "").rstrip("/"))
    jira_email: str = field(default_factory=lambda: os.getenv("JIRA_EMAIL", ""))
    jira_api_token: str = field(default_factory=lambda: os.getenv("JIRA_API_TOKEN", ""))
    jira_project_keys: list[str] = field(
        default_factory=lambda: _parse_csv(os.getenv("JIRA_PROJECT_KEYS"))
    )

    # Slack (privacy-first defaults)
    slack_bot_token: str = field(default_factory=lambda: os.getenv("SLACK_BOT_TOKEN", ""))
    slack_channel_ids: list[str] = field(
        default_factory=lambda: _parse_csv(os.getenv("SLACK_CHANNEL_IDS"))
    )
    slack_collect_message_content: bool = field(
        default_factory=lambda: _parse_bool(os.getenv("SLACK_COLLECT_MESSAGE_CONTENT"), default=False)
    )

    # VS Code / ActivityWatch
    activitywatch_base_url: str = field(
        default_factory=lambda: os.getenv("ACTIVITYWATCH_BASE_URL", "http://localhost:5600").rstrip("/")
    )
    vscode_activity_log_path: str = field(
        default_factory=lambda: os.getenv("VSCODE_ACTIVITY_LOG_PATH", "")
    )

    # HTTP Client Resilience
    request_timeout_seconds: float = 15.0
    max_retries: int = 3
    backoff_base_seconds: float = 0.5
    page_size: int = 100

    # Privacy Controls
    require_consent_opt_in: bool = field(
        default_factory=lambda: _parse_bool(os.getenv("REQUIRE_CONSENT_OPT_IN"), default=True)
    )
