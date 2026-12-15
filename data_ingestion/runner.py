"""CLI runner for CogniStream developer activity ingestion."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from data_ingestion.base import BaseConnector, DeveloperRoster, IngestionStats
from data_ingestion.config import IngestionConfig
from data_ingestion.github_connector import GitHubConnector
from data_ingestion.jira_connector import JiraConnector
from data_ingestion.models import UnifiedActivityEvent
from data_ingestion.slack_connector import SlackConnector
from data_ingestion.vscode_connector import VSCodeActivityConnector
from mock_data.generator import generate_mock_datasets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("cognistream.ingestion")


def run_ingestion(
    config: IngestionConfig | None = None,
    mode: str | None = None,
    generate_mock: bool = True,
    days: int = 7,
) -> tuple[list[UnifiedActivityEvent], list[IngestionStats]]:
    """Run all configured connectors and persist normalized JSONL output."""
    cfg = config or IngestionConfig()
    effective_mode = (mode or cfg.data_mode).lower()

    if effective_mode == "mock" and generate_mock:
        counts = generate_mock_datasets(cfg.mock_data_dir, days=days)
        logger.info("Generated mock datasets in %s: %s", cfg.mock_data_dir, counts)

    roster = DeveloperRoster.from_file(cfg.mock_data_dir / "roster.json")
    connectors: list[BaseConnector] = [
        GitHubConnector(cfg, roster=roster),
        JiraConnector(cfg, roster=roster),
        SlackConnector(cfg, roster=roster),
        VSCodeActivityConnector(cfg, roster=roster),
    ]

    all_events: list[UnifiedActivityEvent] = []
    all_stats: list[IngestionStats] = []
    cfg.output_dir.mkdir(parents=True, exist_ok=True)

    for connector in connectors:
        events, stats = connector.collect(mode=effective_mode)
        all_events.extend(events)
        all_stats.append(stats)

        per_source_path = cfg.output_dir / f"{connector.source.value}_normalized.jsonl"
        _write_jsonl(per_source_path, events)

    all_events.sort(key=lambda e: e.timestamp)
    unified_path = cfg.output_dir / "unified_events.jsonl"
    _write_jsonl(unified_path, all_events)
    logger.info("Wrote %d unified events to %s", len(all_events), unified_path)
    return all_events, all_stats


def _write_jsonl(path: Path, events: list[UnifiedActivityEvent]) -> None:
    lines = [event.model_dump_json() for event in events]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CogniStream activity ingestion.")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--days", type=int, default=7, help="Number of mock days to generate.")
    parser.add_argument("--no-generate", action="store_true", help="Reuse existing mock files.")
    args = parser.parse_args()

    events, stats_list = run_ingestion(
        mode=args.mode,
        generate_mock=not args.no_generate,
        days=args.days,
    )

    print("\n=== CogniStream Ingestion Summary ===")
    for s in stats_list:
        print(
            f"- {s.source:8s} | mode={s.mode:13s} | raw={s.raw_count:4d} | "
            f"normalized={s.normalized_count:4d} | dupes_dropped={s.duplicates_dropped:2d} | "
            f"skipped={s.skipped_invalid + s.skipped_unconsented:2d}"
        )
    print(f"Total unified events: {len(events)}")
    if events:
        sample = json.loads(events[0].model_dump_json())
        print(f"Sample event: {json.dumps(sample, indent=2)}")


if __name__ == "__main__":
    main()
