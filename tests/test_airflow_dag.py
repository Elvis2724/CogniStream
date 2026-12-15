"""Tests for CogniStream Airflow DAG tasks and orchestration pipeline."""

from __future__ import annotations

import ast
from pathlib import Path

from airflow.dags.cognistream_daily_pipeline import (
    extract_github_events,
    extract_jira_events,
    extract_slack_events,
    extract_vscode_events,
    load_into_clickhouse_task,
    prepare_ingestion_inputs,
    trigger_analytics_calculations,
    validate_and_merge_events,
)


def test_dag_file_defines_expected_tasks_and_dependencies() -> None:
    dag_path = Path(__file__).resolve().parent.parent / "airflow" / "dags" / "cognistream_daily_pipeline.py"
    source = dag_path.read_text(encoding="utf-8")
    ast.parse(source)

    for expected_task in (
        "prepare_ingestion_inputs",
        "fetch_github_events",
        "fetch_jira_events",
        "fetch_slack_events",
        "fetch_vscode_events",
        "validate_and_merge_events",
        "load_to_clickhouse",
        "trigger_flow_analytics",
    ):
        assert expected_task in source


def test_airflow_task_callables_execute_end_to_end() -> None:
    prep = prepare_ingestion_inputs(ds="2026-12-15")
    assert prep["data_mode"] == "mock"

    gh = extract_github_events(ds="2026-12-15")
    jira = extract_jira_events(ds="2026-12-15")
    slack = extract_slack_events(ds="2026-12-15")
    vscode = extract_vscode_events(ds="2026-12-15")

    assert all(res["normalized_count"] > 0 for res in (gh, jira, slack, vscode))

    merged = validate_and_merge_events(ds="2026-12-15")
    assert merged["total_unified_events"] == (
        gh["normalized_count"]
        + jira["normalized_count"]
        + slack["normalized_count"]
        + vscode["normalized_count"]
    )

    load_res = load_into_clickhouse_task(ds="2026-12-15")
    assert load_res["status"] in {"loaded_clickhouse", "saved_parquet_clickhouse_offline"}
    assert load_res["unified_rows"] == merged["total_unified_events"]

    analytics_res = trigger_analytics_calculations(ds="2026-12-15")
    assert analytics_res["status"] == "ready_for_week3_analytics"
