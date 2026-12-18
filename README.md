# CogniStream

**Developer Flow-State & Cognitive Load Analytics Platform**

CogniStream transforms timestamped developer activity events (GitHub, Jira, Slack metadata, and VS Code / ActivityWatch editor telemetry) into observable indicators of uninterrupted flow-state sessions, interruption patterns, and **Context-Switching Tax**.

> **Ethical & Scientific Note:** CogniStream treats flow state and cognitive load strictly as *estimated indicators derived from observable activity sequences*—never as medical/psychological diagnoses or individual surveillance scores. Simulated datasets are explicitly tagged (`is_mock=true`) and separated from live-collected data.

## Project Structure

- `data_ingestion/` – Modular Python extractors for GitHub, Jira, Slack, and VS Code / ActivityWatch with rate-limit handling, pagination, retries, and unified schema normalization.
- `mock_data/` – Deterministic, realistic multi-developer/multi-team activity dataset generator.
- `airflow/` – Apache Airflow DAGs orchestrating daily extraction, validation, Polars transformation, and ClickHouse loading.
- `processing/` – High-performance Polars cleaning, deduplication, and normalization pipeline.
- `database/` – ClickHouse OLAP table DDLs, materialized views, and batch loaders.
- `analytics/` – Flow-State Detection Engine and Context-Switching Tax analytics engine.
- `backend/` – FastAPI REST API with Pydantic schemas and ClickHouse integration.
- `frontend/` – React + TypeScript + Tailwind CSS + Tremor.js + Recharts analytics dashboard.
- `tests/` – Unit and integration test suite (`pytest`).
- `documentation/` – Architecture diagrams, database schemas, and privacy guidelines.

## Quickstart (Week 1 – Data Ingestion & Mock Dataset)

```powershell
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Generate realistic mock data & run all ingestion connectors
python -m data_ingestion.runner --mode mock --days 7

# 3. Run unit tests
pytest tests/test_ingestion.py -v
```


# CogniStream

**Developer Flow-State & Cognitive Load Analytics Platform**

CogniStream transforms timestamped developer activity events (GitHub, Jira, Slack metadata, and VS Code / ActivityWatch editor telemetry) into observable indicators of uninterrupted flow-state sessions, interruption patterns, and **Context-Switching Tax**.

> **Ethical & Scientific Note:** CogniStream treats flow state and cognitive load strictly as *estimated indicators derived from observable activity sequences*—never as medical/psychological diagnoses or individual surveillance scores. Simulated datasets are explicitly tagged (`is_mock=true`) and separated from live-collected data.

## Project Structure

- `data_ingestion/` – Modular Python extractors for GitHub, Jira, Slack, and VS Code / ActivityWatch with rate-limit handling, pagination, retries, and unified schema normalization.
- `mock_data/` – Deterministic, realistic multi-developer/multi-team activity dataset generator.
- `airflow/` – Apache Airflow DAGs orchestrating daily extraction, validation, Polars transformation, and ClickHouse loading.
- `processing/` – High-performance Polars cleaning, deduplication, and normalization pipeline.
- `database/` – ClickHouse OLAP table DDLs, materialized views, and batch loaders.
- `analytics/` – Flow-State Detection Engine and Context-Switching Tax analytics engine.
- `backend/` – FastAPI REST API with Pydantic schemas and ClickHouse integration.
- `frontend/` – React + TypeScript + Tailwind CSS + Tremor.js + Recharts analytics dashboard.
- `tests/` – Unit and integration test suite (`pytest`).
- `documentation/` – Architecture diagrams, database schemas, and privacy guidelines.

## Quickstart (Week 1 – Data Ingestion & Mock Dataset)

```powershell
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Generate realistic mock data & run all ingestion connectors
python -m data_ingestion.runner --mode mock --days 7

# 3. Run unit tests
pytest tests/test_ingestion.py -v
```
# CogniStream

**Developer Flow-State & Cognitive Load Analytics Platform**

CogniStream transforms timestamped developer activity events (GitHub, Jira, Slack metadata, and VS Code / ActivityWatch editor telemetry) into observable indicators of uninterrupted flow-state sessions, interruption patterns, and **Context-Switching Tax**.

> **Ethical & Scientific Note:** CogniStream treats flow state and cognitive load strictly as *estimated indicators derived from observable activity sequences*—never as medical/psychological diagnoses or individual surveillance scores. Simulated datasets are explicitly tagged (`is_mock=true`) and separated from live-collected data.

## Project Structure

- `data_ingestion/` – Modular Python extractors for GitHub, Jira, Slack, and VS Code / ActivityWatch with rate-limit handling, pagination, retries, and unified schema normalization.
- `mock_data/` – Deterministic, realistic multi-developer/multi-team activity dataset generator.
- `airflow/` – Apache Airflow DAGs orchestrating daily extraction, validation, Polars transformation, and ClickHouse loading.
- `processing/` – High-performance Polars cleaning, deduplication, and normalization pipeline.
- `database/` – ClickHouse OLAP table DDLs, materialized views, and batch loaders.
- `analytics/` – Flow-State Detection Engine and Context-Switching Tax analytics engine.
- `backend/` – FastAPI REST API with Pydantic schemas and ClickHouse integration.
- `frontend/` – React + TypeScript + Tailwind CSS + Tremor.js + Recharts analytics dashboard.
- `tests/` – Unit and integration test suite (`pytest`).
- `documentation/` – Architecture diagrams, database schemas, and privacy guidelines.

## Quickstart (Week 1 – Data Ingestion & Mock Dataset)

```powershell
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Generate realistic mock data & run all ingestion connectors
python -m data_ingestion.runner --mode mock --days 7

# 3. Run unit tests
pytest tests/test_ingestion.py -v
```
