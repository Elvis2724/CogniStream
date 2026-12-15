"""Unified domain models and event schemas for CogniStream."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class EventSource(str, Enum):
    """Supported developer activity telemetry sources."""

    GITHUB = "github"
    JIRA = "jira"
    SLACK = "slack"
    VSCODE = "vscode"


class DeveloperProfile(BaseModel):
    """Metadata describing an opted-in developer."""

    developer_id: str
    display_name: str
    team_id: str
    role: str
    github_username: str
    jira_account_id: str
    slack_user_id: str
    consent_granted: bool = True


class TeamProfile(BaseModel):
    """Engineering team grouping for aggregated analytics."""

    team_id: str
    team_name: str
    focus_target_hours_per_day: float = 4.0


class UnifiedActivityEvent(BaseModel):
    """
    Normalized developer activity event shared across ingestion, processing,
    ClickHouse storage, and flow-state analytics.
    """

    event_id: str = Field(..., min_length=8, description="Deterministic unique event identifier")
    developer_id: str = Field(..., min_length=1)
    team_id: str = Field(default="unassigned")
    source: EventSource
    event_type: str = Field(..., min_length=1)
    timestamp: datetime
    application: str = Field(..., min_length=1)
    session_id: str | None = Field(default=None)
    duration_seconds: float = Field(default=0.0, ge=0.0)
    is_mock: bool = Field(
        default=False,
        description="True when generated from simulated datasets rather than live APIs.",
    )
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp", mode="before")
    @classmethod
    def ensure_utc_timestamp(cls, value: Any) -> datetime:
        """Parse ISO strings or datetimes and normalize to timezone-aware UTC."""
        if isinstance(value, str):
            normalized = value.replace("Z", "+00:00")
            dt = datetime.fromisoformat(normalized)
        elif isinstance(value, datetime):
            dt = value
        else:
            raise ValueError(f"Unsupported timestamp type: {type(value)!r}")

        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    @staticmethod
    def build_event_id(
        source: EventSource | str,
        developer_id: str,
        event_type: str,
        timestamp: datetime | str,
        raw_ref: str = "",
    ) -> str:
        """Create a deterministic SHA-256 prefix ID for idempotent deduplication."""
        src = source.value if isinstance(source, EventSource) else str(source)
        ts_str = timestamp.isoformat() if isinstance(timestamp, datetime) else str(timestamp)
        payload = f"{src}|{developer_id}|{event_type}|{ts_str}|{raw_ref}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
