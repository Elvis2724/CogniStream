"""Deterministic, realistic mock dataset generator for CogniStream.

Produces raw API-shaped payloads for GitHub, Jira, Slack, and VS Code / ActivityWatch
across multiple developers, teams, and workdays so every pipeline module can be
developed and tested end-to-end without external API credentials.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from data_ingestion.models import DeveloperProfile, TeamProfile

DEFAULT_TEAMS: list[TeamProfile] = [
    TeamProfile(team_id="team-platform", team_name="Platform Core", focus_target_hours_per_day=4.5),
    TeamProfile(team_id="team-frontend", team_name="Product Experience", focus_target_hours_per_day=4.0),
    TeamProfile(team_id="team-data", team_name="Data & ML Infra", focus_target_hours_per_day=4.5),
]

DEFAULT_DEVELOPERS: list[DeveloperProfile] = [
    DeveloperProfile(
        developer_id="dev-01",
        display_name="Maya Lin",
        team_id="team-platform",
        role="Staff Backend Engineer",
        github_username="mayalin-dev",
        jira_account_id="jira-acc-101",
        slack_user_id="U01MAYA",
    ),
    DeveloperProfile(
        developer_id="dev-02",
        display_name="Liam Patel",
        team_id="team-platform",
        role="Engineering Tech Lead",
        github_username="liampatel",
        jira_account_id="jira-acc-102",
        slack_user_id="U02LIAM",
    ),
    DeveloperProfile(
        developer_id="dev-03",
        display_name="Sofia Alvarez",
        team_id="team-frontend",
        role="Senior Frontend Engineer",
        github_username="sofia-ui",
        jira_account_id="jira-acc-103",
        slack_user_id="U03SOFIA",
    ),
    DeveloperProfile(
        developer_id="dev-04",
        display_name="Noah Kim",
        team_id="team-frontend",
        role="Fullstack Developer",
        github_username="noahkim-fs",
        jira_account_id="jira-acc-104",
        slack_user_id="U04NOAH",
    ),
    DeveloperProfile(
        developer_id="dev-05",
        display_name="Arjun Nair",
        team_id="team-data",
        role="Senior Data Engineer",
        github_username="arjun-data",
        jira_account_id="jira-acc-105",
        slack_user_id="U05ARJUN",
    ),
    DeveloperProfile(
        developer_id="dev-06",
        display_name="Elena Volkov",
        team_id="team-data",
        role="Analytics Engineer",
        github_username="elenav-olap",
        jira_account_id="jira-acc-106",
        slack_user_id="U06ELENA",
    ),
]


@dataclass(frozen=True)
class PersonaBehavior:
    """Controls realistic workday cadence and interruption frequency per developer."""

    avg_focus_block_minutes: int
    interruption_probability: float  # Probability of interruption per coding slice
    context_switch_burst: int  # Max app switches during a fragmented window


PERSONA_MAP: dict[str, PersonaBehavior] = {
    "dev-01": PersonaBehavior(avg_focus_block_minutes=85, interruption_probability=0.18, context_switch_burst=1),
    "dev-02": PersonaBehavior(avg_focus_block_minutes=35, interruption_probability=0.58, context_switch_burst=3),
    "dev-03": PersonaBehavior(avg_focus_block_minutes=60, interruption_probability=0.30, context_switch_burst=2),
    "dev-04": PersonaBehavior(avg_focus_block_minutes=30, interruption_probability=0.62, context_switch_burst=4),
    "dev-05": PersonaBehavior(avg_focus_block_minutes=75, interruption_probability=0.22, context_switch_burst=1),
    "dev-06": PersonaBehavior(avg_focus_block_minutes=55, interruption_probability=0.35, context_switch_burst=2),
}

REPOS_BY_TEAM: dict[str, list[str]] = {
    "team-platform": ["cognistream/core-api", "cognistream/auth-gateway"],
    "team-frontend": ["cognistream/web-dashboard", "cognistream/design-system"],
    "team-data": ["cognistream/etl-pipelines", "cognistream/olap-models"],
}

CHANNELS = [
    {"id": "C01ENG", "name": "eng-general"},
    {"id": "C02INC", "name": "incidents-alerts"},
    {"id": "C03PR", "name": "pr-reviews"},
    {"id": "C04PROD", "name": "product-sync"},
]

PROJECTS_BY_TEAM: dict[str, str] = {
    "team-platform": "PLAT",
    "team-frontend": "UI",
    "team-data": "DATA",
}


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_mock_datasets(
    output_dir: Path,
    days: int = 7,
    seed: int = 42,
    end_date: datetime | None = None,
) -> dict[str, int]:
    """
    Generate realistic raw mock files in `output_dir`:
      - roster.json
      - github_raw.json
      - jira_raw.json
      - slack_raw.json
      - vscode_raw.json

    Returns counts of raw records written per source.
    """
    rng = random.Random(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    anchor_end = (end_date or datetime(2026, 12, 14, 18, 0, tzinfo=timezone.utc)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    start_day = anchor_end - timedelta(days=days - 1)

    github_events: list[dict[str, Any]] = []
    jira_events: list[dict[str, Any]] = []
    slack_events: list[dict[str, Any]] = []
    vscode_events: list[dict[str, Any]] = []

    seq = 1000

    for day_offset in range(days):
        current_day = start_day + timedelta(days=day_offset)
        # Keep weekends lighter or skip Sunday to mirror realistic workweeks
        is_weekend = current_day.weekday() >= 5
        if current_day.weekday() == 6:
            continue

        for dev in DEFAULT_DEVELOPERS:
            if is_weekend and rng.random() > 0.2:
                continue

            persona = PERSONA_MAP[dev.developer_id]
            team_repos = REPOS_BY_TEAM[dev.team_id]
            jira_project = PROJECTS_BY_TEAM[dev.team_id]

            # Start workday between 09:00 and 10:00 UTC
            cursor = current_day + timedelta(hours=9, minutes=rng.randint(0, 50))
            workday_end = current_day + timedelta(hours=17, minutes=rng.randint(0, 45))

            while cursor < workday_end:
                # Midday break around 13:00 UTC
                if cursor.hour == 13 and cursor.minute < 30:
                    idle_minutes = rng.randint(35, 55)
                    vscode_events.append(
                        {
                            "id": f"aw-idle-{seq}",
                            "developer_id": dev.developer_id,
                            "timestamp": _iso(cursor),
                            "duration": idle_minutes * 60,
                            "bucket": "aw-watcher-afk",
                            "data": {"status": "afk", "app": "vscode"},
                        }
                    )
                    seq += 1
                    cursor += timedelta(minutes=idle_minutes)
                    continue

                # Uninterrupted IDE coding block split into 10-15 min telemetry heartbeats
                target_block_min = max(
                    15,
                    int(rng.gauss(persona.avg_focus_block_minutes, 18)),
                )
                elapsed_block = 0
                active_repo = rng.choice(team_repos)
                active_file = rng.choice(
                    [
                        "src/engine/flow_detector.py",
                        "src/api/routes.py",
                        "src/components/TimelineChart.tsx",
                        "src/pipelines/normalize.py",
                    ]
                )

                while elapsed_block < target_block_min and cursor < workday_end:
                    slice_min = min(rng.randint(8, 15), target_block_min - elapsed_block)
                    # Intentionally omit optional `language` on rare events to test missing value handling
                    vscode_data: dict[str, Any] = {
                        "app": "Code.exe",
                        "title": f"{active_file} - {active_repo.split('/')[-1]} - Visual Studio Code",
                        "file": active_file,
                        "project": active_repo.split("/")[-1],
                    }
                    if rng.random() > 0.04:
                        vscode_data["language"] = "typescript" if active_file.endswith(".tsx") else "python"

                    vscode_events.append(
                        {
                            "id": f"aw-vs-{seq}",
                            "developer_id": dev.developer_id,
                            "timestamp": _iso(cursor),
                            "duration": slice_min * 60,
                            "bucket": "aw-watcher-vscode",
                            "data": vscode_data,
                        }
                    )
                    seq += 1
                    cursor += timedelta(minutes=slice_min)
                    elapsed_block += slice_min

                    # Occasional GitHub commit or PR review at end of coding slice
                    if rng.random() < 0.25:
                        gh_type = rng.choice(["PushEvent", "PullRequestEvent", "PullRequestReviewEvent"])
                        github_events.append(
                            {
                                "id": f"gh-{seq}",
                                "type": gh_type,
                                "actor": {"login": dev.github_username},
                                "repo": {"name": active_repo},
                                "created_at": _iso(cursor),
                                "payload": {
                                    "action": "opened" if gh_type == "PullRequestEvent" else "submitted",
                                    "size": rng.randint(1, 4) if gh_type == "PushEvent" else None,
                                    "ref": "refs/heads/main",
                                },
                            }
                        )
                        seq += 1

                    # Check if an interruption occurs mid-work
                    if rng.random() < persona.interruption_probability:
                        channel = rng.choice(CHANNELS)
                        # Slack notification arrives first
                        slack_events.append(
                            {
                                "client_msg_id": f"slk-notif-{seq}",
                                "type": "notification",
                                "subtype": "mention" if rng.random() < 0.6 else "channel_alert",
                                "user": dev.slack_user_id,
                                "channel": channel["id"],
                                "channel_name": channel["name"] if rng.random() > 0.05 else None,
                                "ts": f"{cursor.timestamp():.6f}",
                                # Raw API might include text; connector must drop it in privacy mode
                                "text": "Simulated notification text that must not be stored",
                            }
                        )
                        seq += 1

                        # Developer switches to Slack / Browser / Jira after a short delay
                        react_delay = rng.randint(1, 3)
                        cursor += timedelta(minutes=react_delay)
                        switches = rng.randint(1, persona.context_switch_burst)
                        for _ in range(switches):
                            switch_app = rng.choice(["slack", "chrome", "jira"])
                            switch_dur = rng.randint(3, 12)
                            vscode_events.append(
                                {
                                    "id": f"aw-win-{seq}",
                                    "developer_id": dev.developer_id,
                                    "timestamp": _iso(cursor),
                                    "duration": switch_dur * 60,
                                    "bucket": "aw-watcher-window",
                                    "data": {
                                        "app": switch_app,
                                        "title": f"{switch_app.title()} Workspace",
                                    },
                                }
                            )
                            seq += 1

                            if switch_app == "slack":
                                slack_events.append(
                                    {
                                        "client_msg_id": f"slk-msg-{seq}",
                                        "type": "message",
                                        "user": dev.slack_user_id,
                                        "channel": channel["id"],
                                        "channel_name": channel["name"],
                                        "ts": f"{cursor.timestamp():.6f}",
                                        "text": "Simulated reply message that must be redacted",
                                    }
                                )
                                seq += 1
                            elif switch_app == "jira":
                                issue_num = rng.randint(101, 240)
                                from_status, to_status = rng.choice(
                                    [
                                        ("To Do", "In Progress"),
                                        ("In Progress", "In Review"),
                                        ("In Review", "Done"),
                                    ]
                                )
                                jira_events.append(
                                    {
                                        "id": f"jira-{seq}",
                                        "key": f"{jira_project}-{issue_num}",
                                        "created": _iso(cursor),
                                        "author": {"accountId": dev.jira_account_id},
                                        "fields": {
                                            "project": {"key": jira_project},
                                            "issuetype": {"name": rng.choice(["Story", "Bug", "Task"])},
                                            "priority": {"name": rng.choice(["High", "Medium", "Low"])},
                                        },
                                        "changelog": {
                                            "items": [
                                                {
                                                    "field": "status",
                                                    "fromString": from_status,
                                                    "toString": to_status,
                                                }
                                            ]
                                        },
                                    }
                                )
                                seq += 1

                            cursor += timedelta(minutes=switch_dur)
                        break  # End current focus block after interruption

    # Inject controlled duplicate records (~1-2 per source) to verify deduplication
    for bucket in (github_events, jira_events, slack_events, vscode_events):
        if len(bucket) >= 2:
            bucket.append(dict(bucket[0]))
            bucket.append(dict(bucket[-2]))

    roster_payload = {
        "teams": [t.model_dump() for t in DEFAULT_TEAMS],
        "developers": [d.model_dump() for d in DEFAULT_DEVELOPERS],
    }

    (output_dir / "roster.json").write_text(json.dumps(roster_payload, indent=2), encoding="utf-8")
    (output_dir / "github_raw.json").write_text(json.dumps(github_events, indent=2), encoding="utf-8")
    (output_dir / "jira_raw.json").write_text(json.dumps(jira_events, indent=2), encoding="utf-8")
    (output_dir / "slack_raw.json").write_text(json.dumps(slack_events, indent=2), encoding="utf-8")
    (output_dir / "vscode_raw.json").write_text(json.dumps(vscode_events, indent=2), encoding="utf-8")

    return {
        "github": len(github_events),
        "jira": len(jira_events),
        "slack": len(slack_events),
        "vscode": len(vscode_events),
    }
