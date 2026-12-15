"""VS Code & ActivityWatch window/editor telemetry extractor for CogniStream."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from data_ingestion.base import BaseConnector
from data_ingestion.models import EventSource, UnifiedActivityEvent

IDE_APP_NAMES = {"code", "code.exe", "vscode", "visual studio code", "cursor"}


class VSCodeActivityConnector(BaseConnector):
    """Collects editor activity, AFK/idle periods, and application-switching telemetry."""

    source = EventSource.VSCODE

    def has_live_credentials(self) -> bool:
        if self.config.vscode_activity_log_path and Path(self.config.vscode_activity_log_path).exists():
            return True
        # ActivityWatch local server availability is probed only when live mode is explicitly requested
        return self.config.data_mode == "live" and bool(self.config.activitywatch_base_url)

    def fetch_mock_raw(self) -> list[dict[str, Any]]:
        return self._load_mock_json("vscode_raw.json")

    def fetch_live_raw(self) -> list[dict[str, Any]]:
        if self.config.vscode_activity_log_path:
            path = Path(self.config.vscode_activity_log_path)
            if path.exists():
                return json.loads(path.read_text(encoding="utf-8"))

        events: list[dict[str, Any]] = []
        with self._build_client() as client:
            buckets_resp = self.request_with_retry(
                client,
                "GET",
                f"{self.config.activitywatch_base_url}/api/0/buckets",
            )
            buckets: dict[str, Any] = buckets_resp.json()
            for bucket_id in buckets:
                if not any(tag in bucket_id for tag in ("aw-watcher-vscode", "aw-watcher-window", "aw-watcher-afk")):
                    continue
                ev_resp = self.request_with_retry(
                    client,
                    "GET",
                    f"{self.config.activitywatch_base_url}/api/0/buckets/{bucket_id}/events",
                    params={"limit": 1000},
                )
                for ev in ev_resp.json():
                    ev["bucket"] = bucket_id
                    events.append(ev)
        return events

    @staticmethod
    def _canonical_app(raw_app: str | None) -> str:
        if not raw_app:
            return "unknown"
        lowered = raw_app.strip().lower()
        if lowered in IDE_APP_NAMES:
            return "vscode"
        if "chrome" in lowered or "firefox" in lowered or "edge" in lowered:
            return "browser"
        return lowered

    def normalize_record(self, raw: dict[str, Any], is_mock: bool) -> UnifiedActivityEvent | None:
        timestamp = raw.get("timestamp")
        developer_id = raw.get("developer_id") or "dev-local"
        if not timestamp:
            return None

        dev = self.roster.by_developer_id.get(developer_id)
        team_id = dev.team_id if dev else "local"

        data = raw.get("data") or {}
        bucket = raw.get("bucket", "aw-watcher-vscode")
        canonical_app = self._canonical_app(data.get("app"))
        duration = max(0.0, float(raw.get("duration") or 0.0))

        if "afk" in bucket or data.get("status") == "afk":
            event_type = "ide_idle"
            canonical_app = "vscode"
        elif canonical_app == "vscode":
            event_type = "ide_focus"
        else:
            event_type = "app_switch"

        metadata = {
            "bucket": bucket,
            "project": data.get("project") or "unknown",
            "file": data.get("file"),
            "language": data.get("language") or "unknown",
            "window_title": data.get("title"),
        }

        raw_id = str(raw.get("id", ""))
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
            application=canonical_app,
            duration_seconds=duration,
            is_mock=is_mock,
            metadata=metadata,
        )
