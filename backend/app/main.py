"""Week 2 Initial FastAPI Backend serving base activity metrics from ClickHouse / Parquet."""

from __future__ import annotations

import json
import os
from datetime import date
from typing import Any

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from data_ingestion.config import IngestionConfig
from database.clickhouse_client import ClickHouseRepository

app = FastAPI(
    title="CogniStream Analytics API",
    version="0.2.0",
    description="Developer Flow-State & Cognitive Load Analytics REST API",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DailyBaseMetricItem(BaseModel):
    metric_date: date
    developer_id: str
    team_id: str
    total_events: int
    ide_hours: float
    commits_count: int
    pr_reviews_count: int
    jira_transitions_count: int
    slack_interruptions_count: int
    app_switches_count: int
    is_mock: bool


class BaseMetricsResponse(BaseModel):
    storage_backend: str
    is_mock: bool
    total_events: int
    total_ide_hours: float
    total_commits: int
    total_pr_reviews: int
    total_jira_transitions: int
    total_slack_interruptions: int
    daily_series: list[dict[str, Any]]
    records: list[DailyBaseMetricItem]


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    repo = ClickHouseRepository()
    return {
        "status": "ok",
        "clickhouse_connected": repo.is_available(),
    }


@app.get("/api/developers")
def list_developers() -> list[dict[str, Any]]:
    cfg = IngestionConfig()
    roster_path = cfg.mock_data_dir / "roster.json"
    if not roster_path.exists():
        return []
    payload = json.loads(roster_path.read_text(encoding="utf-8"))
    return payload.get("developers", [])


@app.get("/api/teams")
def list_teams() -> list[dict[str, Any]]:
    cfg = IngestionConfig()
    roster_path = cfg.mock_data_dir / "roster.json"
    if not roster_path.exists():
        return []
    payload = json.loads(roster_path.read_text(encoding="utf-8"))
    return payload.get("teams", [])


@app.get("/api/metrics/base", response_model=BaseMetricsResponse)
def get_base_metrics(
    team_id: str = Query(default="all"),
    developer_id: str = Query(default="all"),
) -> BaseMetricsResponse:
    repo = ClickHouseRepository()
    raw_rows, backend = repo.query_base_metrics(team_id=team_id, developer_id=developer_id)

    records: list[DailyBaseMetricItem] = []
    by_date: dict[str, dict[str, Any]] = {}

    for row in raw_rows:
        item = DailyBaseMetricItem(
            metric_date=row["metric_date"],
            developer_id=row["developer_id"],
            team_id=row["team_id"],
            total_events=int(row["total_events"]),
            ide_hours=float(row["ide_hours"]),
            commits_count=int(row["commits_count"]),
            pr_reviews_count=int(row["pr_reviews_count"]),
            jira_transitions_count=int(row["jira_transitions_count"]),
            slack_interruptions_count=int(row["slack_interruptions_count"]),
            app_switches_count=int(row["app_switches_count"]),
            is_mock=bool(row["is_mock"]),
        )
        records.append(item)

        date_key = item.metric_date.isoformat()
        bucket = by_date.setdefault(
            date_key,
            {
                "date": date_key,
                "ideHours": 0.0,
                "commits": 0,
                "events": 0,
                "interruptions": 0,
            },
        )
        bucket["ideHours"] = round(bucket["ideHours"] + item.ide_hours, 2)
        bucket["commits"] += item.commits_count
        bucket["events"] += item.total_events
        bucket["interruptions"] += item.slack_interruptions_count

    return BaseMetricsResponse(
        storage_backend=backend,
        is_mock=any(r.is_mock for r in records) if records else True,
        total_events=sum(r.total_events for r in records),
        total_ide_hours=round(sum(r.ide_hours for r in records), 2),
        total_commits=sum(r.commits_count for r in records),
        total_pr_reviews=sum(r.pr_reviews_count for r in records),
        total_jira_transitions=sum(r.jira_transitions_count for r in records),
        total_slack_interruptions=sum(r.slack_interruptions_count for r in records),
        daily_series=list(by_date.values()),
        records=records,
    )
