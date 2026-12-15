"""Polars-based cleaning, normalization, deduplication, and base metrics pipeline."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import polars as pl

from data_ingestion.config import IngestionConfig, PROJECT_ROOT

logger = logging.getLogger("cognistream.processing")

PROCESSED_OUTPUT_DIR = PROJECT_ROOT / "processing" / "output"


@dataclass(frozen=True)
class ProcessingResult:
    """Summary of a Polars transformation run."""

    unified_rows: int
    duplicates_removed: int
    daily_metric_rows: int
    output_dir: Path


def _read_unified_jsonl(jsonl_path: Path) -> pl.DataFrame:
    """Load unified JSONL events into a strongly typed Polars DataFrame."""
    if not jsonl_path.exists():
        raise FileNotFoundError(f"Unified ingestion file not found: {jsonl_path}")

    records: list[dict[str, Any]] = []
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        # Serialize metadata dict as a stable JSON string for ClickHouse String storage
        meta = item.get("metadata")
        item["metadata_json"] = json.dumps(meta if isinstance(meta, dict) else {}, sort_keys=True)
        item["meta_repo"] = str((meta or {}).get("repo") or "unknown/repo")
        item["meta_action"] = str((meta or {}).get("action") or "none")
        item["meta_commit_count"] = int((meta or {}).get("commit_count") or 0)
        item["meta_issue_key"] = str((meta or {}).get("issue_key") or "")
        item["meta_project_key"] = str((meta or {}).get("project_key") or "UNK")
        item["meta_issue_type"] = str((meta or {}).get("issue_type") or "Task")
        item["meta_from_status"] = str((meta or {}).get("from_status") or "")
        item["meta_to_status"] = str((meta or {}).get("to_status") or "")
        item["meta_channel_id"] = str((meta or {}).get("channel_id") or "unknown")
        item["meta_channel_name"] = str((meta or {}).get("channel_name") or "unknown")
        item["meta_subtype"] = str((meta or {}).get("subtype") or "standard")
        item["meta_content_redacted"] = 1 if (meta or {}).get("content_redacted", True) else 0
        item["meta_project"] = str((meta or {}).get("project") or "unknown")
        item["meta_language"] = str((meta or {}).get("language") or "unknown")
        item.pop("metadata", None)
        records.append(item)

    if not records:
        return pl.DataFrame()

    df = pl.DataFrame(records)
    return df.with_columns(
        pl.col("timestamp").str.to_datetime(time_zone="UTC", strict=False),
        pl.col("duration_seconds").cast(pl.Float64).fill_null(0.0).clip(lower_bound=0.0),
        pl.col("is_mock").cast(pl.UInt8).fill_null(0),
        pl.col("team_id").cast(pl.Utf8).fill_null("unassigned"),
        pl.col("application").cast(pl.Utf8).str.to_lowercase().fill_null("unknown"),
        pl.col("session_id").cast(pl.Utf8),
    )


def clean_and_transform(
    jsonl_path: Path | None = None,
    output_dir: Path | None = None,
) -> tuple[pl.DataFrame, pl.DataFrame, ProcessingResult]:
    """
    Clean, deduplicate, sort chronologically, compute base daily metrics, and
    persist Parquet tables to `processing/output/`.
    """
    cfg = IngestionConfig()
    src_path = jsonl_path or (cfg.output_dir / "unified_events.jsonl")
    out_dir = output_dir or PROCESSED_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_df = _read_unified_jsonl(src_path)
    if raw_df.is_empty():
        raise ValueError(f"No events present in {src_path}")

    raw_count = raw_df.height

    # Filter null keys/timestamps, deduplicate on event_id, and sort chronologically
    cleaned_df = (
        raw_df.filter(
            pl.col("event_id").is_not_null()
            & pl.col("developer_id").is_not_null()
            & pl.col("timestamp").is_not_null()
        )
        .unique(subset=["event_id"], keep="first")
        .sort(["developer_id", "timestamp", "event_id"])
        .with_columns(pl.col("timestamp").dt.date().alias("event_date"))
    )

    duplicates_removed = raw_count - cleaned_df.height

    # Compute Week 2 Base Daily Metrics (commits, activity events, IDE hours, interruptions)
    daily_metrics_df = (
        cleaned_df.group_by(["event_date", "developer_id", "team_id"])
        .agg(
            pl.len().cast(pl.UInt32).alias("total_events"),
            (
                pl.when(pl.col("event_type") == "ide_focus")
                .then(pl.col("duration_seconds"))
                .otherwise(0.0)
                .sum()
                / 3600.0
            )
            .round(2)
            .alias("ide_hours"),
            pl.when(pl.col("event_type") == "commit_pushed")
            .then(pl.col("meta_commit_count").clip(lower_bound=1))
            .otherwise(0)
            .sum()
            .cast(pl.UInt32)
            .alias("commits_count"),
            (pl.col("event_type") == "pr_review").sum().cast(pl.UInt32).alias("pr_reviews_count"),
            (pl.col("event_type") == "issue_transitioned")
            .sum()
            .cast(pl.UInt32)
            .alias("jira_transitions_count"),
            (pl.col("event_type") == "notification_received")
            .sum()
            .cast(pl.UInt32)
            .alias("slack_interruptions_count"),
            (pl.col("event_type") == "app_switch").sum().cast(pl.UInt32).alias("app_switches_count"),
            pl.col("is_mock").max().cast(pl.UInt8).alias("is_mock"),
        )
        .rename({"event_date": "metric_date"})
        .sort(["metric_date", "team_id", "developer_id"])
    )

    # Persist unified events, source splits, and base daily metrics as Parquet
    unified_cols = [
        "event_id",
        "developer_id",
        "team_id",
        "source",
        "event_type",
        "timestamp",
        "application",
        "session_id",
        "duration_seconds",
        "is_mock",
        "metadata_json",
    ]
    cleaned_df.select(unified_cols).rename({"metadata_json": "metadata"}).write_parquet(
        out_dir / "unified_events.parquet"
    )
    daily_metrics_df.write_parquet(out_dir / "daily_developer_metrics.parquet")

    # Source-specific Parquet projections matching ClickHouse tables
    cleaned_df.filter(pl.col("source") == "github").select(
        [
            "event_id",
            "developer_id",
            "team_id",
            "event_type",
            "timestamp",
            pl.col("meta_repo").alias("repo"),
            pl.col("meta_action").alias("action"),
            pl.col("meta_commit_count").cast(pl.UInt32).alias("commit_count"),
            "is_mock",
        ]
    ).write_parquet(out_dir / "github_events.parquet")

    cleaned_df.filter(pl.col("source") == "jira").select(
        [
            "event_id",
            "developer_id",
            "team_id",
            "event_type",
            "timestamp",
            pl.col("meta_issue_key").alias("issue_key"),
            pl.col("meta_project_key").alias("project_key"),
            pl.col("meta_issue_type").alias("issue_type"),
            pl.col("meta_from_status").alias("from_status"),
            pl.col("meta_to_status").alias("to_status"),
            "is_mock",
        ]
    ).write_parquet(out_dir / "jira_events.parquet")

    cleaned_df.filter(pl.col("source") == "slack").select(
        [
            "event_id",
            "developer_id",
            "team_id",
            "event_type",
            "timestamp",
            pl.col("meta_channel_id").alias("channel_id"),
            pl.col("meta_channel_name").alias("channel_name"),
            pl.col("meta_subtype").alias("subtype"),
            pl.col("meta_content_redacted").cast(pl.UInt8).alias("content_redacted"),
            "is_mock",
        ]
    ).write_parquet(out_dir / "slack_events.parquet")

    cleaned_df.filter(pl.col("source") == "vscode").select(
        [
            "event_id",
            "developer_id",
            "team_id",
            "event_type",
            "timestamp",
            "application",
            pl.col("meta_project").alias("project"),
            pl.col("meta_language").alias("language"),
            "duration_seconds",
            "session_id",
            "is_mock",
        ]
    ).write_parquet(out_dir / "ide_activity_events.parquet")

    result = ProcessingResult(
        unified_rows=cleaned_df.height,
        duplicates_removed=duplicates_removed,
        daily_metric_rows=daily_metrics_df.height,
        output_dir=out_dir,
    )
    logger.info(
        "Polars pipeline processed %d events (%d duplicates removed) into %d daily metric rows.",
        result.unified_rows,
        result.duplicates_removed,
        result.daily_metric_rows,
    )
    return cleaned_df, daily_metrics_df, result
