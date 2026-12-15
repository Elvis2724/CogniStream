"""Base connector abstraction with rate-limit retry, pagination, deduplication, and roster mapping."""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import httpx

from data_ingestion.config import IngestionConfig
from data_ingestion.models import DeveloperProfile, EventSource, UnifiedActivityEvent

logger = logging.getLogger(__name__)


@dataclass
class IngestionStats:
    """Observability metrics returned by each connector run."""

    source: str
    raw_count: int = 0
    normalized_count: int = 0
    duplicates_dropped: int = 0
    skipped_invalid: int = 0
    skipped_unconsented: int = 0
    mode: str = "mock"


@dataclass
class DeveloperRoster:
    """Lookup tables linking external platform IDs to opted-in developer profiles."""

    by_developer_id: dict[str, DeveloperProfile] = field(default_factory=dict)
    by_github: dict[str, DeveloperProfile] = field(default_factory=dict)
    by_jira: dict[str, DeveloperProfile] = field(default_factory=dict)
    by_slack: dict[str, DeveloperProfile] = field(default_factory=dict)

    @classmethod
    def from_file(cls, roster_path: Path) -> "DeveloperRoster":
        if not roster_path.exists():
            return cls()
        payload = json.loads(roster_path.read_text(encoding="utf-8"))
        roster = cls()
        for raw_dev in payload.get("developers", []):
            dev = DeveloperProfile(**raw_dev)
            roster.by_developer_id[dev.developer_id] = dev
            roster.by_github[dev.github_username.lower()] = dev
            roster.by_jira[dev.jira_account_id] = dev
            roster.by_slack[dev.slack_user_id] = dev
        return roster


class BaseConnector(ABC):
    """Abstract base class for all CogniStream source connectors."""

    source: EventSource

    def __init__(
        self,
        config: IngestionConfig,
        roster: DeveloperRoster | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.config = config
        self.roster = roster or DeveloperRoster.from_file(config.mock_data_dir / "roster.json")
        self._transport = transport

    def _build_client(self, headers: dict[str, str] | None = None, auth: tuple[str, str] | None = None) -> httpx.Client:
        return httpx.Client(
            timeout=self.config.request_timeout_seconds,
            headers=headers or {},
            auth=auth,
            transport=self._transport,
        )

    def request_with_retry(
        self,
        client: httpx.Client,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Execute an HTTP request with HTTP 429 rate-limit awareness and exponential backoff."""
        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                response = client.request(method, url, params=params, json=json_body)
                if response.status_code == 429 or (
                    response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0"
                ):
                    retry_after = float(response.headers.get("Retry-After", self.config.backoff_base_seconds * (2**attempt)))
                    sleep_for = min(retry_after, 10.0)
                    logger.warning("[%s] Rate-limited (%s). Sleeping %.2fs before retry.", self.source.value, response.status_code, sleep_for)
                    time.sleep(sleep_for)
                    continue

                if 500 <= response.status_code < 600 and attempt < self.config.max_retries:
                    sleep_for = self.config.backoff_base_seconds * (2**attempt)
                    logger.warning("[%s] Server error %s. Retrying in %.2fs.", self.source.value, response.status_code, sleep_for)
                    time.sleep(sleep_for)
                    continue

                response.raise_for_status()
                return response
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt < self.config.max_retries:
                    time.sleep(self.config.backoff_base_seconds * (2**attempt))
                else:
                    raise

        assert last_error is not None
        raise last_error

    def paginate(
        self,
        fetch_page: Callable[[int], tuple[list[dict[str, Any]], bool]],
        max_pages: int = 50,
    ) -> list[dict[str, Any]]:
        """Generic page-number pagination loop until empty page or `has_more` is False."""
        collected: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            items, has_more = fetch_page(page)
            if not items:
                break
            collected.extend(items)
            if not has_more:
                break
        return collected

    def collect(self, mode: str | None = None) -> tuple[list[UnifiedActivityEvent], IngestionStats]:
        """Fetch raw events (mock or live), normalize, enforce consent, and deduplicate."""
        active_mode = (mode or self.config.data_mode).lower()
        stats = IngestionStats(source=self.source.value, mode=active_mode)

        if active_mode == "live" and self.has_live_credentials():
            raw_records = self.fetch_live_raw()
        else:
            if active_mode == "live":
                logger.warning(
                    "[%s] Live mode requested without required credentials; falling back to mock data.",
                    self.source.value,
                )
                stats.mode = "mock_fallback"
            raw_records = self.fetch_mock_raw()

        stats.raw_count = len(raw_records)
        seen_ids: set[str] = set()
        events: list[UnifiedActivityEvent] = []
        is_mock_source = stats.mode != "live"

        for raw in raw_records:
            try:
                normalized = self.normalize_record(raw, is_mock=is_mock_source)
            except Exception as exc:
                stats.skipped_invalid += 1
                logger.debug("[%s] Skipped malformed record: %s", self.source.value, exc)
                continue

            if normalized is None:
                stats.skipped_invalid += 1
                continue

            if self.config.require_consent_opt_in:
                dev = self.roster.by_developer_id.get(normalized.developer_id)
                if dev is not None and not dev.consent_granted:
                    stats.skipped_unconsented += 1
                    continue

            if normalized.event_id in seen_ids:
                stats.duplicates_dropped += 1
                continue

            seen_ids.add(normalized.event_id)
            events.append(normalized)

        events.sort(key=lambda evt: evt.timestamp)
        stats.normalized_count = len(events)
        return events, stats

    def _load_mock_json(self, filename: str) -> list[dict[str, Any]]:
        path = self.config.mock_data_dir / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Mock data file not found at {path}. Run mock generator first."
            )
        return json.loads(path.read_text(encoding="utf-8"))

    @abstractmethod
    def has_live_credentials(self) -> bool:
        """Return True if environment configuration permits live API extraction."""

    @abstractmethod
    def fetch_mock_raw(self) -> list[dict[str, Any]]:
        """Load raw simulated records."""

    @abstractmethod
    def fetch_live_raw(self) -> list[dict[str, Any]]:
        """Fetch raw records from the live external API."""

    @abstractmethod
    def normalize_record(self, raw: dict[str, Any], is_mock: bool) -> UnifiedActivityEvent | None:
        """Transform a single raw source payload into a UnifiedActivityEvent."""
