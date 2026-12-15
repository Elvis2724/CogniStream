"""ClickHouse OLAP database client, schema initializer, and batch loader."""

from __future__ import annotations

import logging
import os
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import clickhouse_connect
import polars as pl
from dotenv import load_dotenv

from data_ingestion.config import PROJECT_ROOT
from processing.pipeline import PROCESSED_OUTPUT_DIR

load_dotenv(PROJECT_ROOT / ".env")
logger = logging.getLogger("cognistream.database")

SCHEMA_SQL_PATH = PROJECT_ROOT / "database" / "schema.sql"


@dataclass(frozen=True)
class ClickHouseConfig:
    """Connection settings for ClickHouse HTTP interface."""

    host: str = os.getenv("CLICKHOUSE_HOST", "localhost")
    port: int = int(os.getenv("CLICKHOUSE_PORT", "8123"))
    username: str = os.getenv("CLICKHOUSE_USER", "cognistream")
    password: str = os.getenv("CLICKHOUSE_PASSWORD", "cognistream_dev")
    database: str = os.getenv("CLICKHOUSE_DATABASE", "cognistream")


class ClickHouseRepository:
    """Manages schema creation, batch inserts, and analytical queries against ClickHouse."""

    def __init__(self, config: ClickHouseConfig | None = None) -> None:
        self.config = config or ClickHouseConfig()

    def _connect(self, database: str | None = None) -> Any:
        return clickhouse_connect.get_client(
            host=self.config.host,
            port=self.config.port,
            username=self.config.username,
            password=self.config.password,
            database=database or self.config.database,
            connect_timeout=3,
            send_receive_timeout=10,
        )

    def is_available(self) -> bool:
        """Return True if ClickHouse server responds to ping."""
        try:
            with socket.create_connection((self.config.host, self.config.port), timeout=0.5):
                pass
            client = self._connect(database="default")
            client.command("SELECT 1")
            return True
        except Exception as exc:
            logger.debug("ClickHouse ping failed: %s", exc)
            return False

    def apply_schema(self, schema_path: Path = SCHEMA_SQL_PATH) -> None:
        """Execute DDL statements from `database/schema.sql`."""
        sql_text = schema_path.read_text(encoding="utf-8")
        statements = [stmt.strip() for stmt in sql_text.split(";") if stmt.strip()]

        client = self._connect(database="default")
        for stmt in statements:
            client.command(stmt)
        logger.info("Applied %d ClickHouse DDL statements from %s", len(statements), schema_path)

    def insert_dataframe(self, table: str, df: pl.DataFrame) -> int:
        """Batch-insert a Polars DataFrame into the target ClickHouse table."""
        if df.is_empty():
            return 0
        client = self._connect()
        columns = list(df.columns)
        rows = df.rows()
        client.insert(table, rows, column_names=columns)
        logger.info("Inserted %d rows into cognistream.%s", len(rows), table)
        return len(rows)

    def load_processed_parquet(self, processed_dir: Path = PROCESSED_OUTPUT_DIR) -> dict[str, int]:
        """Load all Parquet tables produced by `processing.pipeline` into ClickHouse."""
        self.apply_schema()
        table_files = {
            "developer_activity_events": processed_dir / "unified_events.parquet",
            "github_events": processed_dir / "github_events.parquet",
            "jira_events": processed_dir / "jira_events.parquet",
            "slack_events": processed_dir / "slack_events.parquet",
            "ide_activity_events": processed_dir / "ide_activity_events.parquet",
            "daily_developer_metrics": processed_dir / "daily_developer_metrics.parquet",
        }

        loaded_counts: dict[str, int] = {}
        for table_name, parquet_path in table_files.items():
            if not parquet_path.exists():
                continue
            df = pl.read_parquet(parquet_path)
            loaded_counts[table_name] = self.insert_dataframe(table_name, df)
        return loaded_counts

    def query_base_metrics(
        self,
        team_id: str | None = None,
        developer_id: str | None = None,
        processed_dir: Path = PROCESSED_OUTPUT_DIR,
    ) -> tuple[list[dict[str, Any]], str]:
        """
        Query daily base metrics (total events, IDE hours, commits, reviews, interruptions).
        Uses live ClickHouse when reachable, otherwise reads the Polars Parquet store.
        Returns `(rows, storage_backend)`.
        """
        if self.is_available():
            try:
                client = self._connect()
                clauses = ["1 = 1"]
                params: dict[str, Any] = {}
                if team_id and team_id != "all":
                    clauses.append("team_id = %(team_id)s")
                    params["team_id"] = team_id
                if developer_id and developer_id != "all":
                    clauses.append("developer_id = %(developer_id)s")
                    params["developer_id"] = developer_id

                query = f"""
                    SELECT
                        metric_date,
                        developer_id,
                        team_id,
                        total_events,
                        ide_hours,
                        commits_count,
                        pr_reviews_count,
                        jira_transitions_count,
                        slack_interruptions_count,
                        app_switches_count,
                        is_mock
                    FROM cognistream.daily_developer_metrics FINAL
                    WHERE {' AND '.join(clauses)}
                    ORDER BY metric_date ASC, team_id ASC, developer_id ASC
                """
                result = client.query(query, parameters=params)
                rows = [dict(zip(result.column_names, row)) for row in result.result_rows]
                return rows, "clickhouse"
            except Exception as exc:
                logger.warning("ClickHouse query failed; falling back to local Parquet: %s", exc)

        parquet_path = processed_dir / "daily_developer_metrics.parquet"
        if not parquet_path.exists():
            return [], "unavailable"

        df = pl.read_parquet(parquet_path)
        if team_id and team_id != "all":
            df = df.filter(pl.col("team_id") == team_id)
        if developer_id and developer_id != "all":
            df = df.filter(pl.col("developer_id") == developer_id)

        return df.sort(["metric_date", "team_id", "developer_id"]).to_dicts(), "polars_parquet"
