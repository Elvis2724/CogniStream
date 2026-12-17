"""CLI entry point to run Week 2 Polars processing and optional ClickHouse load."""

from __future__ import annotations

import argparse
import logging

from database.clickhouse_client import ClickHouseRepository
from processing.pipeline import clean_and_transform

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CogniStream Polars processing & ClickHouse load.")
    parser.add_argument("--load-clickhouse", action="store_true", help="Load processed Parquet into ClickHouse.")
    args = parser.parse_args()

    _, daily_df, result = clean_and_transform()
    print("\n=== CogniStream Polars Processing Summary ===")
    print(f"- Unified events cleaned : {result.unified_rows}")
    print(f"- Duplicates removed     : {result.duplicates_removed}")
    print(f"- Daily metric rows      : {result.daily_metric_rows}")
    print(f"- Parquet output dir     : {result.output_dir}")
    print("\nSample daily developer metrics:")
    print(daily_df.head(5))

    if args.load_clickhouse:
        repo = ClickHouseRepository()
        if repo.is_available():
            counts = repo.load_processed_parquet(result.output_dir)
            print(f"\nLoaded into ClickHouse: {counts}")
        else:
            print("\nClickHouse is not reachable at configured host/port; Parquet files remain ready for load.")


if __name__ == "__main__":
    main()


"""CLI entry point to run Week 2 Polars processing and optional ClickHouse load."""

from __future__ import annotations

import argparse
import logging

from database.clickhouse_client import ClickHouseRepository
from processing.pipeline import clean_and_transform

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CogniStream Polars processing & ClickHouse load.")
    parser.add_argument("--load-clickhouse", action="store_true", help="Load processed Parquet into ClickHouse.")
    args = parser.parse_args()

    _, daily_df, result = clean_and_transform()
    print("\n=== CogniStream Polars Processing Summary ===")
    print(f"- Unified events cleaned : {result.unified_rows}")
    print(f"- Duplicates removed     : {result.duplicates_removed}")
    print(f"- Daily metric rows      : {result.daily_metric_rows}")
    print(f"- Parquet output dir     : {result.output_dir}")
    print("\nSample daily developer metrics:")
    print(daily_df.head(5))

    if args.load_clickhouse:
        repo = ClickHouseRepository()
        if repo.is_available():
            counts = repo.load_processed_parquet(result.output_dir)
            print(f"\nLoaded into ClickHouse: {counts}")
        else:
            print("\nClickHouse is not reachable at configured host/port; Parquet files remain ready for load.")


if __name__ == "__main__":
    main()
