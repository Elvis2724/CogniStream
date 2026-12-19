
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
