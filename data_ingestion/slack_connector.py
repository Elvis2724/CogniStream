"""Slack notification & channel metadata extractor for CogniStream.

Privacy Guarantee: Message bodies are dropped by default unless
`SLACK_COLLECT_MESSAGE_CONTENT=true` is explicitly configured.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from data_ingestion.base import BaseConnector
from data_ingestion.models import EventSource, UnifiedActivityEvent


class SlackConnector(BaseConnector):
    """Collects notification and messaging metadata from Slack Web API."""

    source = EventSource.SLACK

    def has_live_credentials(self) -> bool:
        return bool(self.config.slack_bot_token and self.config.slack_channel_ids)

    def fetch_mock_raw(self) -> list[dict[str, Any]]:
        return self._load_mock_json("slack_raw.json")

    def fetch_live_raw(self) -> list[dict[str, Any]]:
        headers = {"Authorization": f"Bearer {self.config.slack_bot_token}"}
        messages: list[dict[str, Any]] = []

        with self._build_client(headers=headers) as client:
            for channel_id in self.config.slack_channel_ids:
                cursor: str | None = None
                while True:
                    params: dict[str, Any] = {"channel": channel_id, "limit": self.config.page_size}
                    if cursor:
                        params["cursor"] = cursor
                    resp = self.request_with_retry(
                        client,
                        "GET",
                        "https://slack.com/api/conversations.history",
                        params=params,
                    )
                    payload = resp.json()
                    if not payload.get("ok"):
                        raise RuntimeError(f"Slack API error for channel {channel_id}: {payload.get('error')}")
                    for msg in payload.get("messages", []):
                        msg["channel"] = channel_id
                        messages.append(msg)
                    cursor = (payload.get("response_metadata") or {}).get("next_cursor")
                    if not cursor:
                        break
        return messages

    @staticmethod
    def _parse_slack_ts(raw_ts: str | float | int | None) -> datetime | None:
        if raw_ts is None:
            return None
        if isinstance(raw_ts, str) and "T" in raw_ts:
            return datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        return datetime.fromtimestamp(float(raw_ts), tz=timezone.utc)

    def normalize_record(self, raw: dict[str, Any], is_mock: bool) -> UnifiedActivityEvent | None:
        user_id = raw.get("user")
        parsed_ts = self._parse_slack_ts(raw.get("ts"))
        if not user_id or parsed_ts is None:
            return None

        dev = self.roster.by_slack.get(user_id)
        developer_id = dev.developer_id if dev else f"slack-{user_id}"
        team_id = dev.team_id if dev else "external"

        raw_type = raw.get("type", "message")
        event_type = "notification_received" if raw_type == "notification" else "message_sent"
        raw_id = str(raw.get("client_msg_id") or raw.get("ts"))

        text_value = raw.get("text") or ""
        metadata: dict[str, Any] = {
            "channel_id": raw.get("channel") or "unknown",
            "channel_name": raw.get("channel_name") or "private-or-unknown",
            "subtype": raw.get("subtype") or "standard",
            "text_length": len(text_value),
            "content_redacted": not self.config.slack_collect_message_content,
        }
        if self.config.slack_collect_message_content and text_value:
            metadata["text_preview"] = text_value[:160]

        event_id = UnifiedActivityEvent.build_event_id(
            source=self.source,
            developer_id=developer_id,
            event_type=event_type,
            timestamp=parsed_ts,
            raw_ref=raw_id,
        )

        return UnifiedActivityEvent(
            event_id=event_id,
            developer_id=developer_id,
            team_id=team_id,
            source=self.source,
            event_type=event_type,
            timestamp=parsed_ts,
            application="slack",
            duration_seconds=0.0,
            is_mock=is_mock,
            metadata=metadata,
        )
