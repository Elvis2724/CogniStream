"""Apache Airflow DAG for CogniStream daily developer activity ingestion and analytics.

Designed to run inside Apache Airflow (e.g., via Docker Compose) and also expose
pure-Python task callables so every step can be unit-tested locally without a
running Airflow scheduler.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from data_ingestion.base import BaseConnector, DeveloperRoster
from data_ingestion.config import IngestionConfig
from data_ingestion.github_connector import GitHubConnector
from data_ingestion.jira_connector import JiraConnector
from data_ingestion.models import UnifiedActivityEvent
from data_ingestion.slack_connector import SlackConnector
from data_ingestion.vscode_connector import VSCodeActivityConnector
from mock_data.generator import generate_mock_datasets

logger = logging.getLogger("cognistream.airflow")

# ---------------------------------------------------------------------------
# Pure-Python Task Callables (invoked by Airflow PythonOperators and tests)
# ---------------------------------------------------------------------------


def prepare_ingestion_inputs(**context: Any) -> dict[str, Any]:
    """Ensure mock dataset exists when running in mock mode and return run metadata."""
    cfg = IngestionConfig()
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    logical_date = str(context.get("ds") or datetime.now(timezone.utc).date().isoformat())

    if cfg.data_mode == "mock":
        counts = generate_mock_datasets(cfg.mock_data_dir, days=7)
        logger.info("Prepared mock datasets for %s: %s", logical_date, counts)
    else:
        counts = {}
        logger.info("Running in live ingestion mode for %s", logical_date)

    return {
        "logical_date": logical_date,
        "data_mode": cfg.data_mode,
        "output_dir": str(cfg.output_dir),
        "generated_counts": counts,
    }


def _extract_single_source(connector_cls: type[BaseConnector], **context: Any) -> dict[str, Any]:
    """Execute one connector, persist per-source normalized JSONL, and return stats."""
    cfg = IngestionConfig()
    roster = DeveloperRoster.from_file(cfg.mock_data_dir / "roster.json")
    connector = connector_cls(cfg, roster=roster)
    events, stats = connector.collect(mode=cfg.data_mode)

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    out_path = cfg.output_dir / f"{connector.source.value}_normalized.jsonl"
    lines = [evt.model_dump_json() for evt in events]
    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    logger.info(
        "[%s] Extracted %d events (raw=%d, dupes_dropped=%d, mode=%s)",
        stats.source,
        stats.normalized_count,
        stats.raw_count,
        stats.duplicates_dropped,
        stats.mode,
    )
    return {
        "source": stats.source,
        "mode": stats.mode,
        "raw_count": stats.raw_count,
        "normalized_count": stats.normalized_count,
        "duplicates_dropped": stats.duplicates_dropped,
        "output_file": str(out_path),
    }


def extract_github_events(**context: Any) -> dict[str, Any]:
    return _extract_single_source(GitHubConnector, **context)


def extract_jira_events(**context: Any) -> dict[str, Any]:
    return _extract_single_source(JiraConnector, **context)


def extract_slack_events(**context: Any) -> dict[str, Any]:
    return _extract_single_source(SlackConnector, **context)


def extract_vscode_events(**context: Any) -> dict[str, Any]:
    return _extract_single_source(VSCodeActivityConnector, **context)


def validate_and_merge_events(**context: Any) -> dict[str, Any]:
    """Validate all per-source JSONL outputs, deduplicate globally, and write unified_events.jsonl."""
    cfg = IngestionConfig()
    sources = ("github", "jira", "slack", "vscode")
    seen_ids: set[str] = set()
    merged: list[UnifiedActivityEvent] = []
    per_source_counts: dict[str, int] = {}

    for src in sources:
        path = cfg.output_dir / f"{src}_normalized.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"Expected normalized output missing for source '{src}': {path}")

        count = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            event = UnifiedActivityEvent.model_validate_json(line)
            if event.event_id not in seen_ids:
                seen_ids.add(event.event_id)
                merged.append(event)
                count += 1
        per_source_counts[src] = count

    if not merged:
        raise ValueError("Validation failed: zero unified events produced across all sources.")

    merged.sort(key=lambda e: e.timestamp)
    unified_path = cfg.output_dir / "unified_events.jsonl"
    unified_path.write_text(
        "\n".join(e.model_dump_json() for e in merged) + "\n",
        encoding="utf-8",
    )
    summary = {
        "total_unified_events": len(merged),
        "per_source_counts": per_source_counts,
        "unified_file": str(unified_path),
    }
    logger.info("Validation & merge succeeded: %s", json.dumps(summary))
    return summary


def load_into_clickhouse_task(**context: Any) -> dict[str, Any]:
    """Run Polars cleaning/normalization and batch-load into ClickHouse when reachable."""
    from database.clickhouse_client import ClickHouseRepository
    from processing.pipeline import clean_and_transform

    cfg = IngestionConfig()
    unified_path = cfg.output_dir / "unified_events.jsonl"
    _, _, proc_result = clean_and_transform(jsonl_path=unified_path)

    repo = ClickHouseRepository()
    if repo.is_available():
        loaded = repo.load_processed_parquet(proc_result.output_dir)
        status = "loaded_clickhouse"
    else:
        loaded = {}
        status = "saved_parquet_clickhouse_offline"
        logger.warning("ClickHouse unreachable; Parquet tables persisted at %s", proc_result.output_dir)

    return {
        "status": status,
        "unified_rows": proc_result.unified_rows,
        "daily_metric_rows": proc_result.daily_metric_rows,
        "loaded_tables": loaded,
    }


def trigger_analytics_calculations(**context: Any) -> dict[str, Any]:
    """Week 3 hook: runs Polars flow-state detection & context-switching tax metrics."""
    logger.info("Analytics trigger hook executed (Flow-State Engine connected in Week 3).")
    return {"status": "ready_for_week3_analytics"}


def on_task_failure(context: dict[str, Any]) -> None:
    """Structured failure callback for Airflow task monitoring."""
    ti = context.get("task_instance")
    exc = context.get("exception")
    logger.error(
        "CogniStream DAG task failed | dag=%s task=%s run_id=%s error=%s",
        getattr(ti, "dag_id", "unknown"),
        getattr(ti, "task_id", "unknown"),
        context.get("run_id", "unknown"),
        exc,
    )


# ---------------------------------------------------------------------------
# Airflow DAG Definition (guarded so local imports without Airflow succeed)
# ---------------------------------------------------------------------------
try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator

    DEFAULT_ARGS = {
        "owner": "cognistream-data-eng",
        "depends_on_past": False,
        "email_on_failure": False,
        "email_on_retry": False,
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
        "on_failure_callback": on_task_failure,
    }

    with DAG(
        dag_id="cognistream_daily_pipeline",
        description="Daily ingestion, validation, ClickHouse loading, and flow-state analytics for CogniStream",
        default_args=DEFAULT_ARGS,
        start_date=datetime(2026, 12, 1, tzinfo=timezone.utc),
        schedule="@daily",
        catchup=False,
        max_active_runs=1,
        tags=["cognistream", "developer-analytics", "etl"],
    ) as dag:
        prepare_task = PythonOperator(
            task_id="prepare_ingestion_inputs",
            python_callable=prepare_ingestion_inputs,
        )

        github_task = PythonOperator(
            task_id="fetch_github_events",
            python_callable=extract_github_events,
        )
        jira_task = PythonOperator(
            task_id="fetch_jira_events",
            python_callable=extract_jira_events,
        )
        slack_task = PythonOperator(
            task_id="fetch_slack_events",
            python_callable=extract_slack_events,
        )
        vscode_task = PythonOperator(
            task_id="fetch_vscode_events",
            python_callable=extract_vscode_events,
        )

        validate_task = PythonOperator(
            task_id="validate_and_merge_events",
            python_callable=validate_and_merge_events,
        )
        load_task = PythonOperator(
            task_id="load_to_clickhouse",
            python_callable=load_into_clickhouse_task,
        )
        analytics_task = PythonOperator(
            task_id="trigger_flow_analytics",
            python_callable=trigger_analytics_calculations,
        )

        prepare_task >> [github_task, jira_task, slack_task, vscode_task] >> validate_task >> load_task >> analytics_task

except ImportError:
    dag = None
