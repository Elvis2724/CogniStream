"""Week 2 tests: Polars processing, ClickHouse schema validation, and FastAPI base metrics."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from data_ingestion.config import IngestionConfig
from data_ingestion.runner import run_ingestion
from database.clickhouse_client import SCHEMA_SQL_PATH
from processing.pipeline import clean_and_transform


def test_schema_sql_contains_required_tables() -> None:
    sql = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    for table in (
        "cognistream.developer_activity_events",
        "cognistream.github_events",
        "cognistream.jira_events",
        "cognistream.slack_events",
        "cognistream.ide_activity_events",
        "cognistream.flow_sessions",
        "cognistream.daily_developer_metrics",
    ):
        assert table in sql


def test_polars_pipeline_cleans_and_aggregates(tmp_path: Path) -> None:
    cfg = IngestionConfig(
        data_mode="mock",
        mock_data_dir=tmp_path / "mock",
        output_dir=tmp_path / "ingest_out",
    )
    events, _ = run_ingestion(config=cfg, mode="mock", generate_mock=True, days=4)
    cleaned_df, daily_df, result = clean_and_transform(
        jsonl_path=cfg.output_dir / "unified_events.jsonl",
        output_dir=tmp_path / "processed",
    )

    assert result.unified_rows == len(events)
    assert result.duplicates_removed == 0
    assert result.daily_metric_rows == daily_df.height
    assert (tmp_path / "processed" / "unified_events.parquet").exists()
    assert (tmp_path / "processed" / "daily_developer_metrics.parquet").exists()
    assert cleaned_df["ide_hours"].sum() if "ide_hours" in cleaned_df.columns else daily_df["ide_hours"].sum() > 0


def test_fastapi_base_metrics_endpoint() -> None:
    # Ensure default processing output exists from pipeline
    clean_and_transform()
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    resp = client.get("/api/metrics/base?team_id=all")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_events"] > 0
    assert body["total_ide_hours"] > 0
    assert body["total_commits"] > 0
    assert body["storage_backend"] in {"clickhouse", "polars_parquet"}
    assert len(body["daily_series"]) > 0
